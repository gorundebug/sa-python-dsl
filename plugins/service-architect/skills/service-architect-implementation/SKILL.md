---
name: service-architect-implementation
description: Implement, change or review generated Service Architect business code, makers, runtime wiring, builds, containers and Compose/Kubernetes delivery. Use modeling guidance when the process changes; not for unrelated application code.
---

# Implement the modeled process

Read the choice topic named in the affected task before implementation and the action gate for the change. Use `describe_architecture_object` and
cached capabilities to find the existing mechanism, and its canonical example before
deciding that a capability is missing. These resources
are guidance, not an alternative DSL or proof of backend support.

For a join, delay, HTTP or gRPC function, call `describe_architecture_object` with
the `language` of the service. `runtimeContract` has the call rules, what differs in
that runtime, and a tested example. Read it first; search the SDK sources only for
what it does not answer.

After `apply_generation`, read `configurationValues` before starting a service: the
merge keeps the listed `overrides.yaml`, and the service uses its values. Add every
`missing` value. Under `different`, update a setting you changed in the model and leave
a value set on purpose for the environment.

## Where initialization goes, and what the project already provides

Before changing a maker, a dependency, configuration access or the service entry
point, read `servicegen://semantics/service-composition`. It holds the phase
ladder of the generated bootstrap, the names of the hooks that are yours in each
runtime, the rule that a stage receives only the capabilities it needs, and the
three distinct ways configuration is reached — a statically selected field at
wiring, a by-id lookup inside a reload listener, and never a search by name from
a business function.

Before adding a build target, a script, a Compose file or an environment setup,
read `servicegen://semantics/project-surface`. The file name is the ownership
boundary, the root Makefile is yours and already includes the generated one, and
the common command set is the same in every language pack — run the help target
before adding anything. Production, staging and tests share one setup path and
differ only in their values file.

`servicegen://authoring/change-gates` is the validation index: it maps the action
you just performed — a node added, an endpoint added, a handler implemented — to
one small leaf naming exactly what to read and what to run. Read the leaf for your
action rather than the whole document; each is under a kilobyte. The subsystem
view at `servicegen://authoring/change-gates-subsystems` is for planning a change
that spans several actions.

## Validation is part of the change

Do not skip a check because the change looks small, and do not report work as
finished while one is open.

- After a model edit call `validate_project`. Fix every error; fix or explain
  every warning, for example `SA_MODEL_EMPTY` or `SA_SUBSTREAM_WITHOUT_CALLER`.
- After a code change run `make architecture-check`, `make lint` and `make test`,
  then answer the open review units of the affected tasks. Read the cited code
  before each verdict.
- When behaviour changes, update its existing tests instead of adding new ones
  beside them; delete the tests of removed behaviour. Every test is run by
  `make test`, by `make integration-test`, or is listed in `spec/manual-tests.md`.
- Never make a check pass by editing generated rules, recorded evidence or the
  checker, by deleting or weakening a test of behaviour that still exists, or by marking a task as done.
- When a tool is unavailable, needs sign-in, or a check cannot run, tell the
  person. Do not continue as if it had passed.
- Name the checks you ran, their results and what is still open in the final answer.

## Architecture rules and task verification

Use `servicegen://authoring/review-queue` for current review obligations. The shared rule IDs come from the generated checker and [architecture rules](references/architecture-rules.md). After generation implement the functions one at a time: `next_task` returns one task with its description and checklist; call `task_context(task=...)` with its exact path before implementation to obtain the current task, relevant graph bindings, pipeline flow, files, rules, verification obligations and canonical examples in one response. Use `find_canonical_examples(language=..., operator=..., connector=..., feature=...)` for additional actual SDK examples, selecting the matching implementation and connector. Call with language alone to see coverage. An absent example or rule diagnostic does not establish unsupported functionality or completed review. Write the function and its tests, complete the task, then call `next_task` again. The checker rejects a written function whose task is not completed, also after a commit. Before changing business code, call `inspect_business_tasks`, identify the affected tasks in `spec` (pass `file` for the task and open review questions of the file you are about to edit), and read their checklists. Follow `spec/implementation-order.md` and the implementation-order.md files in each service and pipeline directory; filenames identify functions and the order files describe the sequence from the graph inputs. Complete a connected capability, check the manual items when satisfied, and set `TASK_PATH` to the exact project-relative `path` in `spec/tasks.generated.json` (including its package prefix when present) and run the generated Docker-backed `make architecture-check` and `make architecture-check ARCHITECTURE_CHECK_ARGS="--verify-task $TASK_PATH"` for the affected tasks together. The task of an HTTP or gRPC Input can contain a `Call example`: complete the command with a valid request, run it against the running project and record the response there. The checker does not accept such a task without it, but does not run the command itself; never write a response you did not receive. The checker records successful verification and progress; multiple task paths are supported. After implementation, use `next_review_item(task=...)` and `answer_review_item` with exact citations and issued fingerprints, or the generated CLI. Read the linked guidance when a finding is returned, then fix and answer the new unit. Review every rule status. `review_required` and `unverified` remain open obligations; `gated` names the corresponding change gate. A `review_pending` status of `run_verification` means the code passed and only review questions are open: answer them, do not rework the code. A passing static check establishes only its declared condition; functional behavior requires runtime evidence.

## Keep the model and code aligned

For process-level changes, edit typed Python first, validate and inspect the
semantic diff, export, generate/merge, then implement the generated contracts
within the authorized scope. For implementation-only changes that preserve the
process contract, avoid unnecessary model edits and generation.

The graph shows independently meaningful stages and execution choices, not AST.
Keep algorithms, SQL, encodings and local data structures inside cohesive stages.
Use native endpoints, Cron, Delay, result/error paths and pools for their supported
jobs. Do not conceal broker consumers/producers or background orchestration in
Process or a Custom Sink when a standard endpoint covers the requirement.

Every independent handler owns a named pipeline with fresh processing, error and
reply nodes. Reuse business function identities on separate nodes. Shared factories
must create fresh flows. Do not merge unrelated inputs because they share types
or functions, or add routing just to send their responses back. Real business
joins and callable SubStreams still have legitimate explicit purposes.

Inject only the capabilities each stage needs through its maker. Service-owned
shared state is valid; global service scopes and service locators in every stage
are not. Carry actual business inputs, plans and results in typed messages, not
private context/global registries hidden behind IDs. Records use `struct_type`;
interfaces and genuinely opaque types use `custom_type`.

Use the function's generated, user-owned `FunctionNameDependencies` type for
additional dependencies. Its own maker accepts a typed nullable dependency
parameter as its final argument; the generated default wrapper supplies null
(`nil` in Go). Both the
registered callback and the user-owned maker receive the real context, the
concrete typed stream/endpoint configuration and the environment. An application-owned
closure forwards `(context, config, environment)` and passes populated dependencies
as the fourth argument to that same maker. Put validation and construction
there, not in parallel constructors beside an unconditional-error maker stub.
Reject null or missing fields at initialization when dependencies are required;
accept null when no extra dependency is needed. Preserve dependency fields during
regeneration. Name callable dependency fields after the actual SubStreams in the
model, not generic `graph`/`recovery`. Apply the same explicit typed contract to
every backend using its nullable pointer/optional representation; preserve
borrowed dependency lifetimes through asynchronous construction and service use.

A CallGroup is the exception: its operator calls the SubStreams and registers the
calls itself. Its function has no dependency fields for them and its maker
registers nothing. Implement only the interface in `<function>.generated.go`:
`Results`, which receives the value or the error of every call exactly once, and
the `<Entry>Request` methods, which build arguments. Handle calls without a result
there; do not start goroutines or set another deadline.

Every node or endpoint use has its own maker override and default instance, even
when several nodes use the same function implementation. Configure the maker by
node, not by implementation name. Share state only through explicit Dependencies;
do not cache one business object in a callback for multiple nodes. Initializer
groups belong to uses, so uses of one implementation may initialize in different
groups. The implementation and its editable source file remain shared.

A maker may register a service-lifetime listener with VerifyConfig and ApplyConfig
(canonical language spelling). No initial replay: use the concrete maker config
initially. The SDK invokes every pure VerifyConfig before any ApplyConfig; any
verification error or panic rejects the candidate without application. Verify does not
create external resources or retain prepared state. Apply receives the same immutable
candidate, repeats deterministic parsing and safely publishes node-owned state. Apply
has no error return; unexpected parsing errors must propagate as programming contract
violations, never silently return. The developer owns synchronization, resource
lifetimes and nondeterministic operations; SDK adds no discard/release hooks or
universal state holder. A typical example verifies parseSettings(cfg), then apply
repeats parseSettings(cfg), panics/throws on unexpected failure and atomically stores
one immutable settings reference; readers load it once per coherent operation. Reload
success is counted only after all apply calls complete. Logs and metrics identify the
node; observed and applied generations differ on rejection. No request-wide generation
consistency is promised. Do not recursively publish or wait for shutdown inside
listeners. Subscriptions stop before handler destruction; no manual unsubscribe.
Temporal Workflows retain history-recorded configuration and must not consume service
hot reload.

Dependencies are not an alternative configuration channel. Read a node's
adjustable scalar settings from the typed configuration passed to its maker and
supported typed Properties, validating them at initialization. Arbitrary keys,
objects and arrays retain their values and exact key spelling through loading,
overrides and snapshots; use typed accessors and distinguish a missing
key from an invalid present value. Do not recover a raw map or cast Any/unknown
values in business code. Duration strings support `ns`, `us`, `ms`, `s`, `m`, `h`;
numeric duration properties mean milliseconds. Generated wiring passes
the concrete named config field directly; do not look up maker configuration
by ID or name at runtime. Distinguish stream
properties from endpoint properties. Private implementation constructors may
receive validated typed options, but do not duplicate settings such as endpoint
timeouts in Dependencies merely for convenience. Inspect the actual context
contract; report a missing native lifecycle/configuration capability instead of
concealing it behind a service locator or an unnecessary callable wrapper.

In Go, place maker documentation above the maker function. Document its Dependencies type separately.

In Go, write non-empty struct literals with named fields, one field per line and
a trailing comma. Apply this to Dependencies and other structs, not only long
literals. Do not use positional struct construction or single-line capability
bags: each dependency change should occupy its own reviewable diff line.

Review full contract consistency, not only maker versus Process: model/types and
signatures, configuration, dependencies, initialization, execution/callbacks and
shutdown must agree on required/optional behavior, ownership and failure handling.
Reject missing construction requirements before activation; optional capabilities
must actually support absence. Keep future request validation at its boundary.

Configuration hooks register factories; construct business objects in the actual
runtime maker phase after required infrastructure is ready, not eagerly in a
configuration hook or lazily in execution. Forward the callback's real context and
environment in every maker kind, nested call and test. Nullable Dependencies is
not permission for null context/environment or a Background/TODO substitute.
The runtime already supplies the root context. Application code only inherits
the appropriate received context or derives a child from it; it does not create
a replacement root, including at a service initialization entrypoint.
Select one effective application registration explicitly; distinguish supported
generated-default overrides from silent application overwrites that change mode,
authorization or ownership. Inspect backend-specific lifecycle order and verify
supported variants through startup, execution and resource release. See
`makerLifecycle` and `contractConsistency` in the implementation resource.

Propagate the received context. Respect the actual consumer/result/error and
SubStream invocation contracts; they are not interchangeable. For potentially
missing results, inspect the canonical Process Order work/Delay/result-merge
pattern. Specify no-work, timeout, correlation and late-result behavior without
inventing callback success, collector lifetime tracking or a parallel dispatcher.

`Out`/`Emit` and ordinary `Consumer.Consume` submit work; returning from them
does not prove downstream completion. Never cancel an emitted child context
with a defer tied to the source/Process function returning: a pool or parallel
edge may not have started the work yet. Cancellation belongs to the actual
request/invocation completion, error, timeout or shutdown owner. Keep configured
deadlines effective. If a child context only bounds an awaited local read,
cancel it locally and emit with the received operation context, not that child.
Inspect actual endpoint result/error lifecycle; do not discard cancel functions,
invent completion, store hidden cancellation registries, replace parent contexts
or forbid asynchronous links to hide incorrect ownership. Audit helpers and
test wiring as well as endpoint sources. An explicitly awaited SubStream call
has a different completion contract from ordinary emission.

When reviewing business code in any node, assume every allowed downstream edge
may execute asynchronously even if the current profile uses direct calls.
Trace ownership of contexts, values, buffers and open resources after emission;
do not close/free/cancel what queued work still needs or mutate transferred values
without an explicit ownership/copy contract. Review success, errors, no-work and
fan-out completion. Check this deterministically with a consumer that begins only
after the producer returns, not timing-based sleeps. See `businessNodeReview` in
the implementation resource for the mandatory review questions.

Identify each pipeline's endpoint, scheduled, SubStream or startup/CLI trigger.
Before changing SDK startup, inspect concurrency and cancellation and consider
narrow application-owned readiness/checkpoint coordination through makers.
Temporal is for durable orchestration, not every periodic or low-latency operation.

Keep one normal service bootstrap for the supported runtime modes of the same
modeled service. Select mode and capabilities through service configuration and
the existing makers, DI and lifecycle hooks. Do not add a second long-running
CLI that creates another ServiceApp, reconstructs configuration, or takes over
startup, signals, telemetry and teardown merely to enable an existing graph or
attach a supervisor/control channel. Such resources belong to the service's
owned initialization and shutdown, with partial-startup cleanup and inherited
contexts. Inspect the selected backend's actual lifecycle before wiring them.

Trace the binaries actually selected by image ENTRYPOINT, Compose, Helm,
supervisors and acceptance tests; a correct generated main does not prove that
deployments use it. Migrate those callers together and remove superseded launchers
when compatibility is not required. One-shot migrations, diagnostics and genuinely
separate processes remain valid commands; do not confuse them with a second
bootstrap of the same service. Verify configured modes through the normal entrypoint.

## Select configured behavior in makers

Before implementing an external integration, check whether it can be replaced by
a local or test implementation without changing business logic. If not, revisit
the dependency boundary before implementing the integration; do not make testing
depend on rewriting the application process.

When implementing business logic, explicitly analyze dependencies on external
systems and components, especially external APIs, cloud services, storage and
dependencies that need substitution in tests. If functionality has or needs
alternative implementations under a shared contract, including real and test
implementations, define the interface at that responsibility boundary and inject
the selected implementation through DI. Business logic must not depend directly
on a concrete provider. Do not introduce abstractions as a formality without a
real boundary or alternative-implementation need.

For a substitutable external system, define a narrow interface in terms of domain
operations before binding business logic to a vendor or environment. Reuse the
SDK/connector contract if it already supplies this boundary. Inject the selected
adapter through normal makers and typed Dependencies; keep vendor SDKs, wire
formats, authentication and response translation inside that adapter. Do not add
interfaces for unrelated internal helpers merely to satisfy this guidance.

For expensive or remote boundaries, provide a test adapter behind the same
interface. Preserve the real service bootstrap, graph, orchestration policy,
persistence and result/error lifecycle. For example, a local infrastructure
adapter can create isolated containers instead of renting remote machines: it
must report actual container state and confirm deletion, not fabricate successful
processing or replace the controller being tested. Exercise shared contract
scenarios where applicable, including cancellation, uncertain outcomes and cleanup.
HTTP mocks test a vendor adapter's protocol; they alone do not establish this
domain boundary or connected behavior. Run feasible local substitutes before
paid/destructive acceptance without claiming they prove real provider or hardware
behavior. Boundary choice and test fidelity require review, not a static pass
merely because an interface declaration exists. See `configurationDrivenBehavior`
in the implementation resource and the review checklist.

When configuration changes an existing stage's behavior but preserves its
input/output and process contract, keep the pipeline and inject a narrow behavior
interface. The registered maker validates configuration, constructs the selected
implementation and passes it through the function's typed Dependencies. The
working function uses the interface, not deployment-mode switches or a service
locator. Validate the selected implementation's mandatory dependencies at startup;
nil/null is not a mode selector. Unknown modes or incomplete implementations fail.

A restrictive or observation-only implementation is an explicit policy, not a
dummy to silence validation: define its permitted operations and outcomes, reject
unsupported operations, and never fabricate completion or authority. Test actual
configuration selection and execution for each supported implementation.

Do not introduce alternate graphs, disabled maker callbacks, nodes without
implementations or generator/SDK extensions merely to select behavior that fits
the existing contract. Topology changes remain appropriate for genuinely different
process responsibilities or execution contracts. Apply this pattern across
languages using their normal interface/trait/protocol and maker mechanisms.

## Keep extensions and ownership explicit

Preserve each generated business-function type, its own execution method and
maker. Do not replace it with a type alias to another function or to a shared
implementation, or rely on embedded/inherited execution methods to erase that
boundary. Extract reusable logic into a separate non-generated package/module;
each function delegates explicitly and its maker injects its own dependencies.
If the model intentionally reuses one function identity on several nodes, reuse
that identity instead of inventing new functions and aliasing them afterwards.
This is not a ban on generated transport/type-contract aliases. When correcting
a business-function alias, audit sibling functions, constructor return types and
maker wiring, then test each affected generated path independently.

For example, `AwaitManualAnalysis` and `AwaitReprocessingAnalysis` remain distinct
concrete functions with their own methods and makers; both may call a helper in
`staginglogic`. Neither is `type AwaitManualAnalysis = AwaitPreparedAnalysis`.

An SDK change requires a demonstrated reusable gap after considering standard
contracts and a simpler application design. Application policy and batching belong
in user capabilities and supported endpoint properties/configuration, not new
product-specific SDK/DSL fields. Internal helpers implementing declared SDK
contracts are different from optional hooks that invisibly select behavior.

For general SDK semantic changes, check all applicable implementations and their
generated contracts. C++ userver and C++ Coro remain independent. Record missing
support and unverified cases; do not patch upstream or silently weaken guarantees.

Keep API contract modules separate from service implementations and unrelated
shared libraries. Implement a public modeled type in its declared owning module;
consumers import it, not the reverse. Do not leave a public alias pointing at a
consumer's private implementation or application model as a substitute for the
declared contract. For request-local graph values, model a private local type
instead of inventing an external contract module solely to share business code.
Audit sibling types, generated imports/serdes and module dependencies after such
a correction; remove obsolete managed contract artifacts only after tracing users.

Never lose the cause of a failure. At every level, an error returned or raised
because of another one wraps the original and says what was being done: `%w` in
Go, `raise ... from` in Python, `cause` in TypeScript, `source()` in Rust,
`std::throw_with_nested` in C++. Do not replace it with a general message, keep
only its text, or ignore it. Context cancellation is additional evidence, not
a replacement for a failed Scan/Commit/read. Redact public responses at the API
boundary, after logging the complete error; do not erase the internal cause to
produce a safe public classification.

Use the destination project's merge entrypoint and hooks;
a fresh archive's default hook is not the installed project's policy. Preserve
existing template path/name headers and ownership contracts. Review stale-file
removal and protect user-owned files and data.
CLI and IDE generation must enforce that same installed-script selection.
When hooks require project build inputs, name them explicitly through
`SERVICEGEN_MERGE_ENV_ALLOWLIST`; do not implicitly pass API credentials or the
entire caller environment. Verify actual hook execution, preserved project
overrides and rejected hook failures, not just archive generation success.

## Implement an endpoint handler against its contract

Before writing any handler, read `servicegen://authoring/endpoint-handlers`. The
compiler checks the signature and nothing else. Which callbacks run sequentially
and which run concurrently, and what handler state may therefore be shared; that
a failed BeginRequest is not followed by EndRequest, so it releases what it
acquired itself; that completion is not acknowledgement and a processed message
still needs the explicit one its connector defines; that asynchronous send
callbacks outlive EndRequest and must not have their state released under them;
and that EndRequest returns an error on gRPC but not on Kafka or the brokers —
all of these are runtime contracts that a build never reports.

One request has one stream ID, but can become many messages. Two requests must never
share a stream ID, so never build it from a business key. Two active messages must
never share the pair of stream ID and message ID. The stream ID lives
in the context and leads a result back to the waiting request; the message ID,
which you choose, selects the callback inside it. The runtime itself sends the stream
ID with published messages and restores it at the consumer; a Sink handler has no
method for it. Always pass on the context you received. Read `requestIdentity` in the same resource before you split, join or
publish messages of a request that waits for an answer. A Temporal Sink builds the
Workflow ID from its message ID: when one request sends it several messages, each
needs its own ID, or only the first one is executed.

## Implement request-driven storage with Query

For Query work, read `servicegen://semantics/query` for the selected backend's
operations and limitations. Query is independent from Sink: the connector selects
the library, the endpoint selects the operation, and the stream declares emitted
result types. It can emit zero or many results. The SDK supplies `StreamContext`
directly in every lifecycle callback, native request builder and result mapper.
Read stream/configuration, logger and result/error collectors from that context;
do not save framework context in application request state to bridge callbacks.
State owns business/native-operation data only. Do not retain a borrowed context
or its collectors beyond the invocation lifetime. Check the selected SDK version:
the coordinated context contract must not be assumed for an older release.
`EndRequest` can use its supplied context to emit an
application-defined completion value; do not add a separate completion port.
Empty success emits zero values. If a callable SubStream awaits a reply, define
the application's empty/error reply or use a caller deadline; routing an error
does not itself return a SubStream result.

Operations that must commit together are Statements of one Transaction. Read
`transactions` in `servicegen://semantics/query` before you write the caller: its
collector returns Continue, Commit or Rollback, the commit is executed after the
collector, so answer after the call has returned. Decide what to do after a
conflict and after an unknown outcome. Pass on the received context, because it
carries the transaction, and check the limitations of the selected language.

Create shared pools and native clients through service infrastructure makers,
as for gRPC. Endpoints reuse them; main and per-request handlers do not create
clients. Preserve native resource ownership through service shutdown, release
request cursors/bodies before EndRequest, and use the received context. Completion
of Query is not proof that asynchronously scheduled downstream work has finished.
The normal error lifecycle is not a panic/process-crash recovery guarantee.
Keep downstream business errors on their own Error paths; do not label an
exception from downstream code as a native database/storage failure.

Use parameterized native query builders or user-owned SQL files. Keep secrets in
runtime configuration. Do not silently retry partial results or writes whose
outcome is unknown. Check native buffering and pagination capabilities rather
than assuming every S3 implementation streams bytes or uses identical tokens.
Go's default Bun connector uses pgx through database/sql for native cancellation;
custom pool makers must preserve request cancellation and deadlines. Rust Query
handlers borrow `servicelib::dataquery::StreamContext`, matching generated endpoint
traits, and delegate delivery to the ordinary graph collector.
Authoring support alone does not prove runtime acceptance for a target language.

## Use the generated build and deployment path

Build, test, lint, format, generate code and run the project in Docker, through
`make`. The developer's machine needs only make, Docker and git.

- Do not install compilers, packages, CLI tools or databases on it, and do not
  call `pytest`, `go test`, `tsc`, `npm`, `cargo` or `cmake` there directly.
- Before running any command by hand, run `make help` in the project root, or
  `make -C <service> help` for one service, and use the listed target.
- `make test`, `make lint` and `make lint-fix` run in Docker for every language.
  `[host]` marks a target that runs on the developer's machine; for an unmarked
  one read the recipe.
- If a target is missing or runs on the host, add a Docker target to the root
  Makefile. To make the standard command use it, write
  `override LANG_TEST_TARGETS := golang-test database-test` before
  `include make.generated.mk`. Without `override` it has no effect.
- A merge keeps the root Makefile and files you add, such as `Dockerfile.test`. It
  replaces the Dockerfiles the generator provides, so prefer your own file. In an
  application project keep a provided one you deliberately changed by exiting
  with code 10 for its path in `scripts/merge_file.sh`. Add no such exceptions in
  canonical example projects.
- If a tool or library is missing, add it to the Dockerfile and rebuild the
  image. Start databases and brokers with Compose.

Test Kubernetes as well as Compose. A change of services, configuration, images
or environment is finished only after both deployments passed; if one was not run,
say so.

- Add databases, brokers, caches and similar services to Kubernetes through their
  operators and custom resources, not a hand-written StatefulSet. Check first what
  the generated scripts already install.
- Install them from a root Makefile target and make it a prerequisite of
  `kubernetes-up` and `kubernetes-deploy`.
- Run `helm` and `kubectl` from the project's containers.
- Check with `make kubernetes-up`, then `make kubernetes-test` for repeats.

The `containers` and `kubernetesEnvironment` sections of
`servicegen://semantics/project-surface` have the full steps and examples.

Use the generator-provided project entrypoints for builds, container/image
preparation, Docker Compose and Kubernetes cluster/environment setup, deployment
and teardown. Inspect their actual commands and extension points first; do not
assume every backend has the same target names.

Extend that path with missing environment dependencies, local-run settings and
test profiles through supported hooks, configuration, Compose overrides/profiles,
Helm values or equivalent mechanisms. Scenario helpers may prepare isolated data
and perform actions/assertions, but must delegate shared build/deployment and
cleanup to the standard lifecycle. Do not accumulate independent scripts,
Dockerfiles or charts that reimplement it, or build substitute service binaries
only for acceptance. Ordinary commands, local launches and tests must share the
same implementation and artifact contract while varying configuration.

Preserve extensions across regeneration using supported ownership/hooks. Fix and
verify a broken standard entrypoint rather than bypassing it. Improve the
generator only for genuinely reusable, configurable capabilities; keep
project-specific infrastructure in project extensions. See `buildAndDeployment`
in the implementation resource and review checklist. This shared skill is used
by both the Codex and Claude plugin packages.

## Verify connected behavior

Complete the connected capability before heavyweight acceptance. Prepare tests
alongside implementation; fix errors autonomously within scope and repeat only
affected checks. Compile and exercise generated paths through their actual makers,
endpoints and result/error connections. A direct function test or YAML export is
not proof of runtime wiring. Report implemented versus verified behavior separately
and keep the functional plan current.

Use the current review queue before completion. SubStream call links in the
diagram and IDE come only from `calls` declared in the model, not from code. When
a function starts or stops invoking a SubStream, change its declaration too. The
calls of a CallGroup change only in the model: regenerate after changing them.

For optional String/Bool/Int/Duration properties, use the default form when appropriate: Go `IntOr(name, fallback)`, Rust `int_or`, or the Python/TypeScript/C++ reader with its second argument. Defaults apply only to absent keys; do not catch invalid values or null and silently substitute a fallback. Duration defaults have the native reader result units, not numeric-input milliseconds.
