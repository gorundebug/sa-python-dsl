---
name: service-architect-authoring
description: Create or modify Service Architect topology projects whose editable source of truth is the typed sa-python-dsl API.
---

# Service Architect authoring

The graph reduces the context needed to understand the system, change it, and
review its behavior. It records explicit functional constraints for the agent;
it is not intended to describe or generate all implementation code. Preserve
those constraints during edits, and do not treat omitted internals as permission
to change behavior. Code generation is a supporting capability.

Before decomposing business logic, read
`../service-architect-business-modeling/SKILL.md` and the MCP resource
`servicegen://authoring/business-modeling`. Expose meaningful business stages
and process-level execution boundaries, not every function call, condition,
loop, or internal wait. Operator examples demonstrate capabilities, not a
mandatory decomposition. One function may implement an entire cohesive stage.

When the workspace has no project and the person wants a new system, call
`init_project` and edit the source file it names. Otherwise start by calling
`inspect_project` on the project root. Use its entrypoint and
manifest metadata to locate the Python model. Do not execute project Python just
to discover its structure.

For any change involving more than one stream, cardinality changes, concurrency, fan-out/fan-in,
conditional routing, task pools, errors, schedules, Temporal, or cross-service
communication, read `references/semantic-playbook.md` before editing. Also read
the relevant `servicegen://semantics/{topic}` resources. Do not select an API
method from a keyword alone: classify the trigger, cardinality, execution
boundary, completion behavior, durability, correlation, and failure path first.

Before adding or changing a node type, read
`servicegen://semantics/node-selection`. It holds the structural facts the
validation contract enforces, the discriminating question for each adjacent
pair of types, and the list of steps that must not become nodes at all. Choose
the business-stage boundary first, then the type, then the call semantics.

After each authoring action, read the matching leaf of
`servicegen://authoring/change-gates`: it names what to check for a node added,
an endpoint added or ports connected, and nothing else.

Before adding a connector or an endpoint, read
`servicegen://semantics/connector-selection`. A connector is one externally
configured connection and an endpoint is one operation on it, so a second
connector of the same type needs a second configuration, not a second
operation. The same resource records which connectors each service language
carries, which storage profile belongs to each language, and the rule that
Custom is used only when no standard connector can express the boundary.

When the task is to move existing code onto the framework rather than to
author a new model, read `servicegen://semantics/incremental-adoption` first.
A SubStream is the only graph entry without a transport and its accessor exists
whether or not the calling code is in the graph, so one business process is
ported at a time. Do not publish an HTTP or gRPC endpoint so that code in the
same service can call the graph.

Before wiring sources, sinks, makers or startup, read
`servicegen://authoring/implementation-guidelines`. Use `describe_architecture_object`
for existing mechanisms, constructors and examples; do not search the plugin or SDK sources
for them. Keep each independent handler in its own named
pipeline with fresh nodes; reuse function implementations, not handler nodes.
Pass business data in typed messages and inject narrow stage capabilities.
A meaningful label on Process does not justify hidden transport orchestration.
When authoring a Process, read `servicegen://semantics/process-visual-style`
for optional visual intent. Only choose a clear match to the actual stage purpose.
Omit it if unsure.

Separate cardinality, topology, and invocation semantics. `FlatMap` or
`FlatMapIterable` expands one value into multiple values. `Convert` forwards one value using the target language’s statically checked conversion or assignment, without a user function. `Split` broadcasts
each existing value to multiple graph consumers. `PriorityTaskPool` selects a
priority worker queue, while `ParallelCall` dispatches each incoming message
without a pool; neither operation expands a collection. For boundaries chosen
to be graph-visible, model each concern explicitly, then choose the call
semantics for each existing graph edge.

Declare a graph edge before assigning specialized call metadata. First use
`source >> target`, `target << source`, a factory `source`/`sources` argument, or
`from_sources()`. Only then call `source.function_call(target, ...)`,
`task_pool_call`, `priority_task_pool_call`, or `parallel_call`. These methods
validate and annotate an existing edge; they do not create it.

When a requirement has multiple materially different graph interpretations,
state the ambiguity and ask one focused question before editing. Do not silently
invent ordering, delivery, correlation, retry, compensation, or scheduling
semantics.

For an unfamiliar factory or method, read
`servicegen://authoring/object-index` or call `describe_architecture_object`
first to understand its purpose, use/avoid criteria and related recipes. Request
one object at a time; the returned factories contain live DSL signatures.
For the full method catalog, read
`servicegen://authoring/typed-api` instead of guessing its signature. Before
choosing a connector for a target language, read
`servicegen://authoring/connector-capabilities`, then read the authoritative
cached backend contract at `servicegen://capabilities/{language}`. If the cache
is unavailable or `doctor` reports a capability incompatibility, call
`refresh_capabilities` and read it again before editing. This refresh is an
explicit public network operation; passive resource reads never perform it.
Absence of a connector, endpoint kind, implementation, stream operator, call
semantics, or feature is not permission to substitute a similarly named value.
Do not hand-edit `.service-architect/capabilities.json`. For a known architecture
shape, select a recipe from `servicegen://patterns/index` and read
that recipe's decisions and anti-patterns before editing.

Keep validation metadata synchronized with capabilities. If
`servicegen://workspace/current/validation-contract` is unavailable or `doctor`
reports a revision mismatch, call `refresh_validation_contract`. For every
returned `SG_*` diagnostic, read its `validationRuleUri` before repairing the
model. Apply the catalog remediation to the reported path and details, but never
reimplement or bypass a rule whose evaluator is `servicegen`.

Treat typed Python as the editable source of truth. Treat the canonical YAML path
reported by the manifest as a generated interchange artifact; do not edit it to
make an architectural change.

Prefer concrete factories such as pipeline stream factories, connector endpoint
factories, and type factories. They expose only properties valid for that entity.
Use object references for modules, packages, pools, types, pipelines, endpoints,
and streams rather than repeating serialized string keys.

Keep declarations in their domain folders: project, services, pipelines,
connectors, endpoints, modules, packages, pools, and types. Connect internal
pipeline streams in the pipeline module and cross-pipeline or cross-service
relationships in the owning service module.

For request-driven PostgreSQL or S3 operations, read
`servicegen://semantics/query`, `servicegen://patterns/storage-query` and the
relevant `servicegen://examples/query-postgresql` or
`servicegen://examples/query-s3`. Use a distinct Query stream: the connector
selects the native library and the endpoint selects the operation. Get/Put are
endpoint operations, not new stream kinds; SQL RETURNING uses Rows. Discover the
exact factory and endpoint signature through the live API catalog.

Each Query commits on its own. When several operations must commit together, use a
Transaction with one Statement per operation: read `transactions` in
`servicegen://semantics/query` and `servicegen://patterns/storage-transaction`.
Lead every path of the body, error outputs included, to its result, and declare
the caller with `calls`.

When a stage needs the results of several SubStreams for one message, use a
CallGroup instead of a Process that starts concurrent tasks and joins results. The node
makes the calls, in parallel or in order, with one timeout: read `callGroup` in
`servicegen://semantics/substreams` and `servicegen://patterns/call-group`. It is
supported by all six SDKs.

Model request/result/error types and the visible request producer. Query can
emit zero or many results; EndRequest receives the result collector and may emit
an application-defined completion. Do not create a completion port or assume an
empty result answers a waiting SubStream. Select an explicit empty/error reply
or a caller deadline when the application needs a reply. Use ordinary graph
call semantics; queued output does not imply downstream completion.

Check native features `queryCodeBuilder`, `queryStreamingBody` and
`queryListObjectsV2` in the selected backend capabilities. A missing feature is
unknown, not supported. Keep native SQL/builders and S3 mapping inside the
endpoint handler; expose meaningful storage stages, not each SQL expression.
If an installed runtime/catalog lacks Query, report the version mismatch rather
than substituting Sink or claiming local skill text upgrades the installed MCP.

For visual components, read `servicegen://semantics/visual-components` and its
linked API signatures before editing. Components annotate equivalent connected
fragments, not whole-pipeline groups or runtime wrappers. Declare and connect
the concrete streams first, then register repetitions with `service.component`
and `component.fragment`; retain their existing function identities. Do not
introduce nested/overlapping membership or `component_instance`. After changing
member functions, types or links, validate equivalence again; use the Designer's
explicit Rebuild preview rather than silently rewriting the business topology.

For supported additions, use `inspect_python_authoring` to get the exact source
revision and an insertion site. `add_node`, `add_endpoint` and `connect_ports`
prepare previews rather than immediately changing source. Use
`preview_python_changes` for a connected batch that must validate as a whole.
Argument values are typed Python expressions and references, not another JSON
graph model. Preserve existing names, functions and module organization.

Review both sourceDiff and architectureDiff, including every affected instance
of a shared factory, before `apply_python_changes`. An expired or stale preview
must be rebuilt, not forced through. Application is atomic for one source file;
the editor does not rewrite existing expressions or flatten a modular project.
If the edit site is unsupported, use the explicit diagnostic rather than
silently regenerating Python from YAML.

For `connect_ports`, `data` creates the primary edge, `additional` appends a
Join/MultiJoin/Merge input with `<<`, and `error` creates the edge and registers
the owner's Error consumer. Do not use a primary connection to append a second
input. Review Case branch order and result bindings explicitly. No invocation
semantics is inferred by this operation.

When a pattern resource provides example code, treat it as checked model
construction, not implemented business logic or proof of runtime behavior.
Choose domain types and completion/failure policies before adapting the example.

After an edit, use `validate_project`. Export canonical YAML only after validation
succeeds.

After a complex edit, call `preview_architecture_diff` and review the semantic
entities and links against the user's intent. Validation proves model integrity;
it does not prove that the selected topology implements the intended behavior.
Use `servicegen://authoring/review-checklist` for the final architecture review.

For a YAML-only architecture, call `import_yaml_project` with workspace-relative
source and output paths. The output must be absent or empty. Treat the resulting
Python project as a migration candidate until validation and YAML round-trip agree.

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

Use the shared `servicegen://authoring/architecture-rules` catalog for stable requirement IDs and the generated `make architecture-check` for implementation checks when a generated project is present. Every rule has an explicit verification status. `review_required` and `unverified` need separate evidence or review. For business implementation, inspect and maintain the affected `spec` tasks according to the implementation skill.

## Projects inside a workspace

Use the `resources` links returned by `inspect_project` for the selected project.
`servicegen://workspace/current/*` always refers to the registered workspace root;
calling a tool with `project_path` does not change a global current project.
For a nested project, the returned links scope the canonical graph, audit, business
tasks and backend metadata to that project. Use these links as returned, including
encoded spaces and path separators. Reads are passive; validate/export explicitly
when a fresh canonical snapshot is required.

Use `inspect_graph` to read the exported architecture. Without a selector it lists
every service, pipeline, connector and endpoint; use it for project-wide questions.
Then select what the change concerns to get complete definitions. On a large project
the `graph`, `dsl` and `tasks` resources also answer with an overview and name the
`fullResource` holding the whole document.

For questions about what a particular pipeline does, start with `inspect_pipeline`
using its pipeline key and, when needed, service. It returns the declared stages,
business descriptions, branches, error paths, result references, calls and endpoint
contracts in dataflow order. Open business code only when the question requires
the implementation itself. Use `designer_view` with the same selectors and
`hide_error_paths`, `hide_declared_calls`, `when_on_edges`, `errors_on_edges` for
a visual view. Set `svg_viewer=True` and open its `ui.fallbackUrl` for an SVG viewer link.
Use `activity_diagram(pipeline=..., service=...)` for a UML-style activity diagram
with service swimlanes. It accepts `hide_error_paths` and `hide_declared_calls`;
open `ui.fallbackUrl` to display the SVG. Declared call associations do not assert
actual business-code execution order.
