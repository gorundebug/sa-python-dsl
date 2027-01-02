# Service Architect MCP Server and Python DSL

**Give your agent an architecture it cannot quietly break.**

A local **Model Context Protocol (MCP) server** for designing service architectures
with typed Python, validating pipelines, viewing their graphs, and generating
service projects. Connect it to an MCP client over **stdio**; no hosted MCP URL or
listening port is required.

An agent writing straight into a service tree leaves you half a million lines to
review and no way to see the shape of what it built. Here it edits a typed graph
instead: the architecture rule catalog covers 52 rules, including 7 enforced
automatically, 11 partially checked, and 34 requiring review. The diagram is
derived from the model, as is the service code for six runtimes, so a change of
intent shows up in the graph.

This holds at scale: models in active use reach thousands of nodes across several
services, mix Go and C++ coroutines in one description, and cover throughput
pipelines and latency-bound request/response systems alike.

## What an agent can do

- Discover architecture objects, supported connectors, and modeling guidance.
- Inspect a Python model, add nodes and endpoints, connect ports, and preview changes.
- Validate the model and export canonical YAML for the visual Designer.
- Request code generation, preview the generated changes, and apply them to a project.
- Inspect business tasks, run project verification, and display the architecture graph.

Python remains the editable architecture source. Business logic remains ordinary
application code. See the [workflow and tool documentation](docs/codex.md).

## Connect any stdio MCP client

Install [uv](https://docs.astral.sh/uv/getting-started/installation/) and Git.
The package requires Python 3.11 or newer. Add the following server entry to your
client's MCP configuration (the surrounding configuration format may vary by client):

```json
{
  "mcpServers": {
    "service-architect": {
      "command": "uvx",
      "args": [
        "--from",
        "git+https://github.com/gorundebug/sa-python-dsl.git@8ab58165ac69d90e686c5ea5fc15d2aad78cf3f9",
        "sa-dsl-mcp",
        "--workspace",
        "/absolute/path/to/your/project"
      ]
    }
  }
}
```

Replace the workspace path with your local project directory. Make `uvx` available
to the client process, or use its absolute executable path. The example pins the
same server revision as the bundled plugin. Restart or reconnect the client after
saving its configuration, then ask it to inspect the project.

Local model inspection, validation, and YAML export do not require a generation
API key. Remote code generation requires `SERVICE_ARCHITECT_API_KEY` and the backend
configuration described in [the generation setup](docs/codex.md). Generation sends
the architecture model to the backend. Capability discovery and hosted Designer
assets also use network access. Only open trusted Python architecture projects:
validation and export execute their Python entrypoint locally.

## Agent plugins

For the manifest-driven Codex and MCP workflow, see
[`docs/codex.md`](docs/codex.md); for the Claude Code plugin, see
[`docs/claude-code.md`](docs/claude-code.md). Typed Python is the editable source
of truth; canonical YAML is generated for Designer interchange and code generation.

Both agents install the same plugin folder. Install
[`uv`](https://docs.astral.sh/uv/getting-started/installation/) first.

### Install in Codex

```bash
codex plugin marketplace add gorundebug/sa-python-dsl
codex plugin add service-architect@service-architect
```

#### Install on macOS using the bundled CLI

```bash
CODEX="/Applications/ChatGPT.app/Contents/Resources/codex-cli/CodexCLI.app/Contents/MacOS/codex"
"$CODEX" plugin marketplace add gorundebug/sa-python-dsl
"$CODEX" plugin add service-architect@service-architect
```

For a local checkout, replace `gorundebug/sa-python-dsl` with the checkout's
absolute path. See [the Codex installation instructions](docs/codex.md#codex-plugin).

### Install in Claude Code

```
/plugin install service-architect --marketplace gorundebug/sa-python-dsl
```

Or from the shell:

```bash
claude plugin marketplace add gorundebug/sa-python-dsl
claude plugin install service-architect@service-architect
```

Claude Code also gets `/service-architect:inspect`, `:validate`, `:export`,
`:generate`, `:review` and `:designer` as shortcuts into the same MCP tools.

`sa-python-dsl` is a typed authoring layer for Service Architect graphs. Python is
used to compose and reuse graph definitions; the resulting YAML remains the stable
input contract for the existing designer and code generator.

<p align="center">
  <a href="https://www.gorundebug.com"><strong>Open Service Architect</strong></a>
  &nbsp;&middot;&nbsp;
  <a href="https://www.gorundebug.com/help/python-dsl">Python DSL documentation</a>
  &nbsp;&middot;&nbsp;
  <a href="https://github.com/gorundebug/sa-python-dsl/tree/main/examples/processorder">Process Order example</a>
  &nbsp;&middot;&nbsp;
  <a href="https://www.youtube.com/watch?v=fNv2Jz8lHiw">Watch demo</a>
</p>

![A Service Architect graph compiled into generated service code](screen.png)

The SDK deliberately hides numeric IDs. Services, streams, connectors and endpoints
reference Python objects, while the serializer emits the symbolic YAML references
expected by `servicegen`.

The typed Python project is the editable source of truth. The visual designer and
canonical YAML are projections and interchange formats. A validated Project can be sent to
the asynchronous generation backend to download complete target-language projects.

The bundled MCP server also exposes `designer_view`. Codex can open the exact exported
revision as a read-only graph, either as an MCP Apps embedded resource or through a
short-lived loopback URL when the host does not support embedded UI. The hosted frontend
assets are versioned; project YAML remains local and is supplied by the MCP response.

`inspect_pipeline(pipeline="intake", service="orders")` returns the declared
execution flow, business function descriptions, branches, error paths, SubStream
calls and endpoint contracts. It reads the exported architecture without executing
project code or inspecting implementation files. `designer_view` accepts the same
selectors and the four graph display options. Set `svg_viewer=True` and open its
local fallback URL to render the selected graph and open the SVG viewer. The SVG
is transferred in the browser's URL fragment; oversized files can still be exported.
`activity_diagram(pipeline="intake", service="orders")` opens an activity diagram
with vertical service lanes, UML-style actions, guards, decisions and merge/split/join
symbols, with optional error paths and declared calls. Open its `ui.fallbackUrl`.

`task_context(task="spec/orderservice/order/task-order.ProcessOrderItems.md")`
reads the actual generated task, current implementation/test/type files, every
model binding, pipeline flow, rule obligations and relevant canonical examples.
Rules are listed by ID and title; `servicegen://rules/SA-GRAPH-002` has the full text of one.
`find_canonical_examples(language="go", operator="Query", connector="PostgreSQL", operation="Rows")`
returns actual SDK examples, typed model, handler, tests and provenance. Call with
only the language for available coverage. Select a streaming gRPC example with
`find_canonical_examples(language="rust", operator="Sink", connector="gRPC", feature="grpc-bidirectional-streaming")`.

The [canonical example coverage matrix](docs/canonical-example-coverage.md) records model, implementation and test-source coverage for every target.
Export a target-specific typed fixture with `scripts/export_example_model.py`,
for example `.venv/bin/python scripts/export_example_model.py grpc-streaming rust -o /tmp/measurement.yaml`.
Generate the exported model with Service Architect and follow the fixture's README for its Docker acceptance.

For offline model adaptation, `make training-dataset` exports chat-format JSONL
from the same canonical catalogue. Both the implementation and typed Python DSL
records are derived from existing source files. See [training dataset](docs/training-dataset.md).

Before selecting a runtime adapter, Codex can call `refresh_capabilities` to cache the
public ServiceGen capability matrix at `.service-architect/capabilities.json`. The
cache contains no credentials. Passive MCP resources expose the complete matrix or one
language, and `doctor` checks the manifest targets against the exact generator revision.

The VS Code, JetBrains, and Codex plugins all render the same versioned
`EmbeddedDesigner` bundle. `sa-dsl ide-snapshot` supplies its immutable canonical
snapshot, and `sa-dsl ide-locate` maps selected node/link keys back to Python; no
source positions are added to YAML. Build the Designer bundle, then package the same
compiled assets in both IDE plugins with `python3 sa-python-dsl/scripts/sync_ide_assets.py`
from the workspace root. There is no separate IDE graph implementation.

Both IDE plugins also highlight nodes from the current Python DSL/business-code
caret without moving the graph. **Show in Graph** explicitly focuses a node and
offers a chooser for shared functions. See [IDE source navigation](docs/ide-source-navigation.md)
for factory instances, snapshot freshness and supported language-provider matching.

The IDE command `ide-materialize` evaluates the current Python DSL, exports canonical
YAML in a temporary directory, and imports it into `python-dsl/model/` for Git review.
It never replaces the authoring source. Repeated runs update only previously generated,
unchanged files and stop if the user edited one. `ide-generate --output-dir
dist/generated-project` invokes the existing ServiceGen archive and merge contracts
against the chosen directory. Both IDE plugins expose these commands in their UI.

## Explore the product

| Resource | Description |
| --- | --- |
| [Open Service Architect](https://www.gorundebug.com) | Design and inspect the executable service graph. |
| [Service Architect Help](https://www.gorundebug.com/help) | Product documentation for the graph, types, connectors, generation, runtimes, and lifecycle. |
| [Python DSL Help](https://www.gorundebug.com/help/python-dsl) | Python API guide, typed factories, YAML conversion, authentication, and code generation. |
| [Process Order example](examples/processorder/README.md) | Four-service Python topology with HTTP, gRPC, Kafka, Cron, and Temporal. |
| [Demo video](https://www.youtube.com/watch?v=fNv2Jz8lHiw) | Watch Service Architect model and generate the example system. |
| [ServiceGen](https://github.com/gorundebug/servicegen) | Shared validator and multi-language project generator. |
| [ServiceLib for Go](https://github.com/gorundebug/servicelib) | Go runtime used by generated services. |

## Generated runtime examples

The same product topology is generated for multiple target runtimes:

| Target | Generated project |
| --- | --- |
| Go | [gorundebug/goexample](https://github.com/gorundebug/goexample) |
| C++ userver | [gorundebug/cppexample](https://github.com/gorundebug/cppexample) |
| C++ Coro (epoll/io_uring) | [gorundebug/cppcoroexample](https://github.com/gorundebug/cppcoroexample) |
| Python | [gorundebug/pyexample](https://github.com/gorundebug/pyexample) |
| Rust | [gorundebug/rustexample](https://github.com/gorundebug/rustexample) |
| TypeScript | [gorundebug/tsexample](https://github.com/gorundebug/tsexample) |

Related runtime libraries:

- [Go ServiceLib](https://github.com/gorundebug/servicelib)
- [C++ userver ServiceLib](https://github.com/gorundebug/cppservicelib)
- [C++ Coro ServiceLib](https://github.com/gorundebug/cppcoroservicelib)
- [Python ServiceLib](https://github.com/gorundebug/pyservicelib)
- [Rust ServiceLib](https://github.com/gorundebug/rustservicelib)
- [TypeScript ServiceLib](https://github.com/gorundebug/tsservicelib)

## Install for development

```bash
python -m venv .venv
. .venv/bin/activate
pip install -e .
```

## Build YAML

A source file must expose either a `project` object or a `build()` function returning
a `Project`.

```bash
sa-dsl check examples/processorder/main.py
sa-dsl build examples/processorder/main.py --output architecture.yaml
```

Use standard output when the result should be piped to another command:

```bash
sa-dsl build examples/processorder/main.py
```

## Generate project code

An agent signs you in through the browser: `begin_sign_in` returns a link and a code, you
approve on gorundebug.com, and `complete_sign_in` stores a 90-day key in
`~/.config/service-architect/credentials.json`, readable only by you. The key never passes
through the chat, is sent only to the service that issued it, and can be revoked on the API
keys page. `verify_generation_access` checks the current key without generating.

For CI, or to manage the key yourself, create one at
[gorundebug.com/api-keys](https://www.gorundebug.com/api-keys?auth=signin) and put it in the
local, git-ignored `.env` file. It takes precedence over browser sign-in:

```dotenv
SERVICE_ARCHITECT_API_KEY=sa_live_<key-id>_<secret>
SERVICE_ARCHITECT_API_URL=https://z06e41vwnl.execute-api.us-east-1.amazonaws.com/prod
```

Generation is the one operation that is not local: authoring, validation, canonical
export, implementation and `architecture-check` need no account. Without a key,
`generate_project` and `preview_generation` report `SA_AUTH_REQUIRED` before the model is
evaluated; an invalid, expired or revoked key is reported with the same code. `doctor` checks
only that credentials are configured.

The client submits an asynchronous generation job, polls its owned status, requests a
five-minute download URL, validates the ZIP, and never sends the API key to the presigned
S3 URL:

```python
from processorder import project

archive = project.generate_code()
archive.save(archive.filename)
```

The API-key default is the production asynchronous API. Set
`SERVICE_ARCHITECT_API_URL` or pass `base_url` to select beta or another environment.
A successful call returns `GeneratedProjectArchive`; HTTP, job, timeout and ZIP errors
raise `CodeGenerationError`, which exposes `status_code` and `details`. Existing
`SERVICE_ARCHITECT_ID_TOKEN` or username/password settings remain available only as a
legacy synchronous fallback.

Reuse a configured client when generating more than one project:

```python
from sa_dsl import ServiceArchitectClient

client = ServiceArchitectClient.from_env()
archive = client.generate_code(project)
```

The designer-compatible YAML-to-API conversion is also public:

```python
from sa_dsl import yaml_to_api_document

payload = yaml_to_api_document("architecture.yaml")
```

`examples/processorder/main.py` is the entry point for the modular Python representation of the canonical
`servicegen/cmd/codegenerator/examples/example.yaml` graph from the framework repository.

## Authoring model

```python
from sa_dsl import ConnectorType, DataConnectorImplementation, DataType, Golang, HTTPMethodType, Project, ServiceModule, StreamType

project = Project("Orders")
order = project.type("Order", DataType.CUSTOM)

service = project.service(
    "Order Service",
    language=Golang(version="1.25.4"),
    module=ServiceModule(path="github.com/example/orders/orderservice"),
)

http = project.connector(
    "Order API",
    ConnectorType.HTTP,
    go_implementation="net/http",
)
create_order = http.endpoint(
    "Create Order",
    function_name="CreateOrder",
    function_package="endpoint",
    http_method_type=HTTPMethodType.POST,
    path="/v1/orders",
)

incoming = service.stream(
    "Create Order Input",
    StreamType.INPUT,
    endpoint=create_order,
    value_type=order,
)
service.stream(
    "Validate Order",
    StreamType.PROCESS,
    source=incoming,
    function_name="ValidateOrder",
    function_package="orders",
    value_type=order,
)
```

Declare streams first, then describe long graph paths without repetitive source assignments:

```python
incoming >> validate_order >> enrich_order >> publish_order
merge_results << http_result << kafka_result << processing_error
```

`source >> consumer` sets the primary `source`. `consumer << source` appends an
additional entry to `sources`, which is used by Merge, Join and MultiJoin operators.

Python keyword arguments use `snake_case`; YAML properties are emitted as
`camelCase`. This applies to both first-class and newly introduced properties, so a
new graph property can be used before the SDK adds a dedicated convenience method:

```python
connector = project.connector(
    "Kafka",
    ConnectorType.KAFKA,
    brokers="redpanda:9092",
    connections_count=4,
    go_implementation=DataConnectorImplementation.IBM_SARAMA,
)
```

Graph keys are derived with the same lower-camel-case algorithm as the designer's
`toYaml()` and are not part of the public constructors:

```python
# YAML key is temporalWorkflowSchedule; no explicit key is needed.
temporal.endpoint("Temporal Workflow Schedule", function_name="TemporalWorkflowSchedule")
```

References to declared modules are objects rather than repeated strings:

```python
model = project.module(
    "model",
    module_path="github.com/example/orders/model",
    golang_version="1.25.4",
)
order = project.type("Order", DataType.CUSTOM, public_type=True, module=model)
```

## Cron and Temporal schedules

A local Cron endpoint supports a calendar expression or a fixed interval:

```python
from sa_dsl import CronSchedule, Function, IntervalSchedule, LOCAL_MODULE

cron = project.cron_connector("Maintenance")
cron.schedule(
    "Weekday Trigger",
    trigger=CronSchedule(expression="0 9 * * 1-5"),
    function=Function("WeekdayTrigger", module=LOCAL_MODULE),
)
cron.schedule(
    "Pending Sweep",
    trigger=IntervalSchedule(milliseconds=100),
    function=Function("StartPendingSweep", module=LOCAL_MODULE),
)
```

Calendar expressions have five fields, without seconds. Intervals use canonical
integer milliseconds from 10 through 86400000 and serialize as `@every Nms`.
Both use UTC and explicit overlap/missed-run policies. An interval is local,
not a Temporal schedule: restarting establishes a new anchor rather than durable
replay. Each replica schedules independently, so makers must inject only its
owned state. Connect the business completion back to the scheduled Input when
overlap must include downstream work. See the
[local interval example](examples/local-interval/project.py) and the MCP resource
`servicegen://semantics/local-scheduling`. Matching generator and SDK versions
are required; this is not a claim about older published packages.

Most Temporal endpoints are called on demand through a Temporal Sink. Both schedule
fields should be empty in that case:

```python
temporal.endpoint(
    "Process Activity",
    function_name="ProcessActivityEndpoint",
    temporal_execution_type=TemporalExecutionType.ACTIVITY,
    task_queue="activities",
    schedule="",
    schedule_id="",
)
```

A scheduled Temporal endpoint requires both the cron expression and a permanent,
user-chosen Schedule ID within the Temporal namespace:

```python
temporal.endpoint(
    "Daily Workflow",
    function_name="DailyWorkflowEndpoint",
    temporal_execution_type=TemporalExecutionType.WORKFLOW,
    task_queue="workflows",
    schedule="0 9 * * 1-5",
    schedule_id="daily-workflow-schedule",
    timezone="UTC",
)
```

The Python validator is ported from ServiceGen's `ValidateStreamApp`. It reports the same
stable `SG_*` diagnostic families for schema, semantic and capability failures across
settings, modules, types, pools, services, connectors, endpoints, streams and links.
ServiceGen remains authoritative; when its validation contract changes, this port must be
synchronized with `servicegen/internal/codegenerator/validation.go`.

## Generator capability discovery

Capability discovery is separate from code generation and does not require an API key:

```text
refresh_capabilities
servicegen://workspace/current/capabilities
servicegen://capabilities/GoLang
```

The cached document identifies `schemaVersion`, `servicegenVersion`, `apiRevision`, and
the content-addressed matrix `revision`. It declares supported languages, connector
implementations, endpoint kinds, streams, call semantics, and runtime feature constraints.
Treat it as generated compatibility metadata: refresh it when the backend changes, never
hand-edit it, and use `doctor` before generation. It may be committed when a project wants
to lock review and CI to a known ServiceGen capability revision.

## Validation contract and remediation

### Message broker capability discovery

Native broker declarations include NATS Core, JetStream, Apache Pulsar, Redis
Streams and RabbitMQ AMQP 1.0. Choose a service language first and read its current
`servicegen://capabilities/<language>` resource before selecting an implementation.
The generator capability revision is authoritative; there is no blanket promise
that every broker works on every language. In particular, userver support requires
proven integration with its execution model, not just an available C++ SDK.

Use the typed connector/endpoint methods exposed by MCP schema discovery. Resource
creation is opt-in, and secrets belong in runtime environment/Vault settings.
Generated handler tasks describe explicit settlement and native publication
outcomes: completing a graph request does not ACK input, and admission to an async
producer is not a broker confirmation. Preserve transport-specific differences
instead of inventing a generic offset, ACK or exactly-once contract.

### Validation

ServiceGen remains the only authoritative evaluator of graph rules. The Python
package can explicitly cache its versioned diagnostic metadata without sending
credentials:

```text
refresh_validation_contract
servicegen://workspace/current/validation-contract
servicegen://validation/rules/SG_SEMANTIC_TYPE_MISMATCH
```

Every `validate_project` diagnostic includes `validationRuleUri`. When the cache
is present, the result also includes the exact contract revision, condition,
remediation, evaluator, and whether the issue is user-correctable. This lets an
agent repair the owning typed declaration without inventing validation rules.
The cache is generated metadata and must not be hand-edited.

## Explicit links

The ordinary data-flow relationship is expressed by a stream's `source` or `sources`.
Call the semantic method on the source when a persisted edge needs explicit delivery
settings. The graph connection must already exist:

```python
incoming >> processor

incoming.priority_task_pool_call(
    processor,
    pool=workers,
    priority=5,
)
```

Available methods are `function_call()`, `task_pool_call()`,
`priority_task_pool_call()` and `parallel_call()`. Each method exposes only the
arguments supported by that delivery strategy.

## Extension boundary

## Import YAML

Convert an existing Service Architect YAML document into a modular typed Python project:

```bash
sa-dsl import architecture.yaml --output examples/processorder
```

The same conversion is available as a Python function:

```python
from sa_dsl import yaml_to_python_project

entrypoint = yaml_to_python_project(
    "architecture.yaml",
    "examples/processorder",
)
```

The generated project separates project configuration, packages, modules, pools, types,
connectors, endpoints, services and pipelines. Pipeline-local connections are emitted in
pipeline files; persisted links and cross-pipeline connections are emitted in service files.

The importer reconstructs the declarative graph. Python-only control flow, helper functions
and abstractions from a previous Python source cannot be recovered from YAML.
## Service-local SubStream

SubStream exposes a reusable business graph to code in its owning service.
It is supported by Go, Python, TypeScript, Rust, C++/userver and C++/Boost.
Temporal workflows are supported only by Go, Python and TypeScript.

```python
from sa_dsl import Function, Golang, Project, ServiceModule

project = Project("SubStream Example")
service = project.service("Worker", language=Golang(),
                          module=ServiceModule("example.com/substreams/worker"))
text = project.string_type("Text")
pipeline = service.pipeline("lookup")
entry = pipeline.substream("Lookup", value_type=text)
result = pipeline.map("Normalize", source=entry, value_type=text,
                      function=Function("Normalize"))
result >> entry
```

`value_type` describes the argument. `source` (or `result >> entry`) binds the
result producer and determines the result type; the return relation is not a
new invocation or an ordinary execution cycle. Use exactly one body consumer,
with Split inside the body if needed. The result must be reachable in the same
service. The entry has no business function, endpoint or extra error port.

The generated service exposes a typed accessor; business makers can inject a
narrow provider interface, and calls are not drawn as graph links. A collector
returns true when it has enough results; false keeps collecting. No message ID
argument or copy of the graph is needed. Preserve runtime context, use deadlines
for uncertain completion, and retain meaningful business boundaries rather than
translating every code branch into a graph node. A visual component is not a
callable SubStream and is not substituted for one during generation.

### Declare SubStream calls

`calls` says that the business function of a node uses a SubStream:

```python
decide.calls(entry)           # a node with its own function
orders.create.calls(entry)    # the endpoint of an Input, Sink or Query
```

A Transaction is called and declared in the same way.

The generated `Dependencies` type of that function gets a typed field for each
SubStream, named after it. Pass the value in the service wiring: the default
maker does not build a function with dependencies. The declaration is not a
graph link. YAML stores it as `calls` with the keys of the SubStreams, and the
Designer shows it as **Dependencies** and as a separate layer of the graph.

Validation rejects a target that is unknown, is not a SubStream or Transaction, belongs to
another service or closes a cycle of calls. It does not check that the code makes
the call. A SubStream that nothing declares is reported as the warning
`SA_SUBSTREAM_WITHOUT_CALLER`.

Also register the call in the maker, on the environment that maker received:
`env.RegisterSubStreamCall(s.Lookup())` in Go. The running service shows the
registered calls in its status graph and does not start when they form a cycle.
Registrations are not compared with `calls`.

### Call several SubStreams at once

A CallGroup calls a fixed list of SubStreams for each message, waits for all of
them or for one common timeout, and passes the results to its function:

```python
ask = pipeline.call_group("Ask shops", source=request, value_type=offer,
                          call_mode="Parallel", timeout=1500,
                          function=Function("AskShops"))
ask.calls(shop_a, shop_b, shop_c)
ask.requests(shop_b)
```

`call_mode` is `"Parallel"` or `"Sequential"`, and `timeout` is in milliseconds.
Both can also be changed in the service configuration, except that a sequential group
with a `Request` method refuses `Parallel` there: change it in the model.
A SubStream whose argument has the type of the input receives the input itself.
For another type the function has a method that builds the argument; `requests`
asks for such a method when the types are equal. In a sequential group that method
also sees the results of the earlier calls.

With `stop_early=True` the function also has a synchronous completion predicate
(`Done` in Go, `done` elsewhere). It is asked serially after every finished call; when it returns true, running calls are cancelled and the
others are not made. The condition is your code: the first refusal, two answers of
three, a price that is low enough. Without it the group waits for every call.

The function receives the value or the error of every call exactly once. The node
makes and registers the calls, so the maker needs no dependencies for them. A
Transaction cannot be a member, and a Temporal Workflow cannot run the node.

A CallGroup may run in the body of a Transaction. Its SubStreams then share one
connection: SQL runs one statement at a time even in a parallel group. Cancellation of a running statement can abort the transaction. Between calls of a sequential group, early stopping does not cancel a running statement. The transaction caller decides whether to commit or roll back.
CallGroup is supported by Go, Python, TypeScript, Rust, C++/userver and C++/Coro.

## Transactions

A Transaction is called like a SubStream, but its body runs in one database
transaction. Each Statement in the body is one operation of that transaction:

```python
options = database.transaction_endpoint("Save options", isolation_level="Serializable",
                                        function=Function("SaveOptions"))
tx = body.transaction("Save", endpoint=options, value_type=order)
insert = body.statement("Insert", source=tx, value_type=saved, query_operation="Rows",
                        function=Function("Insert"))
insert >> tx
caller.calls(tx)
```

The caller decides: for every result its collector returns Continue, Commit or
Rollback. Lead the error outputs of the Statements to the result too. PostgreSQL
is supported in all six targets. See [the complete example](examples/transactions).

### Native type bindings

Use `bindings={target: NativeTypeBinding(...)}` on a type factory to describe a
native type for a selected template target. See [native type bindings](docs/native-types.md)
for the fields, YAML/Python round trip, and removed language-slot parameters.


### Architecture and implementation guidance for agents

The MCP initialization instructions link to three passive resources, also returned
by `inspect_project` and `describe_architecture_object`:

- `servicegen://authoring/business-modeling`: meaningful stages and independent handler pipelines.
- `servicegen://authoring/implementation-guidelines`: existing SDK mechanisms, typed messages,
  narrow makers, startup/completion, API ownership and generated-path verification.
- `servicegen://authoring/review-checklist`: checks before reporting a model or implementation change complete.

The Codex and Claude Code plugins include `service-architect-implementation` for
work in generated services, alongside the authoring and modeling skills. This
guidance is shared across projects; it contains no application-specific
architecture or execution policy. It does not add DSL fields or automatically
enforce review rules.

Local source changes do not update an already installed plugin or its pinned MCP
revision. A release must publish the tested server commit, update the plugin's
immutable `.mcp.json` source pin and both plugin manifest versions, and verify that
exact revision.
