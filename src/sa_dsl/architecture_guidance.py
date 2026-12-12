"""Project-independent guidance for agents implementing Service Architect models.

Documentation only: these rules neither change SDK contracts nor add validation.
"""

GUIDANCE_RESOURCES = {
    "modeling": "servicegen://authoring/business-modeling",
    "implementation": "servicegen://authoring/implementation-guidelines",
    "review": "servicegen://authoring/review-checklist",
}

SERVER_INSTRUCTIONS = """Service Architect uses typed Python as the editable architecture source;
canonical YAML is generated interchange. Before model or implementation changes,
read servicegen://authoring/business-modeling and
servicegen://authoring/implementation-guidelines; use
servicegen://authoring/review-checklist before completion. Keep meaningful business
stages visible without expanding source-code AST. Each independent handler owns
its pipeline and stream instances; reuse function implementations, not handler
nodes. Inspect existing SDK contracts and canonical examples before adding custom
orchestration or proposing SDK changes. Inject narrow capabilities through makers
and carry business data in typed messages. For process changes, edit the model,
validate/export, generate/merge, implement and verify the generated path within the
user's authorized scope. These resources are guidance, not extra DSL fields or
proof that a backend supports an operation."""

IMPLEMENTATION_GUIDE = {
    "purpose": "Implement the modeled process using existing SDK execution contracts, with cohesive business code and independently editable handler flows.",
    "scope": "Project-independent engineering guidance. Project requirements, authorization and backend capabilities still determine the actual design. This resource does not enforce model validation.",
    "modelingResource": GUIDANCE_RESOURCES["modeling"],
    "reviewResource": GUIDANCE_RESOURCES["review"],
    "workflow": [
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
        "configUpdates": "A maker may register a service-lifetime config listener on its environment. Registration has no initial replay: use the concrete maker config initially. Listeners run synchronously after an accepted snapshot is installed; rejected candidates do not notify. Update handler-owned settings safely for concurrent readers; do not reconstruct makers, mutate the original config argument, recursively publish, or wait for shutdown inside a callback. No manual unsubscribe is required; notifications stop before business-handler destruction. A Temporal Workflow keeps the configuration recorded in its history and must not consume service hot reload as an external nondeterministic input.",
        "configuration": "Dependencies inject external capabilities, not a second transport for a node's adjustable scalar configuration. Read such settings from the owning stream/endpoint configuration and its supported Properties; validate them at the appropriate initialization boundary. At maker initialization use the directly supplied typed config. Generated wiring must select a concrete named config field statically; do not resolve maker configuration by ID or name at runtime. Keep stream properties distinct from endpoint properties; during execution use the actual StreamContext/runtime.Stream contract. Private implementation constructors may receive already validated typed options; do not duplicate user configuration in a generated Dependencies bag merely for convenience. If a native endpoint lacks the necessary configuration/lifecycle context, identify the SDK contract gap instead of hiding it behind an application service locator or an otherwise unnecessary callable wrapper.",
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
        "When configuration changes how an existing stage performs its responsibility while preserving its input/output and process contract, keep the pipeline topology and inject behavior through a narrow interface. Select and construct the appropriate implementation in the registered maker using validated configuration, then pass it through the function's typed Dependencies.",
        "The working function uses the injected interface rather than selecting deployment modes, reading configuration through a service locator, or scattering configuration switches across execution methods. Share a service-owned implementation only where its ownership and lifetime require sharing; keep each stage's interface narrow.",
        "Validate the selected implementation's own mandatory dependencies before activation. Do not infer the configured mode from a missing dependency or use nil/null as the mode selector. Unknown modes and incomplete selected implementations fail startup.",
        "A configured restrictive or observation-only implementation is a real policy with explicit permitted operations and outcomes, not a dummy inserted to suppress initialization errors. It must not fabricate completion, ownership or authority, and must reject operations outside its contract.",
        "Do not create alternate graphs, disable maker callbacks, leave nodes without implementations or extend the generator/SDK merely to select an implementation that already fits the declared stage contract. Change topology only when the actual process-level responsibilities or execution contracts differ. Apply this interface-and-maker pattern idiomatically across supported languages.",
        "Verify configuration selection through normal maker initialization and execution: exercise each supported implementation, fail invalid configuration and missing required capabilities, and verify restricted modes cannot acquire stronger authority.",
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
        "Identify the real trigger for every pipeline: endpoint, schedule, SubStream caller or startup/CLI invocation. Document external invocation in the model description; do not invent graph edges for calls with no modeled business ancestor.",
        "Before proposing startup phases or StartGraph-like APIs, inspect actual start concurrency and cancellation. Consider a small application-owned readiness/checkpoint capability shared through the relevant makers; check that waiting cannot block the component that must signal it.",
        "Use Cron for ordinary periodic work and Temporal when durable, restartable orchestration is required. Account for Temporal latency/operational cost; it is not a universal replacement for local scheduling or low-latency execution.",
    ],
    "boundariesAndReuse": [
        "pipeline organizes a scenario; component only folds equivalent concrete fragments visually; SubStream provides service-local invocation semantics; service is an independent deployment/network boundary. Do not interchange these concepts.",
        "Keep service-owned API contracts in independent API modules, separate from service implementation and unrelated shared libraries. API modules must not require service implementation modules; make genuine shared protocol dependencies explicit rather than coupling unrelated service APIs.",
        "Implement public modeled types in their declared owning module; consumers import that implementation. Do not use a public alias to a consumer's private/application model to conceal misplaced ownership. Request-local graph types should be private/local rather than placed in an invented external contract module solely for business-code reuse. Audit related types, generated imports/serdes and dependencies when correcting ownership.",
        "Adapters convert partner protocols at declared boundaries while preserving ownership. A local and a remote implementation of the same public role should supply the same complete contract; do not secretly reconstruct one provider's missing response from its private state.",
        "IDE-discovered SubStream calls are a read-only possible-call overlay, not persisted graph links or runtime proof. For current Go analysis, Refresh uses saved code, follows helpers/interfaces including local modules, and creates one link per modeled business ancestor. No ancestor means no business link. Do not add watchers or claim equivalent analysis for other languages without implementation.",
        "If call analysis fails, check the generated workspace, saved sources, resolved SDK/module versions and visible diagnostics before changing topology. A valid Python model alone does not prove Go code can be analyzed or compiled.",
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
    "generationAndVerification": [
        "Preserve template path/name headers and existing generation/ownership contracts. Put project-specific merge behavior in the destination project's supported merge hooks, not new writePolicy values or SDK behavior.",
        "Use the installed destination project's merge entrypoint/hooks. A freshly generated archive's empty/default hooks are not the project's policy. Inspect stale-file removal before applying it; preserve user-owned code and data.",
        "After implementation changes, verify model/export where affected, generated code compilation and the actual generated invocation path through makers/endpoints. Tests calling only a business function cannot prove graph wiring, reply/error routing or lifecycle behavior.",
        "For call overlays, verify both discovered identities and displayed links; distinguish resolution from invocation and invocation from end-to-end business success.",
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
