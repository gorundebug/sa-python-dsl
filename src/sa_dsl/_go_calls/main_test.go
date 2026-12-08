package main

import (
	"os"
	"path/filepath"
	"reflect"
	"testing"
)

func TestMakersHelpersAndMultipleBusinessOwners(t *testing.T) {
	t.Setenv("GOWORK", "off")
	root := t.TempDir()
	files := map[string]string{
		"go.mod":         "module fixture\n\ngo 1.25.0\n",
		"svc/api/api.go": `package api; type Stream interface { Consume(int) }`,
		"svc/internal/functions/work/work.go": `package work
 import "fixture/svc/api"
 import "fixture/shared"
 type First struct { Stream api.Stream }
 func (f *First) Process() { helper(f.Stream) }
 func helper(s api.Stream) { invoke(func(){shared.Invoke(s,1)}) }
 func invoke(f func()) { f() }
 type Second struct { Other api.Stream }
 func (f *Second) Process() { f.Other.Consume(2) }
 // Recursion must terminate during analysis.
 func recursive(s api.Stream, n int) { if n>0 { recursive(s,n-1) }; s.Consume(n) }
 func Unowned(s api.Stream) { recursive(s,1) }
 `,
		// This local helper is imported but is outside the ./svc/... pattern.
		"shared/invoke.go": `package shared
 import "fixture/svc/api"
 func Invoke(s api.Stream, n int) { s.Consume(n) }
 `,
		"svc/internal/app/substreams.generated.go": `package app
 import "fixture/svc/api"
 type Service struct{}
 type a struct{}; func(a) Consume(int){}
 type b struct{}; func(b) Consume(int){}
 type c struct{}; func(c) Consume(int){}
 func(*Service) Alpha() api.Stream { return a{} }
 func(*Service) Beta() api.Stream { return b{} }
 func(*Service) Orphan() api.Stream { return c{} }
 `,
		"svc/internal/app/makers.go": `package app
 import "fixture/svc/internal/functions/work"
 func Makers(s *Service, choose bool) (*work.First,*work.Second) {
   first:=func()*work.First{return &work.First{Stream:s.Alpha()}}
   second:=&work.Second{Other:s.Beta()}
   if choose {second.Other=s.Alpha()}
   return first(),second
 }
 func NoBusiness(s *Service){work.Unowned(s.Orphan())}
 `,
	}
	for name, body := range files {
		p := filepath.Join(root, name)
		if err := os.MkdirAll(filepath.Dir(p), 0700); err != nil {
			t.Fatal(err)
		}
		if err := os.WriteFile(p, []byte(body), 0600); err != nil {
			t.Fatal(err)
		}
	}
	work := filepath.Join(root, "svc/internal/functions/work")
	request := Request{Root: root, ServiceDirectory: filepath.Join(root, "svc"), Patterns: []string{"./svc/..."}, Business: []Business{
		{Key: "first", Directory: work, Symbols: []string{"First"}},
		{Key: "firstReused", Directory: work, Symbols: []string{"First"}},
		{Key: "second", Directory: work, Symbols: []string{"Second"}},
	}, Substreams: []Substream{{"alpha", []string{"Alpha"}}, {"beta", []string{"Beta"}}, {"orphan", []string{"Orphan"}}, {"absent", []string{"Absent"}}}}
	result, err := analyze(request)
	if err != nil {
		t.Fatal(err)
	}
	got := [][2]string{}
	for _, link := range result.Links {
		got = append(got, [2]string{link.Source, link.Target})
		if len(link.Chain) < 2 {
			t.Fatalf("missing evidence: %+v", link)
		}
		for _, step := range link.Chain {
			if step.Line < 1 || step.File == "" || filepath.IsAbs(step.File) {
				t.Fatalf("invalid location: %+v", step)
			}
		}
	}
	want := [][2]string{{"first", "alpha"}, {"firstReused", "alpha"}, {"second", "alpha"}, {"second", "beta"}}
	if !reflect.DeepEqual(got, want) {
		t.Fatalf("got %v, want %v", got, want)
	}
	// Without maker wiring the result stays type-level and says so.
	for _, link := range result.Links {
		if link.Precision != "possible" {
			t.Fatalf("unexpected precision: %+v", link)
		}
	}
	if len(result.Excluded) != 0 {
		t.Fatal(result.Excluded)
	}
	if len(result.Gaps) != 3 {
		t.Fatal(result.Gaps)
	}
	for _, gap := range result.Gaps {
		if gap.Reason != "no maker declares this instance; calls are type-level only" {
			t.Fatal(gap)
		}
	}
	if !reflect.DeepEqual(result.Unresolved, []string{"absent"}) {
		t.Fatal(result.Unresolved)
	}
	// With no model business functions, even valid concrete calls produce no links.
	request.Business = nil
	result, err = analyze(request)
	if err != nil {
		t.Fatal(err)
	}
	if len(result.Links) != 0 {
		t.Fatal(result.Links)
	}
}

// One Go implementation serves several model functions through aliases; only
// each instance's own maker decides which SubStream it can reach.
func TestInstanceWiringSeparatesAliasedImplementations(t *testing.T) {
	t.Setenv("GOWORK", "off")
	root := t.TempDir()
	files := map[string]string{
		"go.mod":         "module fixture\n\ngo 1.25.0\n",
		"svc/api/api.go": `package api; type Stream interface { Consume(int) }`,
		"svc/internal/functions/work/work.go": `package work
 import "fixture/svc/api"
 type Prepared struct { graph api.Stream; recovery api.Stream }
 type Manual = Prepared
 type Reprocessing = Prepared
 // An embedded implementation runs with its own receiver, not the outer one.
 type Retry struct { *Prepared }
 func NewPrepared(graph api.Stream, recovery api.Stream) (*Prepared, error) { return &Prepared{graph,recovery}, nil }
 func NewRetry(graph api.Stream) (*Retry, error) { inner,err := NewPrepared(graph,nil); return &Retry{inner}, err }
 func (f *Prepared) Process() { f.graph.Consume(1); if f.recovery != nil { f.recovery.Consume(2) } }
 `,
		"svc/internal/app/substreams.generated.go": `package app
 import "fixture/svc/api"
 type Service struct{ makers serviceMakers }
 type a struct{}; func(a) Consume(int){}
 type b struct{}; func(b) Consume(int){}
 type c struct{}; func(c) Consume(int){}
 type d struct{}; func(d) Consume(int){}
 func(*Service) Alpha() api.Stream { return a{} }
 func(*Service) Beta() api.Stream { return b{} }
 func(*Service) Gamma() api.Stream { return c{} }
 func(*Service) Delta() api.Stream { return d{} }
 type e struct{}; func(e) Consume(int){}
 func(*Service) Epsilon() api.Stream { return e{} }
 `,
		"svc/internal/app/makers.generated.go": `package app
 import "fixture/svc/internal/functions/work"
 type serviceMakers struct {
   workPreparedMaker      func() (*work.Prepared, error)
   workManualMaker        func() (*work.Manual, error)
   workReprocessingMaker  func() (*work.Reprocessing, error)
   workRetryMaker         func() (*work.Retry, error)
 }
 `,
		"svc/internal/app/wiring.go": `package app
 import "fixture/svc/internal/functions/work"
 func wire(s *Service, version int) {
   s.makers.workPreparedMaker = func() (*work.Prepared, error) { return work.NewPrepared(s.Alpha(), s.Gamma()) }
   s.makers.workManualMaker = func() (*work.Manual, error) {
     if version == 1 { return work.NewPrepared(s.Beta(), s.Delta()) }
     return work.NewPrepared(s.Beta(), nil)
   }
   s.makers.workRetryMaker = func() (*work.Retry, error) { return work.NewRetry(s.Epsilon()) }
 }
 `,
	}
	for name, body := range files {
		p := filepath.Join(root, name)
		if err := os.MkdirAll(filepath.Dir(p), 0700); err != nil {
			t.Fatal(err)
		}
		if err := os.WriteFile(p, []byte(body), 0600); err != nil {
			t.Fatal(err)
		}
	}
	work := filepath.Join(root, "svc/internal/functions/work")
	request := Request{Root: root, ServiceDirectory: filepath.Join(root, "svc"), Patterns: []string{"./svc/..."},
		Business: []Business{
			{Key: "prepared", Directory: work, Symbols: []string{"Prepared"}},
			{Key: "manual", Directory: work, Symbols: []string{"Manual"}},
			// A model function whose maker is declared but never assigned.
			{Key: "reprocessing", Directory: work, Symbols: []string{"Reprocessing"}},
			{Key: "retry", Directory: work, Symbols: []string{"Retry"}},
		},
		Substreams: []Substream{{"alpha", []string{"Alpha"}}, {"beta", []string{"Beta"}},
			{"gamma", []string{"Gamma"}}, {"delta", []string{"Delta"}}, {"epsilon", []string{"Epsilon"}}}}
	result, err := analyze(request)
	if err != nil {
		t.Fatal(err)
	}
	got := [][3]string{}
	for _, link := range result.Links {
		got = append(got, [3]string{link.Source, link.Target, link.Precision})
	}
	want := [][3]string{
		{"manual", "beta", "instance"}, {"manual", "delta", "instance"},
		{"prepared", "alpha", "instance"}, {"prepared", "gamma", "instance"},
		// Reprocessing shares the type, so its calls stay possible, not refuted.
		{"reprocessing", "alpha", "possible"}, {"reprocessing", "beta", "possible"},
		{"reprocessing", "delta", "possible"}, {"reprocessing", "epsilon", "possible"},
		{"reprocessing", "gamma", "possible"},
		// The outer instance runs the embedded implementation with its own SubStream.
		{"retry", "epsilon", "instance"},
	}
	if !reflect.DeepEqual(got, want) {
		t.Fatalf("got %v, want %v", got, want)
	}
	refuted := [][2]string{}
	for _, link := range result.Excluded {
		refuted = append(refuted, [2]string{link.Source, link.Target})
		if len(link.Chain) == 0 {
			t.Fatalf("refuted link without evidence: %+v", link)
		}
	}
	if !reflect.DeepEqual(refuted, [][2]string{{"manual", "alpha"}, {"manual", "epsilon"}, {"manual", "gamma"},
		{"prepared", "beta"}, {"prepared", "delta"}, {"prepared", "epsilon"},
		{"retry", "alpha"}, {"retry", "beta"}, {"retry", "delta"}, {"retry", "gamma"}}) {
		t.Fatal(refuted)
	}
	if !reflect.DeepEqual(result.Gaps, []Gap{{"reprocessing", "maker is never assigned; calls are type-level only"}}) {
		t.Fatal(result.Gaps)
	}
}

// Injection reaches an instance in several shapes; the overlay must stay truthful
// in each, and must not refute anything it could not follow.
func TestInjectionShapes(t *testing.T) {
	t.Setenv("GOWORK", "off")
	root := t.TempDir()
	files := map[string]string{
		"go.mod":         "module fixture\n\ngo 1.25.0\n",
		"svc/api/api.go": `package api; type Stream interface { Consume(int) }`,
		"svc/internal/functions/work/work.go": `package work
 import "fixture/svc/api"
 type Helper struct { S api.Stream }
 // A goroutine and a deferred call are still this function's calls.
 func (f *Helper) Process() { go f.S.Consume(1); defer f.S.Consume(2) }
 type Captured struct { S api.Stream }
 func (f *Captured) Process() { f.S.Consume(1) }
 type Mixed struct { A api.Stream; B api.Stream }
 func (f *Mixed) Process() { f.A.Consume(1); f.B.Consume(2) }
 type Shared struct { S api.Stream }
 func (f *Shared) Process() { f.S.Consume(1) }
 type Bound struct { S api.Stream }
 func (f *Bound) Process() { f.S.Consume(1) }
 // A generic implementation keeps its declared name after instantiation.
 type Generic[T any] struct { S api.Stream; Seed T }
 func (f *Generic[T]) Process() { f.S.Consume(1) }
 `,
		"svc/internal/app/substreams.generated.go": `package app
 import "fixture/svc/api"
 type Service struct{ makers serviceMakers }
 type a struct{}; func(a) Consume(int){}
 type b struct{}; func(b) Consume(int){}
 type c struct{}; func(c) Consume(int){}
 type d struct{}; func(d) Consume(int){}
 type e struct{}; func(e) Consume(int){}
 type f struct{}; func(f) Consume(int){}
 func(*Service) One() api.Stream { return a{} }
 func(*Service) Two() api.Stream { return b{} }
 func(*Service) Three() api.Stream { return c{} }
 func(*Service) Four() api.Stream { return d{} }
 func(*Service) Five() api.Stream { return e{} }
 func(*Service) Six() api.Stream { return f{} }
 type g struct{}; func(g) Consume(int){}
 func(*Service) Seven() api.Stream { return g{} }
 `,
		"svc/internal/app/makers.generated.go": `package app
 import "fixture/svc/internal/functions/work"
 type serviceMakers struct {
   workHelperMaker   func() (*work.Helper, error)
   workCapturedMaker func() (*work.Captured, error)
   workMixedMaker    func() (*work.Mixed, error)
   workSharedMaker   func() (*work.Shared, error)
   workBoundMaker    func() (*work.Bound, error)
   workGenericMaker  func() (*work.Generic[int], error)
 }
 `,
		"svc/internal/app/wiring.go": `package app
 import "fixture/svc/api"
 import "fixture/svc/internal/functions/work"
 type capabilities struct { stream api.Stream }
 func newCapabilities(s *Service) *capabilities { return &capabilities{stream: s.Four()} }
 // The maker delegates to a helper that performs the injection.
 func build(s *Service) (*work.Helper, error) { return &work.Helper{S: s.One()}, nil }
 func (s *Service) makeBound() (*work.Bound, error) { return &work.Bound{S: s.Six()}, nil }
 func (s *Service) wire(caps *capabilities) {
   s.makers.workHelperMaker = func() (*work.Helper, error) { return build(s) }
   // The handle is resolved before the maker and captured by it.
   handle := s.Two()
   s.makers.workCapturedMaker = func() (*work.Captured, error) { return &work.Captured{S: handle}, nil }
   // One injection is visible, the other arrives inside an opaque dependency.
   s.makers.workMixedMaker = func() (*work.Mixed, error) { return &work.Mixed{A: s.Three(), B: caps.stream}, nil }
   s.makers.workSharedMaker = func() (*work.Shared, error) { return &work.Shared{S: s.Five()}, nil }
   s.makers.workBoundMaker = s.makeBound
   s.makers.workGenericMaker = func() (*work.Generic[int], error) { return &work.Generic[int]{S: s.Seven()}, nil }
 }
 // The generated runtime boxes each handler and calls it through an interface.
 type processor interface { Process() }
 func use(p processor) { p.Process() }
 func start(s *Service) {
   s.wire(newCapabilities(s))
   if h, err := s.makers.workGenericMaker(); err == nil { use(h) }
 }
 `,
	}
	for name, body := range files {
		p := filepath.Join(root, name)
		if err := os.MkdirAll(filepath.Dir(p), 0700); err != nil {
			t.Fatal(err)
		}
		if err := os.WriteFile(p, []byte(body), 0600); err != nil {
			t.Fatal(err)
		}
	}
	work := filepath.Join(root, "svc/internal/functions/work")
	request := Request{Root: root, ServiceDirectory: filepath.Join(root, "svc"), Patterns: []string{"./svc/..."},
		Business: []Business{
			{Key: "helper", Directory: work, Symbols: []string{"Helper"}},
			{Key: "captured", Directory: work, Symbols: []string{"Captured"}},
			{Key: "mixed", Directory: work, Symbols: []string{"Mixed"}},
			// One maker, one instance, two model nodes reusing it.
			{Key: "sharedA", Directory: work, Symbols: []string{"Shared"}},
			{Key: "sharedB", Directory: work, Symbols: []string{"Shared"}},
			{Key: "bound", Directory: work, Symbols: []string{"Bound"}},
			{Key: "generic", Directory: work, Symbols: []string{"Generic"}},
		},
		Substreams: []Substream{{"one", []string{"One"}}, {"two", []string{"Two"}}, {"three", []string{"Three"}},
			{"four", []string{"Four"}}, {"five", []string{"Five"}}, {"six", []string{"Six"}},
			{"seven", []string{"Seven"}}}}
	result, err := analyze(request)
	if err != nil {
		t.Fatal(err)
	}
	got := [][3]string{}
	for _, link := range result.Links {
		got = append(got, [3]string{link.Source, link.Target, link.Precision})
	}
	want := [][3]string{
		{"bound", "six", "instance"},
		{"captured", "two", "instance"},
		{"generic", "seven", "instance"},
		{"helper", "one", "instance"},
		// What the maker shows stays precise; the rest is not refuted.
		{"mixed", "four", "possible"}, {"mixed", "three", "instance"},
		{"sharedA", "five", "instance"}, {"sharedB", "five", "instance"},
	}
	if !reflect.DeepEqual(got, want) {
		t.Fatalf("got %v, want %v", got, want)
	}
	if len(result.Excluded) != 0 {
		t.Fatal(result.Excluded)
	}
	if !reflect.DeepEqual(result.Gaps, []Gap{{"mixed", "maker injection cannot be followed; calls are type-level only"}}) {
		t.Fatal(result.Gaps)
	}
}
