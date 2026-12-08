// Read-only Go call analysis. Architecture identities come from the Python model.
// VTA supplies possible dynamic callees; this is not a runtime execution trace.
// Each model function is bound to the instance its own maker builds, including the
// implementations it embeds, which keeps aliased or reused code apart and refutes
// calls that instance cannot
// receive. Without resolvable makers the result stays type-level and says so.
package main

import (
	"encoding/json"
	"fmt"
	"go/types"
	"os"
	"path/filepath"
	"sort"
	"strings"

	"golang.org/x/tools/go/callgraph"
	"golang.org/x/tools/go/callgraph/vta"
	"golang.org/x/tools/go/packages"
	"golang.org/x/tools/go/ssa"
	"golang.org/x/tools/go/ssa/ssautil"
)

type Business struct {
	Key       string   `json:"key"`
	Directory string   `json:"directory"`
	Symbols   []string `json:"symbols"`
	Makers    []string `json:"makers"`
}
type Substream struct {
	Key     string   `json:"key"`
	Symbols []string `json:"symbols"`
}
type Request struct {
	Root             string      `json:"root"`
	ServiceDirectory string      `json:"serviceDirectory"`
	Patterns         []string    `json:"patterns"`
	Business         []Business  `json:"business"`
	Substreams       []Substream `json:"substreams"`
}
type Step struct {
	Symbol string `json:"symbol"`
	File   string `json:"file"`
	Line   int    `json:"line"`
	Column int    `json:"column"`
}
type Link struct {
	Source string `json:"source"`
	Target string `json:"target"`
	// "instance" when the model function's own maker injects this SubStream;
	// "possible" when only the shared Go type could be resolved.
	Precision string `json:"precision"`
	Chain     []Step `json:"chain"`
}
type Gap struct {
	Key    string `json:"key"`
	Reason string `json:"reason"`
}
type Result struct {
	Links      []Link   `json:"links"`
	Unresolved []string `json:"unresolved"`
	// Type-level calls refuted by the instance's own injection, kept as evidence.
	Excluded []Link `json:"excluded"`
	Gaps     []Gap  `json:"gaps"`
}

func named(t types.Type) *types.Named {
	if p, ok := types.Unalias(t).(*types.Pointer); ok {
		t = p.Elem()
	}
	n, _ := types.Unalias(t).(*types.Named)
	return n
}

// Model functions may share one Go type through an alias, so the written name
// identifies the instance where types.Unalias would merge them again.
func declaredName(t types.Type) string {
	if a, ok := t.(*types.Alias); ok {
		if _, pointer := types.Unalias(a).(*types.Pointer); !pointer {
			return a.Obj().Name()
		}
		t = types.Unalias(a)
	}
	if p, ok := t.(*types.Pointer); ok {
		t = p.Elem()
	}
	if a, ok := t.(*types.Alias); ok {
		return a.Obj().Name()
	}
	if n, ok := t.(*types.Named); ok {
		return n.Obj().Name()
	}
	return ""
}

// A maker field holds the constructor of exactly one model function instance.
func makerField(field *types.Var) (string, *types.Named) {
	signature, ok := types.Unalias(field.Type()).(*types.Signature)
	if !ok || signature.Results().Len() != 2 || signature.Results().At(1).Type().String() != "error" {
		return "", nil
	}
	result := signature.Results().At(0).Type()
	if _, pointer := types.Unalias(result).(*types.Pointer); !pointer {
		return "", nil
	}
	return declaredName(result), named(result)
}

func structOf(value ssa.Value) *types.Struct {
	t := types.Unalias(value.Type())
	if p, ok := t.(*types.Pointer); ok {
		t = types.Unalias(p.Elem())
	}
	if n, ok := t.(*types.Named); ok {
		t = n.Underlying()
	}
	s, _ := t.(*types.Struct)
	return s
}

// Makers are assigned as function literals, possibly through a conditional.
func closures(value ssa.Value, seen map[ssa.Value]bool, out map[ssa.Value]bool) {
	if value == nil || seen[value] {
		return
	}
	seen[value] = true
	switch v := value.(type) {
	case *ssa.Function, *ssa.MakeClosure:
		out[value] = true
	case *ssa.ChangeType:
		closures(v.X, seen, out)
	case *ssa.Phi:
		for _, edge := range v.Edges {
			closures(edge, seen, out)
		}
	}
}

type wiring struct {
	instances []*types.Named
	declared  bool
	assigned  bool
	// Injection the analysis could not follow; refuting anything would then hide
	// a real call, so such an instance stays type-level.
	incomplete bool
	roots      map[*ssa.Function]bool
	targets    map[string]bool
}

// Only a type that can hold a SubStream may carry an injection; configuration
// values and identifiers cannot, while interfaces and closures are unknown.
func carries(t types.Type, depth int, seen map[types.Type]bool) bool {
	if t == nil || depth > 8 || seen[t] {
		return false
	}
	seen[t] = true
	switch v := types.Unalias(t).(type) {
	case *types.Basic:
		return false
	case *types.Named:
		return carries(v.Underlying(), depth+1, seen)
	case *types.Pointer:
		return carries(v.Elem(), depth+1, seen)
	case *types.Slice:
		return carries(v.Elem(), depth+1, seen)
	case *types.Array:
		return carries(v.Elem(), depth+1, seen)
	case *types.Chan:
		return carries(v.Elem(), depth+1, seen)
	case *types.Map:
		return carries(v.Key(), depth+1, seen) || carries(v.Elem(), depth+1, seen)
	case *types.Struct:
		for i := 0; i < v.NumFields(); i++ {
			if carries(v.Field(i).Type(), depth+1, seen) {
				return true
			}
		}
		return false
	}
	return true // interface, func, type parameter: the implementation is unknown
}

// A model function also runs the implementations its instance embeds, whose
// methods are promoted with the embedded receiver, not the declared one.
func embedded(t *types.Named, seen map[*types.Named]bool, out *[]*types.Named) {
	if t == nil || seen[t] {
		return
	}
	seen[t] = true
	*out = append(*out, t)
	fields, ok := t.Underlying().(*types.Struct)
	if !ok {
		return
	}
	for i := 0; i < fields.NumFields(); i++ {
		if field := fields.Field(i); field.Embedded() {
			embedded(named(field.Type()), seen, out)
		}
	}
}

func (w *wiring) runs(recv *types.Named) bool {
	for _, instance := range w.instances {
		if types.Identical(instance, recv) {
			return true
		}
	}
	return false
}

func contains(values []string, value string) bool {
	for _, v := range values {
		if v == value {
			return true
		}
	}
	return false
}
func inside(root, file string) bool {
	rel, err := filepath.Rel(root, file)
	return err == nil && rel != ".." && !strings.HasPrefix(rel, ".."+string(filepath.Separator)) && !filepath.IsAbs(rel)
}

func analyze(req Request) (Result, error) {
	result := Result{Links: []Link{}, Unresolved: []string{}, Excluded: []Link{}, Gaps: []Gap{}}
	pkgs, err := packages.Load(&packages.Config{Dir: req.Root, Mode: packages.LoadSyntax}, req.Patterns...)
	if err != nil {
		return result, err
	}
	// Helpers in other local modules also carry interface values and calls.
	// Load their bodies without expanding SSA to the SDK and all third-party code.
	initial := map[string]bool{}
	for _, p := range pkgs {
		initial[p.PkgPath] = true
	}
	var localDependencies []string
	packages.Visit(pkgs, func(p *packages.Package) bool {
		if !initial[p.PkgPath] && len(p.GoFiles) > 0 && inside(req.Root, p.GoFiles[0]) {
			localDependencies = append(localDependencies, p.PkgPath)
		}
		return true
	}, nil)
	if len(localDependencies) > 0 {
		sort.Strings(localDependencies)
		patterns := append(append([]string(nil), req.Patterns...), localDependencies...)
		pkgs, err = packages.Load(&packages.Config{Dir: req.Root, Mode: packages.LoadSyntax}, patterns...)
		if err != nil {
			return result, err
		}
	}
	var loadErrors []string
	packages.Visit(pkgs, nil, func(p *packages.Package) {
		for _, e := range p.Errors {
			if len(loadErrors) < 8 {
				loadErrors = append(loadErrors, e.Error())
			}
		}
	})
	if len(loadErrors) > 0 {
		return result, fmt.Errorf("Go project cannot be analyzed: %s", strings.Join(loadErrors, "\n"))
	}
	prog, _ := ssautil.Packages(pkgs, ssa.InstantiateGenerics)
	prog.Build()
	funcs := ssautil.AllFunctions(prog)
	position := func(f *ssa.Function) Step {
		p := prog.Fset.Position(f.Pos())
		rel, _ := filepath.Rel(req.Root, p.Filename)
		return Step{f.String(), filepath.ToSlash(rel), p.Line, p.Column}
	}
	file := func(f *ssa.Function) string { return prog.Fset.Position(f.Pos()).Filename }
	// Resolve the accessor's actual returned type, never infer identity from the
	// SubStream input/output types (multiple targets may share that signature).
	targets := map[string][]*ssa.Function{}
	accessors := map[*ssa.Function]string{}
	for _, sub := range req.Substreams {
		for f := range funcs {
			if !contains(sub.Symbols, f.Name()) || f.Signature.Recv() == nil {
				continue
			}
			recv := named(f.Signature.Recv().Type())
			if recv == nil || recv.Obj().Name() != "Service" {
				continue
			}
			if filepath.Dir(file(f)) != filepath.Join(req.ServiceDirectory, "internal", "app") {
				continue
			}
			for _, block := range f.Blocks {
				for _, inst := range block.Instrs {
					ret, ok := inst.(*ssa.Return)
					if !ok {
						continue
					}
					for _, value := range ret.Results {
						if box, ok := value.(*ssa.MakeInterface); ok {
							value = box.X
						} else {
							continue
						}
						method := types.NewMethodSet(value.Type()).Lookup(nil, "Consume")
						if method != nil {
							targets[sub.Key] = append(targets[sub.Key], prog.MethodValue(method))
							accessors[f] = sub.Key
						}
					}
				}
			}
		}
		if len(targets[sub.Key]) == 0 {
			result.Unresolved = append(result.Unresolved, sub.Key)
		}
	}
	graph := vta.CallGraph(funcs, nil)
	// The instance a model function runs as is decided by its own maker, so the
	// SubStreams injected there bound what this node can reach at run time.
	wirings := map[string]*wiring{}
	for _, b := range req.Business {
		wirings[b.Key] = &wiring{roots: map[*ssa.Function]bool{}, targets: map[string]bool{}}
	}
	// Accessors are reached through the service value itself, which the forward
	// walk already covers, so capturing it is not an unfollowed injection.
	var service *types.Named
	for f := range accessors {
		service = named(f.Signature.Recv().Type())
		break
	}
	// What a maker captures can carry the injection as much as what it calls.
	var capture func(value ssa.Value, w *wiring, seen map[ssa.Value]bool)
	capture = func(value ssa.Value, w *wiring, seen map[ssa.Value]bool) {
		if value == nil || seen[value] {
			return
		}
		seen[value] = true
		if !carries(value.Type(), 0, map[types.Type]bool{}) {
			return
		}
		if owner := named(value.Type()); owner != nil && service != nil && types.Identical(owner, service) {
			return
		}
		stored := func(address ssa.Value) {
			if referrers := address.Referrers(); referrers != nil {
				for _, referrer := range *referrers {
					if store, ok := referrer.(*ssa.Store); ok && store.Addr == address {
						capture(store.Val, w, seen)
					}
				}
			}
		}
		switch v := value.(type) {
		case *ssa.Call:
			if callee := v.Common().StaticCallee(); callee != nil {
				if key, ok := accessors[callee]; ok {
					w.targets[key] = true
					return
				}
				w.roots[callee] = true
			} else {
				w.incomplete = true
			}
			for _, argument := range v.Common().Args {
				capture(argument, w, seen)
			}
		case *ssa.MakeClosure:
			if fn, ok := v.Fn.(*ssa.Function); ok {
				w.roots[fn] = true
			}
			for _, binding := range v.Bindings {
				capture(binding, w, seen)
			}
		case *ssa.UnOp:
			capture(v.X, w, seen)
		case *ssa.FieldAddr:
			capture(v.X, w, seen)
			stored(v)
		case *ssa.IndexAddr:
			capture(v.X, w, seen)
			stored(v)
		case *ssa.Alloc:
			stored(v)
		case *ssa.MakeInterface:
			capture(v.X, w, seen)
		case *ssa.ChangeType:
			capture(v.X, w, seen)
		case *ssa.Convert:
			capture(v.X, w, seen)
		case *ssa.Extract:
			capture(v.Tuple, w, seen)
		case *ssa.Phi:
			for _, edge := range v.Edges {
				capture(edge, w, seen)
			}
		case *ssa.Const, *ssa.Function:
		default:
			w.incomplete = true // a parameter, free variable or global we cannot follow
		}
	}
	// A declared maker already identifies the instance; its assignments then
	// tell which SubStreams were actually injected into that instance.
	owners := map[*types.Var][]string{}
	for _, pkg := range prog.AllPackages() {
		for _, member := range pkg.Members {
			declaration, ok := member.(*ssa.Type)
			if !ok || !inside(req.Root, prog.Fset.Position(declaration.Object().Pos()).Filename) {
				continue
			}
			fields, ok := types.Unalias(declaration.Type()).Underlying().(*types.Struct)
			if !ok {
				continue
			}
			for i := 0; i < fields.NumFields(); i++ {
				field := fields.Field(i)
				symbol, instance := makerField(field)
				if symbol == "" {
					continue
				}
				for _, b := range req.Business {
					if !contains(b.Symbols, symbol) && !contains(b.Makers, field.Name()) {
						continue
					}
					w := wirings[b.Key]
					w.declared = true
					embedded(instance, map[*types.Named]bool{}, &w.instances)
					owners[field] = append(owners[field], b.Key)
				}
			}
		}
	}
	for f := range funcs {
		if strings.HasSuffix(file(f), "_test.go") || !inside(req.Root, file(f)) {
			continue
		}
		for _, block := range f.Blocks {
			for _, inst := range block.Instrs {
				store, ok := inst.(*ssa.Store)
				if !ok {
					continue
				}
				addr, ok := store.Addr.(*ssa.FieldAddr)
				if !ok {
					continue
				}
				fields := structOf(addr.X)
				if fields == nil || addr.Field >= fields.NumFields() {
					continue
				}
				keys := owners[fields.Field(addr.Field)]
				if len(keys) == 0 {
					continue
				}
				assignments := map[ssa.Value]bool{}
				closures(store.Val, map[ssa.Value]bool{}, assignments)
				for _, key := range keys {
					w := wirings[key]
					w.assigned = true
					if len(assignments) == 0 {
						w.incomplete = true // an opaque maker value
					}
					for value := range assignments {
						switch maker := value.(type) {
						case *ssa.Function:
							w.roots[maker] = true
						case *ssa.MakeClosure:
							if fn, ok := maker.Fn.(*ssa.Function); ok {
								w.roots[fn] = true
							}
							for _, binding := range maker.Bindings {
								capture(binding, w, map[ssa.Value]bool{})
							}
						}
					}
				}
			}
		}
	}
	for _, w := range wirings {
		seen := map[*callgraph.Node]bool{}
		queue := []*callgraph.Node{}
		for f := range w.roots {
			if n := graph.Nodes[f]; n != nil {
				queue = append(queue, n)
			}
		}
		for len(queue) > 0 {
			current := queue[0]
			queue = queue[1:]
			if seen[current] {
				continue
			}
			seen[current] = true
			for _, edge := range current.Out {
				callee := edge.Callee.Func
				if callee == nil {
					continue
				}
				if key, ok := accessors[callee]; ok {
					w.targets[key] = true
				}
				if name := file(callee); name == "" || inside(req.Root, name) {
					queue = append(queue, edge.Callee)
				}
			}
		}
	}
	business := map[*ssa.Function][]string{}
	for f := range funcs {
		// A generic implementation is analyzed as its instantiation, which is
		// synthetic but declared in ordinary source.
		declaration := f
		if origin := f.Origin(); origin != nil {
			declaration = origin
		}
		if f.Parent() != nil || (f.Synthetic != "" && f.Origin() == nil) {
			continue
		}
		p := prog.Fset.Position(declaration.Pos())
		name := declaration.Name()
		var recv *types.Named
		if signature := f.Signature.Recv(); signature != nil {
			if recv = named(signature.Type()); recv != nil {
				name = recv.Obj().Name()
			}
		}
		for _, b := range req.Business {
			// An aliased or reused implementation is still this node's code when
			// the node's own maker builds exactly that type.
			byInstance := recv != nil && wirings[b.Key].runs(recv)
			bySymbol := filepath.Clean(filepath.Dir(p.Filename)) == filepath.Clean(b.Directory) &&
				contains(b.Symbols, name)
			if (byInstance || bySymbol) && !contains(business[f], b.Key) {
				business[f] = append(business[f], b.Key)
			}
		}
	}
	allowed := func(f *ssa.Function) bool {
		name := file(f)
		if f.Synthetic != "" && name == "" {
			return true
		} // compiler method wrappers
		return inside(req.Root, name) && !strings.HasSuffix(name, ".generated.go") && !strings.HasSuffix(name, "_test.go")
	}
	type visit struct {
		node  *callgraph.Node
		chain []Step
	}
	unique := map[string]Link{}
	excluded := map[string]Link{}
	for target, functions := range targets {
		queue := []visit{}
		for _, f := range functions {
			if n := graph.Nodes[f]; n != nil {
				queue = append(queue, visit{n, []Step{position(f)}})
			}
		}
		seen := map[*callgraph.Node]bool{}
		for len(queue) > 0 {
			current := queue[0]
			queue = queue[1:]
			if seen[current.node] {
				continue
			}
			seen[current.node] = true
			if roots := business[current.node.Func]; len(roots) > 0 {
				for _, root := range roots {
					key := root + "\x00" + target
					if _, ok := unique[key]; ok {
						continue
					}
					w := wirings[root]
					if w.targets[target] {
						unique[key] = Link{root, target, "instance", current.chain}
						continue
					}
					// Only a fully followed injection may refute a possible call.
					if len(w.targets) > 0 && !w.incomplete {
						excluded[key] = Link{root, target, "instance", current.chain}
						continue
					}
					unique[key] = Link{root, target, "possible", current.chain}
				}
				continue // never cross a business-function boundary
			}
			incoming := append([]*callgraph.Edge(nil), current.node.In...)
			sort.Slice(incoming, func(i, j int) bool { return incoming[i].Caller.Func.String() < incoming[j].Caller.Func.String() })
			for _, edge := range incoming {
				caller := edge.Caller.Func
				if caller == nil || !allowed(caller) {
					continue
				}
				chain := current.chain
				if p := prog.Fset.Position(edge.Pos()); p.IsValid() {
					rel, _ := filepath.Rel(req.Root, p.Filename)
					chain = append([]Step{{caller.String(), filepath.ToSlash(rel), p.Line, p.Column}}, chain...)
				}
				queue = append(queue, visit{edge.Caller, chain})
			}
		}
	}
	gaps := map[string]string{}
	for _, link := range unique {
		result.Links = append(result.Links, link)
		if link.Precision == "possible" {
			w := wirings[link.Source]
			reason := "no maker declares this instance; calls are type-level only"
			if w.declared && !w.assigned {
				reason = "maker is never assigned; calls are type-level only"
			} else if w.incomplete {
				reason = "maker injection cannot be followed; calls are type-level only"
			} else if w.assigned {
				reason = "maker injects no SubStream; calls are type-level only"
			}
			gaps[link.Source] = reason
		}
	}
	for _, link := range excluded {
		result.Excluded = append(result.Excluded, link)
	}
	for key, reason := range gaps {
		result.Gaps = append(result.Gaps, Gap{key, reason})
	}
	order := func(links []Link) {
		sort.Slice(links, func(i, j int) bool {
			a, b := links[i], links[j]
			if a.Source != b.Source {
				return a.Source < b.Source
			}
			return a.Target < b.Target
		})
	}
	order(result.Links)
	order(result.Excluded)
	sort.Slice(result.Gaps, func(i, j int) bool { return result.Gaps[i].Key < result.Gaps[j].Key })
	sort.Strings(result.Unresolved)
	return result, nil
}

func main() {
	var req Request
	if err := json.NewDecoder(os.Stdin).Decode(&req); err != nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(1)
	}
	result, err := analyze(req)
	if err != nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(1)
	}
	if err := json.NewEncoder(os.Stdout).Encode(result); err != nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(1)
	}
}
