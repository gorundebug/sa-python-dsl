"""Project-independent guidance and shared catalog for implementation checks."""

import json
from importlib.resources import files

ARCHITECTURE_RULES = json.loads(files("sa_dsl").joinpath("architecture_rules.generated.json").read_text(encoding="utf-8"))

GUIDANCE_RESOURCES = {
    "modeling": "servicegen://authoring/business-modeling",
    "implementation": "servicegen://authoring/implementation-guidelines",
    "review": "servicegen://authoring/review-checklist",
    "rules": "servicegen://authoring/architecture-rules",
}

SERVER_INSTRUCTIONS = """Service Architect uses typed Python as the editable architecture source;
canonical YAML is generated interchange. Inspect business tasks for the project.
Read the existing architecture with inspect_graph: its overview covers the whole
project; select a service, pipeline, node or connector for complete definitions.
For questions about what a pipeline does, use inspect_pipeline first. It returns
the declared execution flow, business function descriptions and contracts without
reading implementation code. Use designer_view with the same pipeline selector and
display options to show it visually; svg_viewer opens an SVG viewer from the local URL.
Use activity_diagram for a UML-style activity view with service swimlanes, guards,
merge/split/join and optional error or declared-call associations. Open its ui.fallbackUrl.
Before a change read the choice topic named by the task or the relevant action
gate in servicegen://authoring/change-gates. Implement generated functions one at
a time: call next_task, then task_context with the returned task path for its
checklist, model bindings, pipeline, contracts, rules, files and canonical examples.
Use find_canonical_examples(language, operator, connector, feature) for targeted
SDK examples; language alone lists available coverage. Write the function and its
tests, complete the task, then
call next_task again. After implementing, use
servicegen://authoring/review-queue and next_review_item for affected tasks;
record exact evidence using answer_review_item. Read a finding's guidance URI
when returned and resolve it. Run the generated architecture-check verification. A rule absent
from diagnostics can still require review or be unverified. Keep spec checklists
and verified task progress current. Keep meaningful business
stages visible without expanding source-code AST. Each independent handler owns
its pipeline and stream instances; reuse function implementations, not handler
nodes. Inspect existing SDK contracts and canonical examples before adding custom
orchestration or proposing SDK changes. Inject narrow capabilities through makers
and carry business data in typed messages. For process changes, edit the model,
validate/export, generate/merge, implement and verify the generated path within the
user's authorized scope. These resources are guidance, not extra DSL fields or
proof that a backend supports an operation. Authoring, validation, canonical
export, implementation and architecture-check all run locally; only generation
calls the Service Architect service and needs an API key. When it is absent or
rejected, generation reports SA_AUTH_REQUIRED: call begin_sign_in, reply with its
link and code and end your turn; when the person answers, call complete_sign_in and
repeat the generation. For a new system in a workspace without a project call
init_project first. Never ask for a
password or a key in chat. Use the generated project entrypoints
for builds, container preparation, Docker Compose and Kubernetes; extend their
supported hooks/profiles/values for local and test environments instead of
creating independent build or deployment paths. Build, test, lint and generate
code in Docker through make; do not install tools or packages on the developer's
machine or call pytest, go test, npm, cargo or cmake there. Before running any
command by hand, run `make help` in the project root, and in the directory of the
service when the work concerns one service: use the listed target if there is one.
If a target is missing or marked [host], add a Docker target to the root Makefile; if a tool is missing,
add it to the Dockerfile. In business code never lose the cause of a failure: an error
returned or raised because of another one always wraps the original and says what was
being done (%w in Go, raise ... from in Python, cause in TypeScript, source() in Rust,
std::throw_with_nested in C++). Do not replace it with a general message, keep only its
text, or ignore it; hide details only in the public response, after logging the complete
error. Test every deployment change in both Compose and
Kubernetes. Add databases, brokers and similar services to Kubernetes through their
operators. See containers and kubernetesEnvironment in
servicegen://semantics/project-surface. Before writing an endpoint handler or a
function that splits or joins messages, read requestIdentity in
servicegen://authoring/endpoint-handlers: the stream ID in the context returns results to the waiting request."""

IMPLEMENTATION_GUIDE = {
    "purpose": "Implement the modeled process using existing SDK execution contracts, with cohesive business code and independently editable handler flows.",
    "scope": "Project-independent engineering guidance. Project requirements, authorization and backend capabilities still determine the actual design. This resource does not enforce model validation.",
    "modelingResource": GUIDANCE_RESOURCES["modeling"],
    "reviewResource": GUIDANCE_RESOURCES["review"],
    "architectureRulesResource": GUIDANCE_RESOURCES["rules"],
    "ruleGroups": ARCHITECTURE_RULES["groups"]["implementation"],
    "workflow": [
        "Inspect generated business tasks via inspect_business_tasks and obtain the full context of each affected task via task_context before implementation. Use find_canonical_examples for matching SDK/operator/connector examples and feature discovery. Identify affected tasks, update their checklists, then run the generated architecture-check and record verification evidence for the completed connected work. Consult every rule status; review_required and unverified are not acceptance.",
        "For process-level changes: inspect typed Python and relevant SDK contracts, edit the model, validate and review the semantic diff, export, generate/merge, then implement the generated contracts. Do not retrofit the graph after building a different orchestration in code.",
        "Implementation-only changes preserving process contracts need not change the model or regenerate unrelated code.",
        "Complete one connected functional change before heavyweight acceptance. Prepare tests with the implementation; use cheap focused feedback as needed, then verify the affected generated paths together. Do not alternate full acceptance with edits to individual fields.",
        "Fix in-scope implementation and fixture errors without repeated permission requests. Respect actual access restrictions and out-of-scope actions; do not weaken expected behavior just to make checks pass.",
        "Track implemented versus verified work and remaining limitations in one functional plan. Reopen accepted work only for relevant changes or new evidence; an unreproduced historical failure is not a proven fix.",
    ],
    "frameworkFirst": [
        "Assume the SDK may already support the requirement. Inspect the selected implementation's contracts, capabilities and canonical examples before concluding that it needs an extension.",
        "Use supported Input/Sink endpoints, Cron, Delay, result/error paths, pools and request lifecycle for their declared jobs. Do not hide a Kafka consumer/producer, scheduler or background processing loop inside Process or a Custom Sink when a standard endpoint covers it.",
        "A Custom source/sink is appropriate for a genuinely unsupported boundary, not a way to conceal an available native transport. SQL, codecs, indexes and cohesive algorithms can remain ordinary business code; not every library call needs a node.",
        "Do not preserve an awkward custom design by adding duplicate dispatchers, registries, queues, completion machines or wrappers. Renaming that machinery does not remove it.",
        "Business-specific batching, policy and state remain in application capabilities and supported endpoint properties/configuration. Do not add application-specific fields to the DSL, API or SDK.",
    ],
    "handlerOwnership": [
        "Each callable SubStream body owns a separate named pipeline. Return through its own entry, not directly to a transport Input or another callable entry. The caller owns its transport reply; do not duplicate delivery to a transport and a callable collector through Split. Internal business branching and modeled Sink operations remain valid.",
        "Every independent handler has its own named pipeline and fresh processing, error and reply nodes. A reader must be able to change this handler's flow without changing another handler's topology.",
        "Reuse the same function identity/package across distinct nodes. Model factories may create similar flows but must return fresh nodes per handler. Shared libraries or state do not imply shared graph nodes.",
        "Do not merge unrelated inputs just because their types or implementations match, or add a reply-routing Case/Split solely to undo that merge. Preserve each endpoint's SDK request/reply lifecycle.",
        "A deliberate single endpoint with one request/response contract may use a bounded event discriminator. Use Case when processing differs; do not create identical branches for every enum value. Different contracts stay separate.",
        "Real business joins, fan-out, callable SubStreams and shared transport/service boundaries remain valid when they have an explicit process purpose. Reducing node count alone is not that purpose.",
    ],
    "functionImplementations": [
        "Preserve each generated business-function type with its own execution method and maker. Do not replace that type with an alias to another business function or a shared implementation, or erase its boundary through inherited/embedded execution methods.",
        "Extract reusable implementation logic into a separate non-generated package/module. Each business function delegates explicitly; its maker injects that stage's own dependencies. If multiple nodes intentionally use the same modeled function identity, reuse that identity directly rather than declaring distinct functions and aliasing them afterwards.",
        "Generated transport and type-contract aliases are not business-function substitutions. Audit actual declarations and fresh generator output before attributing an alias to generation. After correcting a substitution, inspect sibling functions, constructor return types and maker wiring; verify each affected generated path independently.",
    ],
    "makerDependencies": {
        "documentation": "In Go, place maker documentation above the maker function declaration and document its Dependencies type separately.",
        "propertyDefaults": "String, Bool, Int and Duration support defaults only for absent keys. Go exposes Or methods; Rust uses _or; Python/TypeScript accept an optional second argument and C++ overloads the same reader name. Null, malformed values and conversion errors still fail; zero, false and empty strings are preserved. Other readers have no default form. Duration defaults use the reader return type/units, not numeric-input milliseconds.",
        "configUpdates": "A maker may register a service-lifetime listener with VerifyConfig and ApplyConfig (canonical language spelling). No initial replay: use the concrete maker config initially. The SDK invokes every pure VerifyConfig before any ApplyConfig; any verification error or panic rejects the candidate without application. Verify does not create external resources or retain prepared state. Apply receives the same immutable candidate, repeats deterministic parsing and safely publishes node-owned state. Apply has no error return; unexpected parsing errors must propagate as programming contract violations, never silently return. The developer owns synchronization, resource lifetimes and nondeterministic operations; SDK adds no discard/release hooks or universal state holder. A typical example verifies parseSettings(cfg), then apply repeats parseSettings(cfg), panics/throws on unexpected failure and atomically stores one immutable settings reference; readers load it once per coherent operation. Reload success is counted only after all apply calls complete. Logs and metrics identify the node; observed and applied generations differ on rejection. No request-wide generation consistency is promised. Do not recursively publish or wait for shutdown inside listeners. Subscriptions stop before handler destruction; no manual unsubscribe. Temporal Workflows retain history-recorded configuration and must not consume service hot reload.",
        "configuration": "Dependencies inject external capabilities, not a second transport for a node's adjustable scalar configuration. Read such settings from the owning stream/endpoint configuration and its typed Properties reader; arbitrary keys remain supported with their exact case through load, override and snapshots. Use typed String/Bool/Int/Uint/Float/Duration/Object/Array accessors (language spelling), distinguish missing from malformed values, and never downcast a raw property map. Duration strings include ns/us/ms/s/m/h and numeric values mean milliseconds. Validate them at the appropriate initialization boundary. At maker initialization use the directly supplied typed config. Generated wiring must select a concrete named config field statically; do not resolve maker configuration by ID or name at runtime. Keep stream properties distinct from endpoint properties; during execution use the actual StreamContext/runtime.Stream contract. Private implementation constructors may receive already validated typed options; do not duplicate user configuration in a generated Dependencies bag merely for convenience. If a native endpoint lacks the necessary configuration/lifecycle context, identify the SDK contract gap instead of hiding it behind an application service locator or an otherwise unnecessary callable wrapper.",
        "contract": "Every generated business function owns an initially empty, user-editable FunctionNameDependencies type. Its own maker accepts typed nullable dependencies as its final (fourth) argument; the default generated wrapper supplies null. The registered callback and user-owned maker both receive the real context, concrete typed stream/endpoint config and environment; an application-owned closure forwards (context, config, environment) and supplies populated dependencies as the fourth argument to the same maker.",
        "instanceOwnership": "Every node and every endpoint use owns its own maker override and default business instance, even when implementation identity is shared. Reuse implementation code, not cached instances. Initializer groups belong to uses. Share state only through explicit typed Dependencies. Endpoint handlers receive endpoint configuration; operators receive their stream configuration.",
        "construction": "Move existing dependency validation and construction into the function's own maker, not a separate constructor beside an unconditional-error maker stub. Required null/missing dependencies fail initialization with a clear error; a function requiring no extra dependencies accepts null. Preserve user-owned dependency fields and test fakes during regeneration.",
        "naming": "Name callable dependency fields after the corresponding modeled SubStream, not generic graph or recovery. Keep stage-specific typed capabilities rather than service locators or untyped bags.",
        "languages": "Use a typed pointer in Go and C++ (default nil/nullptr), an optional/nullable typed object in Python and TypeScript, and Option of the dependency type in Rust. Keep required dependency validation at maker initialization. Asynchronous makers must retain valid dependency lifetimes; do not capture dangling pointers or borrowed stack temporaries.",
        "goExample": "func MakeAwaitManualAnalysis(ctx context.Context, cfg *config.ProcessStreamConfig, env environment.ServiceEnvironment, deps *AwaitManualAnalysisDependencies) (*AwaitManualAnalysis, error)",
        "goDefaultCall": "MakeAwaitManualAnalysis(ctx, cfg, env, nil)",
        "goLiterals": "Use named fields in non-empty Go struct literals and put each field on its own line with a trailing comma, including Dependencies and application wiring. Do not use positional struct construction or compress capabilities into one line: adding/removing a dependency must be visible as an individual field diff. This concerns struct fields, not slice/array elements or empty Type{} literals.",
    },
    "configurationDrivenBehavior": [
        "Before implementing an external integration, check whether it can be replaced by a local or test implementation without changing business logic. If it cannot, revisit the dependency boundary before implementing the integration; do not make testability depend on rewriting the application process.",
        "When implementing business logic, explicitly analyze its dependencies on external systems and components. If functionality has or needs alternative implementations under a shared contract (including real and test implementations), introduce the interface at that responsibility boundary and supply the selected implementation through Dependency Injection. Pay particular attention to external APIs, cloud services, storage and dependencies that need substitution in tests. Business logic must not depend directly on a concrete provider. Do not introduce an abstraction solely as a formality when there is no real boundary or substitution need.",
        "For a substitutable external system, define a narrow domain-operation interface before coupling business logic to its concrete vendor or environment. Reuse an existing SDK/connector contract when it already provides this boundary. Inject the selected implementation through the normal maker/typed Dependencies; keep vendor SDKs, wire formats, authentication and response translation inside the adapter, not in the orchestration policy. Do not manufacture an interface for every internal helper.",
        "Provide a test adapter behind the same interface where the external boundary is expensive, remote or otherwise unsuitable for routine local verification. Preserve the real service bootstrap, graph, policy, persistence and result/error lifecycle. A resource-creating adapter must create isolated resources, report their actual state and confirm their release; do not fabricate successful work or replace the controller under test. Shared contract scenarios should exercise production and test adapters as applicable, including cancellation, uncertain outcomes and cleanup.",
        "A mocked HTTP transport is useful for the vendor adapter's protocol tests, but it does not by itself establish a provider-independent domain boundary or a connected application test. Run feasible local substitutes before paid or destructive acceptance; they do not prove real vendor behavior or unavailable hardware. Choosing the appropriate boundary and judging test fidelity are review obligations, not a static checker proof based on interface declarations alone.",
        "When configuration changes how an existing stage performs its responsibility while preserving its input/output and process contract, keep the pipeline topology and inject behavior through a narrow interface. Select and construct the appropriate implementation in the registered maker using validated configuration, then pass it through the function's typed Dependencies.",
        "The working function uses the injected interface rather than selecting deployment modes, reading configuration through a service locator, or scattering configuration switches across execution methods. Share a service-owned implementation only where its ownership and lifetime require sharing; keep each stage's interface narrow.",
        "Validate the selected implementation's own mandatory dependencies before activation. Do not infer the configured mode from a missing dependency or use nil/null as the mode selector. Unknown modes and incomplete selected implementations fail startup.",
        "A configured restrictive or observation-only implementation is a real policy with explicit permitted operations and outcomes, not a dummy inserted to suppress initialization errors. It must not fabricate completion, ownership or authority, and must reject operations outside its contract.",
        "Do not create alternate graphs, disable maker callbacks, leave nodes without implementations or extend the generator/SDK merely to select an implementation that already fits the declared stage contract. Change topology only when the actual process-level responsibilities or execution contracts differ. Apply this interface-and-maker pattern idiomatically across supported languages.",
        "Verify configuration selection through normal maker initialization and execution: exercise each supported implementation, fail invalid configuration and missing required capabilities, and verify restricted modes cannot acquire stronger authority.",
    ],
    "configurationAudit": [
        "Inventory dependency declarations structurally before claiming configuration cleanup is complete. Include signed and unsigned numeric types, durations, booleans, enum/string settings, named option/limit records and containers; aliases or embedded fields must not silently disappear. A syntax inventory is evidence of declared shapes, not a semantic ownership review or runtime proof.",
        "Trace each candidate from its actual producer to its consumer. Adjustable node settings belong to that node's supported Properties/configuration, not an extra Dependencies transport. Physical-resource limits, immutable capacity advertisements, identity bindings and security-policy snapshots are different: do not turn them into independent node knobs that can disagree with the resource or authority they describe. Configuration-derived defaults and explicit overrides must remain consistent with the actual resource owner.",
        "Distinguish build-time selectors, resource-construction settings, invocation settings and frozen durable Workflow configuration. Read settings through the selected SDK's actual configuration contract at the right phase; validate both native and serialized representations and preserve documented zero/default/overflow semantics. Do not fabricate placeholder limits merely to make startup pass. Verify supported configured variants through real initialization and execution, not only constructor or source-search checks.",
    ],
    "contractConsistency": [
        "Review the complete contract across model/types/signatures, configuration, dependency injection, initialization, execution/request callbacks and shutdown, not only maker versus Process. Every layer must agree on required and optional capabilities, ownership, failure behavior and supported modes.",
        "Validate required configuration and construction dependencies before activating work. Successful construction must not produce an unusable empty object. An optional capability must genuinely support its absence on the declared paths; do not hide missing requirements with no-op placeholders or remove runtime guards. Validate future request data at the request boundary, not by pretending construction can check it.",
        "Trace actual supported configurations and callers before changing a requirement. Verify startup, working behavior and resource release together; isolated constructor tests do not establish consistency of the installed service.",
    ],
    "makerLifecycle": [
        "Apply lifecycle rules to function, endpoint, stream and infrastructure makers according to each backend's actual contracts. Configuration hooks register callbacks; construct business instances inside the appropriate runtime maker phase after their required infrastructure is ready. Do not eagerly construct instances in configuration and merely return cached objects from registered callbacks, or defer mandatory initialization into execution with sync.Once-like workarounds.",
        "Forward the real context and environment supplied to the maker callback, including in tests and nested maker calls. Nullable Dependencies does not make context or ServiceEnvironment nullable. The root context is already supplied by the runtime; application code inherits it, never creates a replacement root. Derive cancellation/deadlines from the appropriate received context. Do not pass nil/null environments because today's implementation ignores them, capture an obsolete configuration context, or substitute Background/TODO.",
        "Use supported service infrastructure makers for service-owned resources; retain dependencies through asynchronous use, release resources on partial initialization failure and normal shutdown, and inspect actual startup ordering/concurrency rather than assuming one backend's phases apply everywhere.",
        "Select the effective mode and capabilities before application registration. The generated default-to-custom override is supported; repeated application assignments must not silently change authorization, session ownership or other behavior through last-writer order. Prefer one explicit effective registration and test each supported variant through normal startup.",
    ],
    "runtimeEntrypoints": [
        "Keep one normal service bootstrap for supported runtime modes of the same modeled service. Select mode and capabilities through service configuration, existing makers, DI and lifecycle hooks. Do not add another long-running CLI that constructs a second ServiceApp or reconstructs configuration, telemetry, signal handling and shutdown merely to activate an existing graph or attach a supervisor/control channel.",
        "Own required clients, pools and control channels in the service's actual infrastructure and lifecycle phases. Preserve inherited contexts, startup validation, partial-initialization cleanup and joined shutdown. Inspect the selected backend's concrete startup ordering before wiring resources; a service locator, hidden lazy initializer or a wrapper that dispatches to the old bootstrap is not unification.",
        "Trace actual binaries selected by container ENTRYPOINT, Compose, Helm, supervisors and acceptance runners. Migrate these callers with the implementation and remove superseded launchers when compatibility is not required. Verify each supported mode through the normal service entrypoint; compiling its generated main does not prove deployments use it.",
        "One-shot migrations, diagnostics and genuinely independent processes can remain separate commands. Do not apply a blanket ban on commands or mistake a separately owned supervisor for a duplicate service bootstrap. This rule applies across backend languages using their native configuration, maker and lifecycle contracts.",
    ],
    "messagesAndMakers": [
        "Pass each stage only the interfaces or restricted capabilities it needs through its maker. A service can own shared state and initialize it, but do not inject a global service scope or service locator into every function.",
        "Carry actual business input, intermediate plans and results as typed messages. An ID is appropriate for a real domain reference; it must not hide the current payload, a prepared result or executable continuation in a private context/global registry.",
        "Use struct_type for records, including records implemented in another package; custom_type is for interfaces and genuinely opaque shapes. Preserve existing type identity and user-owned fields, and select supported value/reference transfer explicitly.",
        "Propagate received cancellation, deadlines and tracing context; derive child contexts from the appropriate received parent. The runtime has already created the root context: do not create an application-owned replacement with Background/TODO or an equivalent independent root. Do not hide business payload/routing in context.",
        "Use the actual result/error contract. In Go, runtime.Consumer.Consume has no error return; this is not a missing feature. Distinguish it from a callable SubStream's invocation error and from business results emitted by that invocation.",
        "Keep transport failures before message receipt distinct from processing failures. Do not invent optional maker/type-assertion hooks that silently switch delivery or failure policy.",
    ],
    "businessNodeReview": [
        "Framework callback access belongs to the SDK. Supply the actual StreamContext directly to every lifecycle callback, native request builder and result mapper that needs stream/configuration, logger or collectors. Application request state contains business/native-operation state, not manually retained framework context. Do not retain a borrowed StreamContext or collectors beyond their SDK-defined invocation lifetime; asynchronous graph emission does not extend that lifetime. Inspect the selected SDK version before using its exact callback signature; migrate canonical implementations with a coordinated contract change rather than patching each application with saved stream fields.",
        "Review every downstream graph transition as potentially asynchronous, regardless of today's direct-call configuration. A business node must remain correct when an allowed edge uses a pool or parallel execution. Returning from Out/Emit or ordinary Consumer.Consume does not acknowledge completion of downstream work.",
        "At every emission, identify who owns the context, value and resources after the emitting node returns. Do not cancel an emitted context, close files/readers, free buffers or release resources needed by downstream merely because the emitter returned. Do not mutate or reuse transferred mutable values without an explicit ownership/copy contract. A local defer is safe only when that local scope actually owns completed work, not scheduled work.",
        "Keep local awaited IO budgets local and emit with the received invocation context. Whole-invocation cancellation and resource release belong to the actual endpoint/result/error/timeout/shutdown owner. Trace both success and failure routes, zero/multiple emissions, queued start and late results; the first result is not proof that all fan-out branches completed.",
        "Distinguish emission from an existing explicitly awaited invocation contract such as a callable SubStream. Read its implementation and completion rules rather than assuming either that all Consume calls block or that no Consume call blocks. Do not add a dispatcher, hidden completion registry, fake success or sync-only restriction to conceal incorrect lifetime ownership.",
        "Verify lifetime with a controlled queued consumer that starts after the producer returns, not sleeps or faster-machine assumptions. Check that parent cancellation/deadlines still propagate and local-only resources are released. Apply this review to sources, business Process/map functions, helpers, endpoints, makers and tests in every supported backend; generation or compilation alone does not prove execution lifetime.",
    ],
    "completionAndStartup": [
        "Collector Out/Emit and ordinary Consumer.Consume are emission/submission, not downstream completion. Never derive a cancellable/deadline context, pass it downstream and defer its cancellation at the emitting function's return on an assumption that the stream stays synchronous. Pool/parallel edges may return before processing starts. Own cancellation at the actual request/invocation completion, error, timeout or shutdown boundary; inspect the native result/error lifecycle. A deadline must remain effective without cancelling queued work prematurely. A context used only for a local awaited read should be cancelled locally and must not escape downstream: emit with the received operation context instead. Do not repair this with Background/TODO, a lost cancel, hidden cancel registries, fake completion or a blanket ban on asynchronous links. Audit source, Process/helper, endpoint and test wiring across all applicable backends; distinguish ordinary emission from an explicitly awaited SubStream invocation.",
        "When a result might never arrive, inspect the canonical Process Order work/Delay/result-merge pattern and servicegen://patterns/bounded-feedback. Define correlation, timeout, late/duplicate handling and no-work outcomes; Delay is not proof of business success.",
        "Do not add automatic success for an empty callback, collector emission tracking or a parallel Submit/wait protocol to repair an application completion flow already covered by SDK result/error paths.",
        "Identify the real trigger for every pipeline: endpoint, schedule, SubStream or Transaction caller, or startup/CLI invocation. Document external invocation in the model description; do not invent graph edges for calls with no modeled business ancestor.",
        "Before proposing startup phases or StartGraph-like APIs, inspect actual start concurrency and cancellation. Consider a small application-owned readiness/checkpoint capability shared through the relevant makers; check that waiting cannot block the component that must signal it.",
        "Use Cron for ordinary periodic work and Temporal when durable, restartable orchestration is required. Account for Temporal latency/operational cost; it is not a universal replacement for local scheduling or low-latency execution.",
    ],
    "boundariesAndReuse": [
        "pipeline organizes a scenario; component only folds equivalent concrete fragments visually; SubStream provides service-local invocation semantics; service is an independent deployment/network boundary. Do not interchange these concepts.",
        "Keep service-owned API contracts in independent API modules, separate from service implementation and unrelated shared libraries. API modules must not require service implementation modules; make genuine shared protocol dependencies explicit rather than coupling unrelated service APIs.",
        "Implement public modeled types in their declared owning module; consumers import that implementation. Do not use a public alias to a consumer's private/application model to conceal misplaced ownership. Request-local graph types should be private/local rather than placed in an invented external contract module solely for business-code reuse. Audit related types, generated imports/serdes and dependencies when correcting ownership.",
        "Adapters convert partner protocols at declared boundaries while preserving ownership. A local and a remote implementation of the same public role should supply the same complete contract; do not secretly reconstruct one provider's missing response from its private state.",
        "SubStream and Transaction calls on the diagram come only from the model: declare every callable entry in calls of the node or endpoint whose function invokes it. The diagram draws exactly those declarations; it does not read code, so an undeclared call is invisible and a declared one is not proof of an invocation.",
    ],
    "errorCauses": [
        "Preserve original failures across internal classification boundaries so errors.Is/As or the language's cause mechanism can inspect them. Context cancellation is additional evidence, not a substitute for the actual failed operation. Capture errors from Commit/Scan/iterator completion instead of discarding them in a boolean test. Keep public API responses redacted without erasing internal causes.",
    ],
    "sdkChanges": [
        "Shared SDK request helpers running in replayable runtimes must use the native deterministic clock and scheduler, including ambient deadline checks and queued work. Bind these at the SDK runtime boundary; do not make application handlers save framework context or inject clock/wait workarounds. Verify actual sandbox execution and history replay: mocked clocks and bundle compilation alone do not prove determinism. Do not disable sandbox restrictions to make a test pass.",
        "An SDK extension needs a concrete uncovered requirement and an explanation of why existing contracts plus simpler application coordination cannot meet it. Make any extension explicit and reusable, not a product-specific hook or a way to legitimize redundant code.",
        "Internal helpers implementing an existing declared contract (schedule parsing, cancellation, transport startup retry) are not automatically hidden application behavior. Judge their semantics rather than deleting them merely because they are new.",
        "For general API/lifecycle/behavior changes, audit all applicable SDK implementations, generated handlers and language template sets. Keep C++ userver and C++ Coro independent. Report implemented, tested and unsupported cases separately; source edits alone do not prove parity.",
        "Use supported upstream APIs. Do not patch/vendor a framework or silently weaken a guarantee to simulate missing support; declare the implementation limitation and reassess the design. Such a fork requires a separate explicit decision.",
    ],
    "buildAndDeployment": [
        "Build, test, lint, format, generate code and run the project in Docker, through make. Do not install tools or packages on the developer's machine or call language tools there directly. When a target is missing or runs on the host, add a Docker target to the root Makefile; when a tool is missing, add it to the Dockerfile and rebuild the image. servicegen://semantics/project-surface, section containers, holds the steps and an example.",
        "Test Kubernetes as well as Compose: a change of services, configuration, images or environment is finished only after both deployments passed. Add databases, brokers, caches and similar services to Kubernetes through their operators and custom resources, installed from a root Makefile target that kubernetes-up depends on. servicegen://semantics/project-surface, section kubernetesEnvironment, holds the steps and an example.",
        "Use the generator-provided project entrypoints for builds, container/image preparation, Docker Compose and Kubernetes cluster/environment setup, deployment and teardown. Run the generated help target and inspect the supported configuration before introducing a helper: the common command set is uniform across the language packs, while per-service and per-module targets follow the project's own content. servicegen://semantics/project-surface holds the ownership boundary and the extension points.",
        "Extend those same mechanisms for missing environment dependencies, local runs and tests using supported hooks, configuration, Compose overrides/profiles, Helm values or equivalent backend extension points. Scenario helpers may prepare isolated data and perform actions/assertions, but must delegate shared build/deployment/lifecycle work to the standard project path, not maintain a parallel stack of scripts, Dockerfiles or charts.",
        "Keep ordinary commands, local launches and acceptance wired to the same build/deployment implementation and artifact contract; vary environment and test configuration rather than rebuilding substitute service binaries or duplicating setup. Preserve generated ownership and regeneration through supported project extensions, not edits that disappear on regeneration.",
        "If the generated path lacks a necessary capability, extend it explicitly and verify the standard commands still work. Add reusable configurable behavior to the generator only when it benefits projects generally; keep project-specific services and policies in project extensions. Do not silently bypass a broken standard entrypoint and present an alternate deployment as its acceptance.",
    ],
    "generationAndVerification": [
        "Preserve template path/name headers and existing generation/ownership contracts. Put project-specific merge behavior in the destination project's supported merge hooks, not new writePolicy values or SDK behavior.",
        "Use the installed destination project's merge entrypoint/hooks. A freshly generated archive's empty/default hooks are not the project's policy. Inspect stale-file removal before applying it; preserve user-owned code and data.",
        "Check the selected merge tool's concrete ownership markers before naming authored files. Do not accidentally give handwritten code or tests a reserved generated filename marker: stale cleanup may legitimately treat that name as managed output. Prefer an unambiguous authored filename or the tool's supported explicit ownership policy. Review every proposed deletion; never discard an active authored check just because a preview classifies it as stale.",
        "After implementation changes, verify model/export where affected, generated code compilation and the actual generated invocation path through makers/endpoints. Tests calling only a business function cannot prove graph wiring, reply/error routing or lifecycle behavior.",
        "For declared SubStream and Transaction calls, verify the dependency, its maker and the call in the function; distinguish resolution from invocation and invocation from end-to-end business success.",
        "When retiring an authorized obsolete feature, trace callers first and remove it from model, code, registration, configuration and relevant deployment/docs/tests. Do not leave old/ copies or compatibility aliases without a requirement. Remove only resulting source directories, never user data or runtime volumes.",
    ],
    "examples": [
        {"situation": "Distinct modeled business functions share an algorithm", "decision": "Keep each concrete generated function, execution method and maker. Delegate explicitly to a separate non-generated package/module; do not alias one business-function type to another or inherit its execution method."},
        {"situation": "Two independent HTTP handlers reuse pricing logic", "decision": "Two named pipelines with distinct pricing nodes referencing the same function; each has its own reply/error path."},
        {"situation": "A background refresh consumes Kafka and updates an in-memory index", "decision": "Native Kafka endpoint/Input, meaningful apply-state stage, typed results and error path; index internals stay in code and a narrow maker capability exposes state access."},
        {"situation": "A stage builds a file with many conversions and SQL statements", "decision": "Keep cohesive encoding/query algorithms in the stage; expose separately meaningful ingestion, publication or completion boundaries, not every statement."},
        {"situation": "A source needs a snapshot before consuming events", "decision": "Inspect startup scheduling and existing endpoint checkpoint contracts, then use cancellable narrow state coordination if supported; do not assume a new SDK lifecycle API is necessary."},
    ],
}
