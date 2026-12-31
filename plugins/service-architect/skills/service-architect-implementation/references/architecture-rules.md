# Service Architect architecture rules

Catalog version `1.8.0`.

Generated from the shared servicegen rule catalog. Rule status comes from the generated architecture checker.
A passing static check establishes only the checked condition. `review_required` and `unverified` require further review or runtime evidence.

## SA-GENERATED-001 – Preserve generated artifacts

Check: `generated-integrity`. Severity: `error`.

Change the model or source contract and regenerate managed files. Keep business implementations in user-owned extension points.

Verification: `enforced`. Exact bytes of generator-owned graph, metadata, scripts and other protected outputs. Language source files that can be reformatted by standard project tooling are checked separately by SA-GENERATED-002.

Regenerate through the project merge entrypoint. Review intentional ownership overrides.

## SA-GENERATED-002 – Review changes to generated language source

Check: `generated-source-integrity`. Severity: `warning`.

Generator-owned language code must be regenerated from its declared model and contracts. Generated Go source is formatted before recording its integrity fingerprint. A remaining fingerprint difference requires review.

Verification: `enforced`. Exact source fingerprint detects changes to generator-owned source. The merge formats generator-owned source with the pinned formatters and records the digests of the formatted files. The checker does not infer semantic equivalence for arbitrary source changes.

Compare the changed source with fresh generator output and regenerate changes to the runtime wiring or contracts.

## SA-TASK-001 – Keep generated tasks aligned with the model

Check: `task-contract`. Severity: `error`.

Each generated task must describe its current business function, implementation and test paths. Preserve the user checklist and progress across regeneration.

Verification: `enforced`. Generated task identity, artifact paths, behaviour and required verification commands.

Reconcile the task with its generated function identity and current model.

## SA-TASK-002 – Complete the task of every written function

Check: `task-progress`. Severity: `error`.

For an implementation change, identify and complete the affected tasks in spec. Record completion only when their checklist is satisfied and required verification has succeeded. The task of an HTTP or gRPC Input also needs a completed call example: a command that calls this endpoint and the response it returned.

Verification: `enforced`. Every function whose code differs from the generated stub, committed or not. Functions written before the project tracked completion are listed in spec/task-baseline.json and are checked once they change; indirect/shared changes are reported separately.

Review the affected task checklist and use the generated task verification command; record blocked tasks explicitly.

## SA-TASK-003 – Verify task completion against current code

Check: `task-evidence`. Severity: `error`.

Completion must have successful verification evidence matching the task and code snapshot. A checked box alone is insufficient.

Verification: `enforced`. Recorded successful generated Make commands and input fingerprints for affected tasks. For HTTP and gRPC Inputs also the presence of a completed call example for this endpoint with a recorded response; the checker does not run it. Functional acceptance still depends on test quality and review.

Run the generated task verification command for the affected tasks after finishing the connected change.

## SA-TASK-004 – Review shared-code impact

Check: `shared-impact`. Severity: `warning`.

Trace changes to shared implementation and tests to affected business functions and pipelines. Review indirect effects before claiming acceptance.

Verification: `partial`. Changed code outside a known implementation or test path is conservatively associated with all tasks using the owning service, or all project tasks when ownership cannot be resolved. Reports one warning per unresolved verification scope with changed files and pending tasks. Current successful task receipts clear the warning. Indirect semantic effects still require review; the checker does not resolve the complete call graph.

Review the listed shared files and pending task paths. Complete their checklists and run their generated verification commands for the current snapshot.

## SA-MAKER-001 – Preserve concrete business-function boundaries

Check: `business-alias`. Severity: `error`.

Keep each modeled business-function type, its own execution method and maker. Reuse implementations through explicit delegation; a distinct modeled function must not be a type alias.

Verification: `partial`. Exact modeled aliases and concrete declarations in known primary implementation files. Requires review of delegated/inherited execution methods and shared helpers.

Restore the concrete function and its explicit maker; delegate shared logic to a helper.

## SA-MAKER-002 – Preserve implementation and maker contracts

Check: `implementation-presence`. Severity: `error`.

The function and its maker must exist in the generated user-owned implementation location and preserve the generated contract.

Verification: `partial`. Presence of expected concrete implementation and maker. Full type/signature compatibility requires backend compilation and type checking.

Implement the generated function and maker. Use the backend compiler/type checker for full signature compatibility.

## SA-MAKER-003 – Construct capabilities in makers

Check: `maker-boundary`. Severity: `review`.

Use the node-specific maker with the received context, concrete config, environment and typed Dependencies. Construct required capabilities during initialization; only share state through explicit dependencies. Missing required dependencies fail initialization.

Verification: `review`. Requires explicit design review and/or runtime evidence; the architecture checker does not decide compliance.

Review construction, dependency validation, lifetime and capability selection through the actual maker.

## SA-CONTEXT-001 – Preserve the framework operation context

Check: `replacement-context`. Severity: `error`.

Business functions and endpoint handlers inherit the framework context and may derive child deadlines. Do not construct replacement root contexts in the business path.

Verification: `partial`. Known root-context construction in the modeled implementation. Does not prove propagation through all helper functions or dynamic dispatch.

Forward the supplied operation context or a locally derived child.

## SA-TRANSPORT-001 – Keep supported broker processing in native endpoints

Check: `native-broker-use`. Severity: `warning`.

Use native connectors and endpoints for supported messaging operations. Do not hide supported broker consumers, producers or schedulers in Process or Custom Sink. Native client use within a declared endpoint or infrastructure maker may be appropriate.

Verification: `partial`. Recognized native broker API references in modeled business implementation. Legitimate infrastructure use and unresolved indirect calls require review.

Review whether a modeled native endpoint and its SDK lifecycle can implement the operation.

## SA-LIFECYCLE-001 – Keep one normal service bootstrap

Check: `bootstrap`. Severity: `review`.

Use a single generated service bootstrap for supported service modes. Attach resources through the existing lifecycle and makers; verify actual deployment entrypoints.

Verification: `review`. Requires explicit design review and/or runtime evidence; the architecture checker does not decide compliance.

Trace binaries and configuration through ENTRYPOINT, Compose, Helm, and normal service startup.

## SA-LIFECYCLE-002 – Preserve asynchronous ownership

Check: `async-ownership`. Severity: `review`.

Emitting work does not mean downstream execution has completed. Preserve cancellation, ownership and result/error semantics across asynchronous edges, including zero-work and timeout paths.

Verification: `review`. Requires explicit design review and/or runtime evidence; the architecture checker does not decide compliance.

Test delayed downstream consumption and explicit resource ownership through the generated path.

## SA-CONFIG-001 – Use typed node configuration and properties

Check: `config-access`. Severity: `warning`.

Read adjustable node configuration from the concrete maker configuration and typed Properties accessors. Do not recover raw properties or obsolete environment/stream configuration getters.

Verification: `partial`. Recognized obsolete/raw configuration accessor calls. Complete configuration validation and ownership need review.

Use the maker configuration, typed Properties, and config listeners where hot reload is needed.

## SA-CONFIG-002 – Verify before applying configuration

Check: `config-listener`. Severity: `review`.

VerifyConfig is pure and can reject a candidate. ApplyConfig repeats deterministic parsing and publishes state without an error return; unexpected failure is a programming violation.

Verification: `review`. Requires explicit design review and/or runtime evidence; the architecture checker does not decide compliance.

Review both phases, verify rejection preserves the previous generation, and test the publication semantics.

## SA-GRAPH-001 – Keep independent handlers in their own pipelines

Check: `handler-ownership`. Severity: `error`.

Every independently callable transport, schedule, SubStream or Transaction handler owns a named pipeline and its distinct entry and processing nodes. Explicit business joins and callable SubStreams remain valid.

Verification: `partial`. Named input/SubStream/Transaction pipelines and explicit graph joins. Business independence and hidden call paths need review.

Give independent handlers separate pipeline topology while reusing function implementations.

## SA-GRAPH-002 – Expose meaningful business stages

Check: `stage-boundaries`. Severity: `review`.

Model meaningful stages and supported execution contracts. Keep cohesive algorithms in business code and carry typed business data through the graph instead of hidden ID registries.

Verification: `review`. Requires explicit design review and/or runtime evidence; the architecture checker does not decide compliance.

Review the model and code together for hidden orchestration, typed data, errors and completion.

## SA-QUERY-001 – Respect Query lifecycle and ownership

Check: `query-lifecycle`. Severity: `review`.

Use the native Query endpoint and infrastructure-owned client. Preserve supplied request context, emit zero or more results, release operation resources and represent completion explicitly where required.

Verification: `review`. Requires explicit design review and/or runtime evidence; the architecture checker does not decide compliance.

Use generated Query contracts and test empty success, partial failure and cancellation.

## SA-TEMPORAL-001 – Keep Workflow deterministic

Check: `temporal-determinism`. Severity: `warning`.

Workflow business code must be deterministic and replay-safe. Use the official backend restrictions and generated graph APIs; use Activities for process-side effects.

Verification: `partial`. Recognized process-side operations in statically reachable Workflow stages. The official backend Workflow checks and replay tests are additional evidence.

Run the backend Workflow checker/sandbox and remove process-side operations from the Workflow path.

## SA-DELIVERY-001 – Use generated project build and delivery paths

Check: `delivery`. Severity: `review`.

Extend generated build, test, Compose and Kubernetes paths through their supported hooks and configuration. Verify the same service implementation through the normal entrypoint.

Verification: `review`. Requires explicit design review and/or runtime evidence; the architecture checker does not decide compliance.

Use the generated targets and supported overrides; verify startup and teardown.

## SA-VERIFY-001 – Exercise the connected generated path

Check: `runtime-verification`. Severity: `review`.

Compilation or direct function tests alone do not prove generated endpoint, maker, graph and lifecycle behavior. Verify connected capability on a controlled bench before wiring it into a deployment, and report unverified paths.

Verification: `review`. Requires explicit design review and/or runtime evidence; the architecture checker does not decide compliance.

Run the relevant normal build, test and integration targets and record actual results.

## SA-ANALYSIS-001 – Report analysis coverage and failure

Check: `analysis-coverage`. Severity: `error`.

A missing parser, malformed source, unavailable manifest or invalid verification command must be reported. Static analysis does not prove complete business behavior.

Verification: `enforced`. Manifest availability, parser availability and syntax coverage for the analyzed scope.

Repair the required files or analysis dependencies, or record the unavailable verification explicitly.

## SA-TASK-005 – Replace generated implementation placeholders

Check: `implementation-placeholder`. Severity: `warning`.

A task reported complete must not retain generated unimplemented bodies or empty scaffold tests. Real unsupported operations require explicit policy and evidence.

Verification: `partial`. Recognizes explicit SDK scaffold markers, language-level unimplemented operations, and missing inline Rust tests when the task requires them. Cannot determine algorithmic completeness.

Implement the function and meaningful tests; inspect any deliberate unsupported path.

## SA-TASK-006 – Implement what the task describes

Check: `described-behaviour`. Severity: `review`.

The implementation does everything its task describes, and nothing visible to its callers that the task leaves out: results, statuses, values, limits, order and failures. When the two differ, find out which one is wrong. Correct the description in the model, not in the generated task.

Verification: `review`. Asked only for functions whose code or task changed against the selected Git baseline and whose task has a description. It does not run the function.

Implement the missing behaviour and cover it with a test, or correct the description in the model and generate again.

## SA-MAKER-004 – Validate required dependencies at construction

Check: `dependency-validation`. Severity: `warning`.

If a business capability is required, missing or null Dependencies and missing required fields fail the maker; do not construct an unusable object just because the default wrapper passes null.

Verification: `partial`. Recognizes common generated placeholder/default construction patterns; capability necessity is a design obligation.

Review the effective maker, including its default and populated dependency paths.

## SA-MAKER-005 – Keep maker registrations and configuration explicit

Check: `maker-registration`. Severity: `review`.

Register one effective node-specific maker per supported mode, forward its actual context/config/environment, and use explicit typed dependencies. Do not select deployment modes with nil or a service locator.

Verification: `review`. Requires registration and dependency flow review.

Review effective registrations, initialization and all selected modes.

## SA-CONTEXT-002 – Do not end an asynchronous child on producer return

Check: `async-cancellation`. Severity: `review`.

A child context carried into asynchronous downstream work must remain active until the actual owner completes, fails, times out or shuts down. Do not cancel it merely because Out returns.

Verification: `review`. Requires ownership/dataflow analysis and runtime evidence; simple local AST checks cannot prove this. A directly returned userver task transfers ownership to its caller and does not by itself create a review candidate.

Use the SDK completion/timeout paths and test delayed downstream consumption.

## SA-CONFIG-003 – Do not use Dependencies as a configuration channel

Check: `configuration-ownership`. Severity: `review`.

Adjustable scalar settings come from the concrete maker configuration and typed Properties. Defaults apply only to absent values; malformed or null properties fail validation.

Verification: `review`. Requires tracing settings and application policy.

Review config parsing, default semantics and listener behavior.

## SA-DATA-001 – Keep business records typed

Check: `typed-data`. Severity: `review`.

Use struct_type for business records and custom_type for interfaces and genuinely opaque types. Carry actual typed data rather than private registries indexed by IDs.

Verification: `review`. Requires semantic model and implementation review.

Review message contracts and data ownership.

## SA-API-001 – Preserve contract module ownership

Check: `api-ownership`. Severity: `review`.

Keep API contracts in their declared independent owning modules; service implementations import those modules. Do not substitute aliases to consumer-private types.

Verification: `review`. Requires module/type ownership and transport contract review.

Inspect contract sources, imports, generated bindings and module dependencies.

## SA-SDK-001 – Keep application policy in application code

Check: `sdk-boundary`. Severity: `review`.

Extend the SDK or DSL only for demonstrated reusable gaps. Use standard SDK mechanisms and explicit application capabilities before proposing new framework behavior.

Verification: `review`. Requires design review across affected SDKs.

Inspect existing SDK contracts and canonical examples; document reusable gaps.

## SA-ERROR-001 – Preserve original internal errors

Check: `error-cause`. Severity: `review`.

Preserve the original internal error cause. Context cancellation adds evidence; public API redaction must occur at the boundary. Visible state must not report success for an unsuccessful outcome.

Verification: `review`. Requires inspecting failure semantics and error-path tests.

Verify nested error classification, internal causes and public responses. Wrapping itself is SA-ERROR-002.

## SA-ERROR-002 – Wrap the original error at every level

Check: `error-wrapping`. Severity: `review`.

An error returned or raised because of another error must wrap the original one and say what was being done. Do not replace it with a general message, keep only its text, or ignore it. Hide details only in the public response, and log the complete error before that.

Verification: `review`. A file that handles an error becomes a review item. The checker does not decide whether each error keeps its cause.

Wrap with the language mechanism: fmt.Errorf with %w in Go, raise ... from in Python, cause in TypeScript, source() in Rust, std::throw_with_nested in C++. Test that the top level still finds the original error.

## SA-QUERY-002 – Keep native operation state local

Check: `query-state`. Severity: `review`.

Query handlers receive the supplied StreamContext in callbacks and native request builders. Do not retain borrowed collectors or framework context in native request state.

Verification: `review`. Requires request lifetime and runtime contract review.

Inspect request state, resource cleanup and asynchronous completion.

## SA-GRAPH-003 – Identify the source of each pipeline

Check: `pipeline-trigger`. Severity: `review`.

A meaningful pipeline must have an identifiable endpoint, schedule, callable SubStream or Transaction, or startup/CLI trigger. Use modeled results, errors and supported execution operators.

Verification: `review`. Requires model and call-site review, including dynamic or startup invocations. An unreachable model object is a defect, not a reserve.

Trace actual triggers and review the declared SubStream and Transaction calls.

## SA-GO-STYLE-001 – Use named multiline Go struct literals

Check: `go-struct-literal`. Severity: `warning`.

Use named fields, one field per line and trailing commas in non-empty Go struct literals. This keeps changes to dependencies and data structures reviewable.

Verification: `partial`. Checks statically recognizable Go struct literals; ambiguous external/composite types may need review.

Use named fields and format each field on its own line.

## SA-MODEL-001 – Validate model identity and types

Check: `model-validation`. Severity: `review`.

Model keys are unique and references project-owned objects. Value/key types, endpoint direction and joins obey the model validation contract. Validate the typed Python source and inspect diagnostics before generation.

Verification: `review`. Validation is authoritative in the existing model/generator validator; this project analyzer checks integrity of the generated graph.

Run validate_project and the semantic model diff.

## SA-MODEL-002 – Model cardinality and error flow accurately

Check: `operator-cardinality`. Severity: `review`.

Use operators according to their defined contracts: FlatMap changes cardinality, Split broadcasts and Case selects one ordered When. An error owner has at most one Error stream. Domain failure, retry and compensation remain explicit.

Verification: `review`. Requires model validation and business/runtime checks.

Validate the model and review actual emitted values and errors.

## SA-MODEL-003 – Make execution choices explicit

Check: `execution-contract`. Severity: `review`.

Call semantics belong to actual graph edges. Pool concurrency and capacities, priority direction, and result/error completion are intentional.

Verification: `review`. Requires model and runtime review.

Review the execution and delivery contracts through generated runtime bindings.

## SA-MODEL-004 – Make state and correlation explicit

Check: `state-retention`. Severity: `review`.

Use supported Join storage, comparable keys, explicit correlation, TTL and renewal policies appropriate to the business retention requirements.

Verification: `review`. Requires model and runtime evidence.

Review state lifecycle, limits, retries and late results.

## SA-MODEL-005 – Use durable orchestration appropriately

Check: `durability`. Severity: `review`.

Use Temporal for durable orchestration, preserve deterministic Workflow semantics and explicit retry, timeout and ownership policies.

Verification: `review`. Requires design and runtime review.

Review the Workflow/Activity graph and verify official replay and runtime behavior.

## SA-MODEL-006 – Use supported scheduling semantics

Check: `scheduling`. Severity: `review`.

Use supported Cron or bounded intervals for local schedules, stable Temporal schedule IDs and supported timezone, overlap and missed-run policies. Replica ownership and completion are explicit.

Verification: `review`. Requires model validation and runtime evidence.

Validate schedule configuration and exercise start, cancellation and repeated executions.

## SA-MODEL-007 – Make cycle progress explicit

Check: `cycles`. Severity: `review`.

Only a modeled CycleLink closes a feedback path; termination or bounded progress must be defined.

Verification: `review`. Requires model and runtime review.

Validate cycle structure and test its progress/termination conditions.

## SA-MODEL-008 – Protect runtime secrets and external boundaries

Check: `transport-boundary`. Severity: `review`.

Use the intended Input/Sink/Query direction and native contract; preserve explicit enablement and credential configuration. Keep secrets in runtime environment configuration.

Verification: `review`. Requires model and deployment review.

Review endpoint, transport and deployment configuration.

## SA-VERIFY-002 – Wire and verify declared SubStream and Transaction calls

Check: `declared-calls`. Severity: `review`.

A node or endpoint that declares calls, except a CallGroup, which makes them itself, carries one Dependencies field per entry, named after it, its maker fills the field from the typed service accessor and registers the call on the environment it received, and the function uses it. A declared or statically resolved call is not proof of an actual invocation or of business success.

Verification: `review`. Requires code and runtime review.

Add the missing field, fill it and register the call in the maker, or remove the declaration. Test the calling function with the real entry.

## SA-TEST-001 – Keep related tests current

Check: `related-tests`. Severity: `review`.

When a function changes, review its existing tests together with it. Update tests whose expected behaviour changed, delete tests of removed behaviour, and add cases to an existing test file when one fits. Do not adjust a test to the code unless the requirement changed.

Verification: `review`. Asked only for functions changed against the selected Git baseline. Related tests are found by the names they use; tests that reach the function indirectly are not listed.

Compare every listed test file with the current requirement. Correct, merge or delete outdated tests and run them.

## SA-TEST-002 – Every test is run by a command

Check: `unrun-tests`. Severity: `warning`.

Every test file and every check script is run by `make test`, by `make integration-test`, by CI, or is listed in `spec/manual-tests.md` with a reason and its make command.

Verification: `partial`. Follows calls from make files, CI, images and Compose files through scripts, without running anything. Check scripts are those named check-, test- or verify-. New and changed files are errors; existing ones are one warning. A mentioned test can still be excluded by the options of its command; a name built at run time is not recognized.

Add the test to a standard command, or delete it if its behaviour is gone. List a test that needs special hardware or a paid service in spec/manual-tests.md: - `path` — reason — `make command`.

## SA-TEST-003 – A missing dependency fails the test

Check: `conditional-skips`. Severity: `warning`.

A test that needs a database, broker or another service is an integration test and fails when the service is absent. It must not skip itself, because the run would still succeed.

Verification: `partial`. Recognizes a skip next to a read of an environment variable in Go, Python, TypeScript, JavaScript and C++. A helper that its own file starts as a child process with that variable is allowed. New and changed files are errors; existing ones are one warning.

Mark the test as an integration test and run it from `make integration-test`, which starts what it needs, through `scripts/no-skipped-tests.generated.sh`. Replace the skip with a failure.

## SA-AUTHORITY-001 – Declare the service capability scope

Check: `service-authority`. Severity: `review`.

A service holds only the classes of external capability its responsibility requires. A maker that injects a capability outside that set widens the service's authority silently; state the intended scope so review can see the difference.

Verification: `review`. Requires reviewing generated maker dependencies against the intended scope: sql, objectStorage, outboundHttp, broker, workflow, filesystem, device, secrets, nativeLibrary. Automatic enforcement would require a declared capability scope on the service, which the model does not carry today.

State the class on the service, or move the capability to the service that owns it.

## SA-MAKER-006 – No unwired constructors

Check: `maker-registration-reachability`. Severity: `review`.

Every exported constructor in a user-owned implementation package is reachable from a registered maker, a generated entrypoint or a test. An unreferenced constructor is dead model intent, not a reserve.

Verification: `review`. Requires a call-graph review of generated registrations; the architecture checker performs no reachability pass today, and reflection would remain unresolved rather than assumed reachable.

Register it where it belongs or delete it.

## SA-MAKER-007 – Attach maker documentation to the maker

Check: `maker-documentation`. Severity: `error`.

In Go, attach a maker documentation comment beginning with its Make name to the function declaration, not to a type or Dependencies declaration. Document dependency types separately.

Verification: `enforced`. Tree-sitter Go syntax detects maker documentation attached to type declarations in modeled implementation files.

Move the maker documentation immediately above the corresponding maker function.

## SA-DATA-002 – Carry execution inputs with the message

Check: `task-contained-inputs`. Severity: `review`.

If data needed to execute a node is known at the emitting boundary, carry it in the typed message. Do not pass an identity and reconstruct known inputs from a receiver-side registry, global map, mirrored configuration or a separate synchronization channel.

Verification: `review`. Authored contracts only. Runtime reconstruction inside a function body is not detected.

Resolve the choice at its authoritative boundary and deliver the snapshot with the message.

## SA-EFFECT-001 – Declare the deduplication basis of a committing node

Check: `effect-idempotency`. Severity: `review`.

A node that commits an external effect on an at-least-once edge (retry policy, broker delivery, Temporal Activity, recovered schedule) must have an explicit deduplication basis. Absence of a stated basis is an unresolved duplicate effect, not a tolerated one.

Verification: `review`. Edges with retry or durability semantics in the model. The actual implementation is not verified.

State the stable key or receipt the effect deduplicates on, or move the effect behind a node that has one.

## SA-LIFECYCLE-003 – Confirm release of owned resources

Check: `release-confirmation`. Severity: `review`.

An exit path confirms the release of the external resources its node owns. A requested delete, a sent cancellation or elapsed time is not proof of release. An unreachable owner is not proof that its work stopped.

Verification: `review`. Modeled shutdown, error and cancellation paths.

Observe the resulting state, or record the release as unresolved.

## SA-RETENTION-001 – Declare the lifecycle owner of persisted data

Check: `persistence-retention`. Severity: `review`.

Every persisted category has a declared lifecycle: a retention policy and the node that enforces it, or an explicit statement that it is authoritative live state. Unbounded growth by default is a defect, not a deferred decision.

Verification: `review`. Declared persistent stores and Join storage. Physical growth is not measured.

Name the retiring node or declare the category permanent.

## SA-OWNERSHIP-001 – Fence transfer of an exclusively owned resource

Check: `exclusive-ownership`. Severity: `review`.

When a node holds an external resource exclusively and its service runs in more than one instance, the model states how ownership is assigned and how a previous owner is fenced. Loss of contact with the previous owner is not a transfer condition.

Verification: `review`. Services with more than one declared instance.

Model the assignment and fencing path, or declare the resource shared.

## SA-CONFIG-004 – Change an operational value in the override layer

Check: `configuration-layer`. Severity: `review`.

The effective configuration is layered: generated defaults, the generated shape, the environment values file, then the environment layer, deep-merged so any leaf of a lower layer is overridden above it, and re-decoded on reload. An operational value — a limit, timeout, retry count, capacity or interval — is changed in the override layer. Regeneration is for a shape that does not exist yet, or for a default that is a defect in every environment.

Verification: `review`. Requires reviewing why a generated default changed. The checker cannot distinguish an operational value from a corrected default, and a test asserting on the generated config maker alone asserts the bottom layer rather than the effective configuration.

Move the value to the override layer and revert the model and generated defaults, or state why the shipped default is wrong for every environment.

## Guidance section rule IDs

### implementation

- `workflow` — SA-TASK-001, SA-TASK-002, SA-TASK-003, SA-TASK-004, SA-TASK-005, SA-TASK-006, SA-GENERATED-001, SA-MODEL-001, SA-VERIFY-001, SA-TEST-001, SA-TEST-002, SA-TEST-003
- `frameworkFirst` — SA-TRANSPORT-001, SA-GRAPH-002, SA-SDK-001, SA-AUTHORITY-001
- `handlerOwnership` — SA-GRAPH-001, SA-GRAPH-003, SA-MODEL-002
- `functionImplementations` — SA-MAKER-001, SA-MAKER-002, SA-MAKER-003, SA-GO-STYLE-001, SA-MAKER-007
- `makerDependencies` — SA-MAKER-003, SA-MAKER-004, SA-MAKER-005, SA-GO-STYLE-001, SA-MAKER-006, SA-MAKER-007
- `configurationDrivenBehavior` — SA-MAKER-004, SA-MAKER-005, SA-CONFIG-003
- `configurationAudit` — SA-CONFIG-001, SA-CONFIG-002, SA-CONFIG-003, SA-CONFIG-004
- `contractConsistency` — SA-MAKER-002, SA-MAKER-003, SA-MAKER-004, SA-CONTEXT-001, SA-VERIFY-001, SA-DATA-002
- `makerLifecycle` — SA-MAKER-003, SA-MAKER-005, SA-LIFECYCLE-001, SA-LIFECYCLE-003
- `runtimeEntrypoints` — SA-LIFECYCLE-001, SA-DELIVERY-001
- `messagesAndMakers` — SA-DATA-001, SA-MAKER-003, SA-CONTEXT-001, SA-DATA-002
- `businessNodeReview` — SA-LIFECYCLE-002, SA-CONTEXT-002, SA-ERROR-001, SA-ERROR-002, SA-VERIFY-001, SA-EFFECT-001, SA-OWNERSHIP-001
- `completionAndStartup` — SA-GRAPH-003, SA-LIFECYCLE-001, SA-LIFECYCLE-002, SA-MODEL-005, SA-MODEL-006, SA-LIFECYCLE-003
- `boundariesAndReuse` — SA-GRAPH-002, SA-API-001, SA-QUERY-001, SA-QUERY-002, SA-VERIFY-002
- `errorCauses` — SA-ERROR-001, SA-ERROR-002
- `sdkChanges` — SA-SDK-001, SA-TEMPORAL-001
- `buildAndDeployment` — SA-DELIVERY-001
- `generationAndVerification` — SA-GENERATED-001, SA-GENERATED-002, SA-TASK-001, SA-VERIFY-001, SA-VERIFY-002, SA-TEST-001, SA-TEST-002, SA-TEST-003

### review

- `businessAbstraction` — SA-GRAPH-001, SA-GRAPH-002, SA-DATA-001
- `handlerOwnership` — SA-GRAPH-001, SA-GRAPH-003
- `framework` — SA-TRANSPORT-001, SA-SDK-001, SA-API-001, SA-MAKER-003, SA-DATA-001
- `buildAndDeployment` — SA-DELIVERY-001
- `lifecycleAndModules` — SA-MAKER-001, SA-MAKER-003, SA-MAKER-005, SA-GO-STYLE-001, SA-GRAPH-003, SA-API-001, SA-GENERATED-001, SA-LIFECYCLE-003, SA-MAKER-006, SA-MAKER-007
- `contractConsistency` — SA-MAKER-002, SA-MAKER-004, SA-CONFIG-001, SA-CONFIG-002, SA-CONFIG-003, SA-CONTEXT-001, SA-VERIFY-001, SA-CONFIG-004
- `identity` — SA-MODEL-001
- `types` — SA-MODEL-001, SA-DATA-001, SA-DATA-002
- `boundaries` — SA-MODEL-008, SA-AUTHORITY-001
- `cardinality` — SA-MODEL-002
- `execution` — SA-MODEL-003, SA-LIFECYCLE-002, SA-CONTEXT-002, SA-OWNERSHIP-001
- `state` — SA-MODEL-004, SA-RETENTION-001
- `failure` — SA-MODEL-002, SA-ERROR-001, SA-ERROR-002
- `durability` — SA-MODEL-005, SA-TEMPORAL-001, SA-EFFECT-001
- `scheduling` — SA-MODEL-006
- `cycles` — SA-MODEL-007
- `proof` — SA-MODEL-001, SA-TASK-002, SA-TASK-003, SA-TASK-006, SA-VERIFY-001, SA-VERIFY-002, SA-TEST-001, SA-TEST-002, SA-TEST-003
