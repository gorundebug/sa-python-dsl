from __future__ import annotations

import json
from typing import Any, Mapping

from .architecture_guidance import ARCHITECTURE_RULES, GUIDANCE_RESOURCES, IMPLEMENTATION_GUIDE
from .api_catalog import build_connector_capabilities, build_typed_api_catalog
from .architecture_patterns import PATTERN_CATALOG, REVIEW_CHECKLIST
from .change_gates import CHANGE_GATES, STEP_LEAVES, SUBSYSTEM_GATES
from .connector_selection import CONNECTOR_SELECTION
from .endpoint_handlers import ENDPOINT_HANDLERS
from .incremental_adoption import INCREMENTAL_ADOPTION
from .project_surface import PROJECT_SURFACE
from .service_composition import SERVICE_COMPOSITION
from .node_selection import NODE_SELECTION
from .architecture_objects import architecture_object_index, describe_architecture_object
from .query_examples import QUERY_EXAMPLES
from .transaction_guidance import availability, transactions


# Shared by discovery and authoring guidance; capabilities remain authoritative.
BROKER_GUIDANCE = {
    "NATS": "Core NATS pub/sub supports Input and Sink on Go, Python, TypeScript, Rust, C++ userver and C++ Coro. Requires explicit servers and subject; queueGroup is Input-only and Sink subjects cannot contain wildcards. Core itself has no durable storage, ACK or replay; publication acceptance does not confirm consumer processing. SA does not expose request/reply mode. Python official-client headers are scalar: repeated names retain the last value. Its strict TLS profile requires tlsEnabled and a TLS-first server, not ordinary INFO-first TLS. Credentials are runtime-only. Verify deployed generator capabilities before selecting a runtime.",
    "JetStream": "Input and Sink supported on Go, Python, TypeScript, Rust, C++ userver and C++ Coro. Requires servers, subject and streamName; Input requires durableName. SA uses durable pull consumers with explicit ACK, ALL delivery and INSTANT replay; push consumers and arbitrary replay policies are not exposed. createStream/createConsumer default false. Explicit creation uses FILE storage with one replica; configure production replication/retention externally. Existing resources are validated, not destructively reconciled. Done never ACKs; PubAck is not downstream business completion. Python headers retain only the last repeated value; its strict TLS profile requires tlsEnabled and a TLS-first server. Credentials are runtime-only; check target capabilities.",
    "Pulsar": "Input and Sink supported on Go, Python, TypeScript and C++ userver/Coro; Rust is unavailable under the official-client policy. Requires one pulsar:// or pulsar+ssl:// binary server and adminUrl. One persistent://tenant/namespace/topic per endpoint; no wildcard/multi-topic subscription. Shared, Exclusive and Failover supported; KeyShared is not exposed. Individual ACK/NACK only, no cumulative ACK; producer batching is disabled. Done never ACKs, and ACK completion is not a portable broker-confirmed durable receipt. Tenant/namespace must exist with explicit overrides disabling automatic topic/subscription creation. createTopic/createSubscription are independent opt-ins; Earliest/Latest position only applies to creation, never resets an existing cursor. Source receiverQueueSize and Sink publisherMaxInFlight bound different work. Credentials are runtime-only; check selected implementation capabilities.",
    "RedisStreams": "Input and Sink supported on Go, Python, TypeScript and C++ Coro. Standalone Redis 7.2+ only: no Cluster, Sentinel or Redis Pub/Sub profile. Rust has no eligible official client; tested userver integration is excluded because TLS hostname verification fails. Requires one redis:// or rediss:// server, separate redisDatabase and streamKey. Input requires consumerGroup; explicit XACK is independent of Done and does not delete the entry. XAUTOCLAIM may duplicate processing and does not fence prior workers or their ACKs; use idempotent processing. No portable NACK, automatic trimming/TTL/DLQ or exactly-once guarantee. createConsumerGroup and Sink createStream are opt-in; groupStartId only affects a new group. Unknown XADD outcomes are not automatically replayed by SA. Credentials are runtime-only; verify deployed capabilities.",
    "RabbitMQ": "AMQP 1.0 profile only, not AMQP 0-9-1 or RabbitMQ Streams. Go/Python support Input and Sink; TypeScript supports Sink only (publication). TypeScript Input is rejected: the official client 1.0.0 can consume, but replenishes receive credits on arrival rather than settlement and does not await async handlers. Await an upstream release containing https://github.com/coders51/rabbitmq-amqp-js-client/pull/94 or equivalent public settlement-based credit control; integrate consumerCredits and verify reconnect bounds before enabling Input. The PR is open as of 2026-11-18; do not assume its proposed initialCredits option is already available. No Rust or C++ adapter for this profile under the official-client policy. Requires explicit amqp(s) servers and separate virtualHost. Input consumes queueName; Sink targets a queue or exchange/routingKey. createQueue/createExchange/createBinding default false; queueType is quorum/classic, exchangeType direct/topic/fanout. Explicit accepted/released/rejected settlement is separate from Done; publication confirmation is not business completion. consumerCredits is Input-only on supported runtimes; publisherMaxInFlight bounds Sink admission. TypeScript supports only default vhost / and TLS names matching URL hostnames, with Node timer bounds. Credentials are runtime-only; inspect target capabilities."
}


RESOURCE_CATALOG: Mapping[str, Mapping[str, dict[str, Any]]] = {
    "semantics": {
        "visual-components": {
            "purpose": "Name repeated connected graph fragments with the same stream types, functions, data contracts and connection semantics.",
            "runtimeEffect": "None. Components are editor metadata, not runtime operators, services, modules or deployment units.",
            "apiResources": [
                "servicegen://authoring/typed-api-Service-component",
                "servicegen://authoring/typed-api-Service-pipeline",
                "servicegen://authoring/typed-api-Component-fragment",
            ],
            "rules": [
                "Create a Component through its owning service, then add concrete repetitions with component.fragment(*streams).",
                "Create pipelines and their streams independently before registering fragments. Components never instantiate runtime logic.",
                "A component identifies repeated connected subgraphs, not a collection of whole pipelines. All members belong to one service.",
                "Concrete fragments must not overlap or nest. Different fragments can exist in the same pipeline.",
                "Component keys follow their names. Do not introduce component_instance, occurrence IDs or per-entry metrics labels.",
                "Do not change stream connections, endpoints, message types or call semantics merely to group the diagram.",
                "Preserve versioned service appearance.components metadata through editor interchange.",
                "Exclude component metadata from code-generation requests; preserve it in the source workspace.",
                "Collapsed/expanded is local view state, not persisted architecture and not Python source.",
                "Components do not allow persisted links across services; cross-service communication still uses transports.",
            ],
            "example": "pricing = service.component('Pricing')\npricing.fragment(create_load, create_price)\npricing.fragment(update_load, update_price)",
        },
        "overview": {
            "sourceOfTruth": "typed Python for Python-authored workspaces; canonical YAML is generated IR",
            "modelingGuide": GUIDANCE_RESOURCES["modeling"],
            "implementationGuide": GUIDANCE_RESOURCES["implementation"],
            "rules": [
                "Model meaningful business stages and process-level execution boundaries, not source-code AST or every condition and call.",
                "Use concrete typed factories and object references.",
                "Validate and review semantic changes before export or generation.",
                "Preview generation before applying the immutable archive.",
                "Generated and overwrite-listed files are managed; business files are preserved.",
            ],
        },
        "operators": {
            "operators": [
                "Input", "SubStream", "Map", "Convert", "Filter", "FlatMap", "FlatMapIterable", "KeyBy",
                "Join", "MultiJoin", "Merge", "Split", "Case", "When", "Process",
                "Delay", "CycleLink", "Sink", "Query", "Error", "Transaction", "Statement", "CallGroup",
            ],
            "keyed": {
                "KeyBy": "produces a keyed value",
                "Join": "one primary and one additional keyed source",
                "MultiJoin": "one primary and one or more additional keyed sources",
            },
        },
        "query": {
            "purpose": "Execute a request-driven PostgreSQL or S3 operation as a meaningful graph stage.",
            "api": "pipeline.query(name, endpoint=endpoint, value_type=result_type, source=request_stream)",
            "selection": "Connector type selects the native library; query_operation on the endpoint selects the operation. Query is independent from Sink.",
            "operations": {
                "PostgreSQL": ["Rows", "Execute"],
                "S3": ["GetObject", "HeadObject", "ListObjects", "PutObject", "DeleteObject"],
            },
            "handlersResource": "servicegen://authoring/endpoint-handlers",
            "transactions": transactions(),
            "libraries": {
                "GoLang": "PostgreSQLBun", "TypeScript": "PostgreSQLKysely",
                "Python": "PostgreSQLSQLAlchemy", "Rust": "PostgreSQLSQLx",
                "CppUserver": "PostgreSQLUserver", "CppCoro": "PostgreSQLLibpq",
            },
            "nativeCapabilities": "Inspect connector features.queryCodeBuilder, features.queryStreamingBody and features.queryListObjectsV2 in the selected generator capabilities. These describe native profile extensions, not new Query operations or ports. Missing features in an older capability document mean unknown, not supported.",
            "s3": "Use S3Userver for C++/userver and S3AWS for other target languages; do not patch userver.",
            "tls": {
                "PostgreSQL": "Use the native connection configuration with certificate and hostname verification. Go/pgx, pg, SQLx and libpq accept sslmode=verify-full with sslrootcert. SQLAlchemy/asyncpg uses ssl=verify-full and PGSSLROOTCERT instead of passing libpq-only URL keywords. Custom native TLS configuration belongs in an infrastructure maker.",
                "S3": {
                    "GoLang": "AWS_CA_BUNDLE",
                    "Python": "AWS_CA_BUNDLE",
                    "TypeScript": "NODE_EXTRA_CA_CERTS, set before starting Node",
                    "Rust": "SSL_CERT_FILE, set before starting the service",
                    "CppCoro": "System CA bundle; AWS_CA_BUNDLE did not configure the pinned native client",
                    "CppUserver": "System CA bundle used by the native HTTP client",
                },
                "deployment": "CA paths refer to files inside the service container. Mount public trust bundles read-only through Compose or Helm extraVolumes/extraVolumeMounts; keep DSNs, credentials and private client keys in the existing Vault/Secret path. Preserve other required system roots. Do not disable TLS verification.",
            },
            "infrastructure": [
                "Create shared database pools and S3 clients through the generated service infrastructure makers during service initialization, like gRPC clients. Endpoints reuse these resources; do not create a client per request or add client construction to main.",
                "Use the custom maker hook to configure the native library. The service or native framework component owns shutdown; borrowed cursors and response bodies belong to an individual request.",
                "Go PostgreSQLBun uses Bun with pgx through database/sql for native request cancellation. A custom pool maker must preserve cancellation and deadline propagation.",
                "A custom S3 client must preserve the no-automatic-replay contract. Do not re-enable native retries for writes or partially emitted results without an explicit application policy.",
            ],
            "backendLimits": [
                "S3Userver supports virtual-host addressing only; forcePathStyle=true is rejected. Its address must be an HTTP(S) host with optional port, without credentials, paths, query, fragment or IPv6 literal.",
                "The standard S3Userver maker uses connector-specific access/secret key environment settings. AWS default credential chain, IAM role discovery, temporary session tokens and automatic credential refresh are not provided; credential lifetime belongs to the supplied maker/provider.",
                "C++/userver PostgreSQL has no independent native connection timeout setting: its connection timeout derives from command control with a two-second minimum. connectTimeoutMs is unsupported and rejected by this profile. operationTimeoutMs bounds the joined Query task, not initial component construction.",
                "C++/userver requires a nonempty bucket in resolved endpoint runtime configuration; its native client is bucket-bound. The Python model may omit it when supplied by runtime overrides.",
                "C++/userver S3 GetObject returns a complete object in memory and PutObject accepts a complete body. This is supported, not a byte-streaming guarantee; bound object size at the application boundary.",
                "C++ Coro S3 uses native AWS outcomes; the default client may buffer the whole GetObject body. Query does not promise a constant-memory byte stream. Concurrent requests multiply native body memory; choose object sizes and concurrency accordingly.",
                "C++/userver ListObjects uses native v1 marker pagination, not AWS ListObjectsV2 continuation tokens. Do not transfer pagination tokens across connector implementations.",
                "fetch_size controls native PostgreSQL row batching where supported; it is not a result limit, completion signal, concurrency limit or a universal S3 page-size setting. Configure S3 listing in the native request builder.",
                "PostgreSQLUserver fetch_size must fit the native uint32 range: 1..4294967295. This representational maximum is not a recommended batch size.",
                "Query does not create or migrate a database schema automatically. Schema ownership and initialization must be explicit.",
            ],
            "lifecycle": [
                "Each request emits zero, one or many ordinary typed results. An empty successful operation emits zero results, not an empty or sentinel result.",
                "BeginRequest creates per-request HandlerState. The coordinated StreamContext contract supplies framework stream/configuration, logger and ordinary result/error collectors directly in every lifecycle callback, native builder and result mapper. Application state must not retain framework context just to bridge callbacks. Check the selected SDK version before using exact signatures.",
                "There is no separate completion port, automatic completion event, sentinel row or hidden Done stream. The user may emit completion from EndRequest through out.",
                "A callable SubStream awaiting a result is not completed automatically by a Query that emits no values or only routes an error. Define an explicit application reply/completion contract or a caller deadline; an Error branch alone is not a reply.",
                "Release native cursors/response bodies before EndRequest. EndRequest is not a barrier for asynchronously scheduled downstream work.",
                "Query uses the existing graph delivery policy without a second result queue. Synchronous consumers delay mapping; queued links follow their configured buffering and overload policy. Do not infer bounded total memory from sequential row/page mapping alone.",
                "Use the supplied request context for cancellation and deadlines. Do not replay partially emitted results or writes with unknown outcomes automatically.",
                "The ordinary error/cancellation lifecycle does not promise recovery from Go/Rust panics, process termination or a failure in EndRequest itself. Downstream business errors use downstream Error streams; do not relabel them as database or S3 errors.",
            ],
            "authoring": [
                "Use the native library to build parameterized queries in code, or set optional sql_file on a PostgreSQL endpoint. Do not interpolate values into SQL.",
                "The endpoint function owns request construction and native row/result mapping. Its Query value_type describes emitted results, not incoming requests.",
                "Rust Query handlers borrow servicelib::dataquery::StreamContext, as generated in their endpoint traits. This delegates delivery to the ordinary graph collector without adding a queue or completion channel; do not retain the borrowed context beyond EndRequest.",
                "Keep DSNs and credentials in runtime environment/secrets. A shared endpoint contract may be referenced by separate pipeline nodes with matching request/result types.",
                "Model meaningful storage interactions, not every SQL expression or native client method as a graph node.",
            ],
            "availability": "Authoring API is implemented; cross-language runtime acceptance is still in progress. Inspect selected generator capabilities and runtime versions. Do not infer successful compilation/execution from the catalog alone.",
            "apiResources": [
                "servicegen://authoring/typed-api-Pipeline-query",
                "servicegen://authoring/typed-api-PostgreSQLConnector-endpoint",
                "servicegen://authoring/typed-api-S3Connector-endpoint",
            ],
        },
        "substreams": {
            "purpose": "Declare a small service-local graph callable from business code without a transport endpoint.",
            "adoptionResource": "servicegen://semantics/incremental-adoption",
            "adoption": "This is also the mechanism for moving an existing application onto the framework one process at a time: it is the only graph entry without a transport, and its accessor exists whether or not the calling code is in the graph.",
            "language": "Go, Python, TypeScript, Rust, C++/userver and C++/Coro; requires matching runtime and generator versions.",
            "languages": ["GoLang", "Python", "TypeScript", "Rust", "CppCoro", "CppUserver"],
            "workflowLanguages": ["GoLang", "Python", "TypeScript"],
            "api": "pipeline.substream(name, value_type=argument_type)",
            "rules": [
                "Connect the body through ordinary operators and bind its result producer with result >> entry.",
                "Keep each callable body in its own named pipeline, with fresh nodes; reuse business functions or factories rather than handler nodes.",
                "The body must not reply directly to a transport Input or enter another SubStream or Transaction. Return only through its own entry; the caller completes its transport request. This includes Error branches and Split outputs, but does not forbid modeled Sink operations inside the body.",
                "The entry value_type describes the input argument; the result type comes from its result source.",
                "A substream belongs to one service. It is not a connector, a visual component, or a copy of the graph per call.",
                "Expose named typed service accessors; business functions can declare their own narrow dependency interfaces next to custom makers.",
                "Declare the call on the caller: caller.calls(entry) on a node with a business function, or endpoint.calls(entry) for an endpoint handler. It is a dependency, not dataflow, so do not use >> for it.",
                "A CallGroup is an exception: its operator makes and registers the calls declared with group.calls(...), so its function gets no dependency fields and its maker registers nothing. See callGroup below.",
                "The declaration adds a typed field to the caller's Dependencies in a newly generated function file; the field has the entry's name. An existing function file is yours and is not changed: add the field there yourself. Fill the field in your maker closure from the typed service accessor.",
                "In that maker also register the call on the environment it received: env.RegisterSubStreamCall(s.Lookup()) in Go, registerSubStreamCall in TypeScript and C++, register_substream_call in Python and Rust. The status graph of the running service shows registered calls, and startup rejects a duplicate, a SubStream that is not in the graph and a cycle. Registrations are not compared with calls in the model.",
                "Makers run before the streams of the graph exist. Capture and register the accessor there, but do not invoke it until the service processes messages. The order in which streams are created does not matter for a call.",
                "Validation follows declared calls only: the target must be a SubStream or Transaction of the same service, and calls must not form a cycle. Warnings name an entry without a declared caller and a caller that needs the same pool as the body it waits for.",
                "A declaration does not prove that the code makes the call, and an undeclared call still works. It is only invisible to these checks and to the diagram.",
                "Do not use a string-based runtime registry to find an entry.",
                "Use the owning language's typed Consume/consume method and collector interface or function adapter. The collector returns a boolean: false keeps receiving, true completes this call; context cancellation also ends the wait. Await asynchronous language APIs.",
                "In Go, Consume(ctx, value, collector) accepts SubStreamCollector[R] with Out(context.Context, R) bool; SubStreamCollectorFunc[R] adapts a function. Python carries the caller context through ContextVars rather than an explicit ctx argument.",
                "The existing source is the result producer. Do not add a ResultStream operator or a SubStream error output.",
                "Late results are discarded. Completion does not wait for, cancel, or roll back the entire graph.",
                "Existing operators, Join keys and storage, pools, and transports are reused unchanged. SubStream adds no automatic Join isolation.",
                "Use a cancellable context or deadline when completion is not guaranteed; callbacks for one call are serialized.",
                "Link call semantics determine scheduling. Consume does not automatically choose a worker pool or spawn a goroutine.",
                "Business error branches stay inside the declared graph contract; do not treat every handled error as an invocation failure.",
                "Do not extract every helper into a substream: preserve meaningful business-stage boundaries.",
            ],
            "callGroup": {
                "use": "One message needs the results of several SubStreams. The CallGroup node makes the calls, so the function does not launch tasks, manage SubStream collectors or register the calls in its maker.",
                "languages": ["GoLang", "Python", "TypeScript", "Rust", "CppUserver", "CppCoro"],
                "api": "group = pipeline.call_group(name, source=..., value_type=result_type, call_mode='Parallel' or 'Sequential', timeout=milliseconds, function=Function(...), stop_early=False); group.calls(first, second)",
                "arguments": "An entry with the argument type of the group's input receives the input itself. For another type the function has a <Entry>Request method that builds the argument; group.requests(entry) asks for such a method when the types are equal.",
                "sequential": "Calls run in the order of calls(). A Request method also receives the results of the calls already made.",
                "stopEarly": "Optional. With stop_early=True the function has a synchronous completion predicate (Done in Go, done elsewhere), asked serially after every finished call; true cancels the running calls and drops the ones not yet made, then Results runs as usual. Use it when one refusal decides the answer, or some of the results are enough. The condition is business code: the model has no kinds of stopping. Check the result status (OK() in Go, ok() elsewhere) before reading a value, because the other calls may not have finished. A cancelled call may already have had an effect.",
                "configuration": "callMode and timeout can be changed in the service configuration without generation. A Sequential group with a Request method refuses Parallel there: change the model and generate. stopEarly can be switched off there, and on only when the function was generated with Done.",
                "function": "The generated companion of the function declares its typed Results and call bindings. Its results handler runs exactly once, with the value or error of every call and the original caller context. In Go the companion is <function>.generated.go; other languages use their own generated module or header.",
                "errors": "A call error identifies a deadline, caller cancellation, a call not started (including while building its argument), early stopping or a request/call failure. Go uses runtime.ErrCallNotStarted and runtime.ErrCallGroupStopped; other SDKs use their native typed errors and causes. A business failure of a SubStream is part of its result value. A failed call does not stop the others by itself.",
                "insideTransaction": "A CallGroup may run in the body of a Transaction: its SubStreams use the open connection. Statements still run one after another on it, so Parallel does not speed up SQL; choose Sequential for a fixed order of writes and locks. Done is safe between Sequential calls, but a timeout or Done that cancels a running Statement may abort the transaction according to the connector contract; handle the failure explicitly. Done undoes nothing: lead a refusal to a result for which the caller returns Rollback. External calls in the group keep the transaction open meanwhile.",
                "transactionAsCall": "A Transaction cannot be a member, because its caller must decide to commit. Call it from a Process inside a SubStream and put that SubStream into the group. Such transactions are separate: one may commit while another rolls back.",
                "example": "servicegen://patterns/call-group",
                "limits": ["Only SubStreams of the same service, not Transactions.", "The first result of a SubStream completes its call.", "The timeout covers the whole group and cancels its context. Synchronous work already started must return before Results runs; it must observe cancellation.", "Not allowed in a Temporal Workflow."],
            },
        },
        "transports": {
            "selectionResource": "servicegen://semantics/connector-selection",
            "handlersResource": "servicegen://authoring/endpoint-handlers",
            "rule": "These are profiles, not a selection procedure. For the choice between connectors, how many to declare, and when Custom is permitted, read servicegen://semantics/connector-selection.",
            "connectors": ["HTTP", "gRPC", "Kafka", "Custom", "Cron", "Temporal", "NATS", "JetStream", "RabbitMQ", "RedisStreams", "Pulsar"],
            "brokerProfiles": BROKER_GUIDANCE,
            "capabilitiesResource": "servicegen://workspace/current/capabilities",
            "temporalEndpoints": ["Activity", "Workflow"],
            "schedule": "Local Cron accepts CronSchedule with five fields or IntervalSchedule in integer milliseconds; Temporal requires a five-field expression and a stable schedule ID, not a local interval.",
            "scheduleResource": "servicegen://semantics/local-scheduling",
        },
        "local-scheduling": {
            "purpose": "Run a bounded local maintenance stage through a Cron Input, without an application-owned polling loop.",
            "apiResources": ["servicegen://authoring/typed-api-Project-cron_connector", "servicegen://authoring/typed-api-CronConnector-schedule"],
            "example": "connector.schedule('Pending sweep', trigger=IntervalSchedule(milliseconds=100), function=Function('StartPendingSweep', module=LOCAL_MODULE))",
            "interval": {
                "constructor": "IntervalSchedule",
                "fields": {
                    "milliseconds": {"type": "int", "required": True, "minimum": 10, "maximum": 86400000, "description": "Fixed local cadence in whole milliseconds; bool is not accepted."},
                    "overlap_policy": {"type": "ScheduleOverlapPolicy", "default": "Skip", "values": ["Skip", "Allow"]},
                    "missed_run_policy": {"type": "ScheduleMissedRunPolicy", "default": "Skip", "values": ["Skip", "FireOnce"]},
                },
                "timezone": "UTC",
                "wireFormat": "@every Nms",
            },
            "rules": [
                "Use CronSchedule(expression='*/5 * * * *') for a calendar schedule; use IntervalSchedule(milliseconds=100) for subsecond local maintenance.",
                "An interval is local-only. TemporalSchedule requires its own five-field expression and stable ID.",
                "First occurrence is one interval after a process-local millisecond anchor; later slots do not drift with business completion.",
                "Skip discards a coalesced backlog; FireOnce emits its latest slot. Neither replays every missed occurrence.",
                "A restart establishes a new anchor, not durable catch-up. Replicas schedule independently; inject narrow domain ownership through makers.",
                "Connect the completed business stage back to the scheduled Input when overlap must cover asynchronous downstream work.",
                "Keep one meaningful bounded maintenance stage, not a graph of timer internals or per-record conditions.",
                "Use matching DSL, generator and SDK versions; this extension is not a claim about already published packages.",
            ],
        },
        "call-semantics": {
            "values": {
                "Inherited": {
                    "meaning": "Use the owning service default call semantics.",
                    "api": "ordinary graph connection, or source.ordered_call(target, order=1)",
                    "requires": [],
                },
                "FunctionCall": {
                    "meaning": "Invoke the downstream stream directly. Outgoing Split links may specify order.",
                    "api": "source.function_call(target, order=None)",
                    "requires": [],
                    "optional": ["order"],
                    "doesNotMean": ["worker queue", "collection fan-out"],
                },
                "TaskPool": {
                    "meaning": "Enqueue the downstream invocation in a named FIFO worker pool.",
                    "api": "source.task_pool_call(target, pool=pool, order=None)",
                    "requires": ["pool"],
                    "doesNotMean": ["priority ordering", "collection fan-out"],
                },
                "PriorityTaskPool": {
                    "meaning": "Enqueue the downstream invocation in a named priority worker pool; larger priorities run first.",
                    "api": "source.priority_task_pool_call(target, pool=pool, priority=priority, order=None)",
                    "requires": ["pool", "priority"],
                    "priorityRange": [0, 255],
                    "doesNotMean": ["collection fan-out", "independent parallel branch"],
                },
                "ParallelCall": {
                    "meaning": "Dispatch every incoming message using runtime parallel-call semantics without a pool.",
                    "api": "source.parallel_call(target, order=None)",
                    "requires": [],
                    "doesNotMean": ["iterable expansion", "new graph branch", "worker-pool selection"],
                },
            },
            "selectionRules": [
                "Choose graph topology before invocation semantics.",
                "Do not infer a method from the word parallel alone.",
                "Declare the graph edge before calling a typed call-semantics method.",
                "Omit a link override when it equals the service default call semantics and no Split dispatch order is specified.",
                "Split links may specify a unique positive order. Ordered branches dispatch first in increasing order; unordered branches retain declaration order. The order of completion of independently scheduled branches is unspecified.",
                "Declare the specialized link where the graph connection is added.",
                "A persisted Link must correspond to a real stream connection.",
            ],
        },
        "intent-model": {
            "requiredAxes": [
                "trigger",
                "cardinality",
                "ordering",
                "completion",
                "execution",
                "durability",
                "correlation",
                "failure",
                "schedule",
            ],
            "ambiguityRule": "Ask one focused question when a missing answer changes graph shape; otherwise state the assumption.",
            "proof": ["validate_project", "preview_architecture_diff"],
        },
        "fan-out": {
            "intent": "Expand iterable or callback-produced items, optionally broadcast each item, process them, and optionally aggregate keyed results.",
            "shape": ["FlatMapIterable or FlatMap", "Optional KeyBy", "Optional Split broadcast", "Worker stream", "Error decision", "Optional Join or MultiJoin"],
            "rules": [
                "FlatMapIterable expands an iterable without a Function; FlatMap uses a Function to emit zero or more values.",
                "Split broadcasts each existing message and does not expand an iterable.",
                "ParallelCall and PriorityTaskPool do not expand an iterable.",
                "Choose correlation before Join or MultiJoin.",
                "All expanded messages keep the stream ID of the request. The caller still gets one answer: join the parts or count them in the result callback, see requestIdentity in servicegen://authoring/endpoint-handlers.",
                "Expanded messages sent to one Temporal Sink need different message IDs, otherwise only the first one starts an execution.",
                "Model fan-out topology separately from worker-edge call semantics.",
            ],
        },
        "conditional-routing": {
            "operator": "Case When",
            "rules": [
                "Use for conditionally selected branches, not unconditional fan-out.",
                "Define unmatched or default behavior.",
                "Keep branch result types compatible with their consumers.",
            ],
        },
        "aggregation": {
            "Join": "Combine exactly two KeyValue inputs; supports Inner, Left, Right, or Outer join type.",
            "MultiJoin": "Combine one primary and one or more ordered additional KeyValue inputs; the typed API has no join_type argument.",
            "storage": ["HashMap", "RocksDB", "Aerospike"],
            "rules": [
                "All inputs use the same comparable key type; MultiJoin value types may differ.",
                "Arrival order is not correlation.",
                "The stream ID is not a Join key: it identifies the waiting request, the key identifies the business set. If every caller must get an answer, make the key different for every request.",
                "All Join/MultiJoin storage strategies require a positive TTL in milliseconds, validated at service initialization. A context deadline takes precedence; renewTTL extends retention on arrivals while the callback keeps the key.",
                "A Temporal Workflow graph must use HashMap; native database I/O belongs to an Activity or an ordinary service graph.",
                "HashMap uses memory, RocksDB uses local disk, and Aerospike uses a remote database for serialized values. All are temporary stores isolated per running instance; a restart begins without retained keys.",
                "External storage keeps active key and expiration metadata locally. Aerospike stores each key generation in a single record; the configured record size limit also limits the retained values for that key.",
                "Join/MultiJoin business callbacks receive a final error argument. On storage failure values are empty, the return value is ignored, and the SDK logs and counts the failure.",
                "Use the typed join_storage_config argument for initial backend settings. RocksDB uses rocksdb.path; Aerospike uses aerospike.hosts, namespace, set, username, password and timeoutMs. The generated runtime joinStorage group contains exactly one typed backend config. Supply credentials through environment variables.",
            ],
        },
        "error-handling": {
            "preserveCause": {
                "rule": "An error returned or raised because of another error always wraps the original and says what was being done, at every level. The top level then shows the whole chain down to the real reason.",
                "Go": "return fmt.Errorf(\"load order %s: %w\", id, err) – with %w, not %v, so that errors.Is and errors.As still find the cause",
                "Python": "raise OrderLoadError(f\"load order {order_id}\") from error",
                "TypeScript": "throw new Error(`load order ${id}`, { cause: error })",
                "Rust": "return an error type whose source() is the original error",
                "Cpp": "std::throw_with_nested(std::runtime_error(\"load order \" + id)) inside catch",
                "forbidden": [
                    "a new error with a general message such as \"request failed\" instead of the original one",
                    "keeping only the text of the original error",
                    "ignoring an error or catching it without passing it on or handling it",
                ],
                "publicResponse": "A response to an external client may hide the details. Log the complete error with its cause before you shorten it.",
                "errorStream": "A typed message sent to an Error output carries the reason too: give it a field for the cause text, and log the original error where it is converted.",
            },
            "rules": [
                "Only Input, Process, Sink, Query, and Statement expose a dedicated Error output.",
                "Declare the owner-to-Error graph edge before owner.on_error(error_stream).",
                "An owner has at most one Error consumer and both streams belong to the same service.",
                "Separate domain failure flow from transport or runtime retries.",
                "For fan-out, decide fail-fast versus collected partial failures.",
                "For Temporal, separate Activity retry from Workflow compensation.",
            ],
        },
        "temporal-orchestration": {
            "Workflow": "Durable orchestration of steps, retries, waiting, and compensation.",
            "Activity": "Externally executed operation called by Temporal orchestration.",
            "onDemand": "A Temporal Sink submission path does not imply a schedule.",
            "identity": "The message ID of a Temporal Sink becomes the Workflow ID. By default it is the stream ID, that is one execution per request and endpoint; see requestIdentity.sinks.temporal in servicegen://authoring/endpoint-handlers.",
            "scheduled": "Supply a five-field cron expression and a stable Temporal schedule ID.",
            "ordinaryCron": "Local Cron uses CronSchedule or IntervalSchedule, without a Temporal schedule ID or durable replay.",
        },
        "authoring-api": {
            "connectionMethods": [
                "function_call(target, order=None)",
                "task_pool_call(target, pool=pool, order=None)",
                "priority_task_pool_call(target, pool=pool, priority=priority, order=None)",
                "parallel_call(target, order=None)",
            ],
            "wiring": {
                "source >> target": "Set the target primary source and return target.",
                "target << source": "Append an additional source and return target.",
                "target.from_sources(*sources)": "Replace the complete multi-source list.",
                "typed call method": "Annotate an already declared graph edge; does not create the edge.",
            },
            "factoryRule": "Use the concrete factory for the entity type and only parameters exposed by its typed signature.",
            "referenceRule": "Pass project-owned objects for types, modules, packages, pools, pipelines, endpoints, connectors, and streams; do not recreate serialized keys.",
        },
        "node-selection": NODE_SELECTION,
        "connector-selection": CONNECTOR_SELECTION,
        "incremental-adoption": INCREMENTAL_ADOPTION,
        "service-composition": SERVICE_COMPOSITION,
        "project-surface": PROJECT_SURFACE,
        "operator-selection": {
            "selectionResource": "servicegen://semantics/node-selection",
            "rule": "These are definitions, not a selection procedure. For adjacent choices read servicegen://semantics/node-selection.",
            "Input": "Admit messages from a concrete connector Endpoint; owns an error output. PostgreSQL and S3 endpoints reject Input and require Query.",
            "SubStream": "Service-local callable entry whose declared source supplies its result. No endpoint and no function.",
            "Map": "Transform one input into one output.",
            "Convert": "Convert one value to the declared output type using the language type system. No user Function or maker. Python and TypeScript require static assignability; Go, Rust and C++ check their native conversion at compile time.",
            "Filter": "Retain or discard the input.",
            "Process": "Execute business processing with result and error collectors. Not the place for an external effect that a Sink or Query would declare: an egress performed inside a Process leaves no endpoint and no destination in the model. Optional authored icon intent: servicegen://semantics/process-visual-style.",
            "FlatMap": "Use a Function to emit zero or more outputs.",
            "FlatMapIterable": "Expand an iterable input without a Function.",
            "KeyBy": "Produce KeyValue<K,V>; K must be comparable and enables keyed operations.",
            "Merge": "Combine compatible sources without a user callback.",
            "Split": "Broadcast every existing message to multiple consumers.",
            "Case": "Return the zero-based index of exactly one ordered When branch.",
            "Delay": "Defer delivery using duration and delay Function semantics.",
            "CycleLink": "Close an intentional feedback loop while keeping the ordinary graph acyclic.",
            "Join": "Combine one primary and exactly one additional keyed source; Inner, Left, Right or Outer.",
            "MultiJoin": "Combine one primary and one or more ordered additional keyed sources; no join type.",
            "When": "A typed branch of a Case; it does not evaluate its own condition.",
            "Sink": "Submit messages through a concrete connector Endpoint; owns an error output. Transport connectors only; PostgreSQL and S3 endpoints reject Sink and require Query. It declares an output type, so a request/response call such as gRPC is a Sink.",
            "Query": "Request-driven PostgreSQL or S3 operation emitting zero or more results; owns an error output.",
            "Error": "Consume the error output of an Input, Process, Sink, Query or Statement. No function.",
            "Transaction": "A callable entry, as SubStream, whose body runs inside one transaction of its endpoint; the caller decides to commit or roll back. " + availability(),
            "Statement": "One operation on the connection of the current transaction; no endpoint; owns an error output. " + availability(),
            "CallGroup": "Calls several SubStreams in parallel or in order and passes all results to one function; one common timeout; no error output. Supported in all six SDKs. See callGroup in servicegen://semantics/substreams.",
        },
        "process-visual-style": {
            "contract": "An optional, authored hint on a Process node that records what the author intended the node to do. It is a reading aid for humans and agents that later modify the model. It provides no guarantee or evidence of behavior and does not influence code generation or runtime execution. The value is persisted for graph and status-page presentation. A judge may cross-check it against declared dependencies and topology and report contradictions; the field itself proves nothing.",
            "factory": "pipeline.process(..., visual_style=VisualStyle.RESERVE)",
            "omitWhenUnsure": [
                "If no value is a clear match, omit the style. An absent style costs one glance at the description. A wrong style misleads readers of architecture diffs, change summaries and reviews. Leaving it empty is always correct and never a defect.",
                "Do not choose the nearest value merely to fill the field. Classify the actual action, not the subject matter or the function name. A node dealing with payments qualifies as account only when it records or computes cost, usage or balance."
            ],
            "values": {
                "read": "The node returns existing state. If it never ran, nothing in the system would differ.",
                "prepare": "The node derives or builds a value for a later node. No durable effect of its own.",
                "analyze": "The node runs native computation over media or data. Expensive, deterministic, no external effect.",
                "verify": "The node compares a claim against an authoritative source and denies by default. Failure means refusal, not error.",
                "authenticate": "The node establishes who the caller is.",
                "authorize": "The node decides whether an actor may do something. Its output is a permission, not data.",
                "select": "The node chooses among alternatives that were all already permitted.",
                "route": "The node chooses which owner, instance or destination handles the work. The choice is an address.",
                "admit": "The node decides whether work enters the system and binds it if so. A decision plus a claim.",
                "reserve": "The node takes a claim on a bounded resource: quota, slot, capacity. A matching release must exist.",
                "release": "The node returns a previously taken claim.",
                "record": "The node writes durable state the system will later read back.",
                "publish": "The node makes an already-written artifact available outside the producing component.",
                "invoke": "The node calls a system outside this service's trust boundary. After a failure the outcome may be unknown.",
                "await": "The node blocks until an external condition holds or a deadline expires.",
                "retry": "The node repeats a previously failed attempt under an explicit policy.",
                "reconcile": "The node compares two independent records of the same facts and resolves the difference.",
                "account": "The node records or computes cost, usage or balance.",
                "purge": "The node removes state that retention policy no longer requires.",
                "report": "The node emits an observation outward. It must not influence control flow, and its failure must not fail the business path."
            },
            "howToChoose": [
                "Ask what the node does to the world, not what it is about.",
                "If the answer is a sentence with one verb, look for that verb in the values.",
                "If two values fit, prefer the stronger effect: invoke over record, record over read.",
                "If still choosing between two, or if the node does several unrelated things, omit the style. Consider whether the node should be split into independently meaningful stages."
            ],
            "oftenConfused": [
                "authenticate establishes identity; authorize decides what that identity may do.",
                "verify checks one claim against an authoritative source; reconcile compares two independent records of the same facts.",
                "select picks a value among permitted options; route picks where the work goes.",
                "record writes; publish exposes something already written.",
                "reserve takes a claim only; admit decides and takes a claim.",
                "read returns existing state; prepare computes something new from it.",
                "report sends an observation nobody acts on; if downstream acts on its output, report is not appropriate."
            ]
        },
        "pools": {
            "TaskPool": "Named FIFO worker queue.",
            "PriorityTaskPool": "Named priority worker queue; larger priority values run first.",
            "executorsCount": "Positive worker concurrency.",
            "queueCapacity": "Positive initial queue capacity; defaults to 256.",
            "priorityRange": [0, 255],
        },
        "boundaries": {
            "Input": "Admit messages from a concrete connector Endpoint.",
            "SubStream": "Admit an in-process invocation from business code in its owning service, without a connector Endpoint.",
            "Sink": "Submit messages through a concrete connector Endpoint.",
            "Query": "Request-driven PostgreSQL/S3 operation through a typed endpoint; see servicegen://semantics/query. Library belongs to connector type; operation belongs to endpoint.",
            "HTTP": "GET, POST, PUT, PATCH, DELETE, HEAD, OPTIONS, TRACE or CONNECT with a required path; method and path must be unique within the connector.",
            "gRPC": "Requires a contract Module and explicit unary/client/server/bidirectional streaming method; Sink usage also requires address.",
            "Kafka": "Requires brokers and topic; Input usage also requires consumer group; credentials are runtime-only.",
            **BROKER_GUIDANCE,
            "disabledEndpoint": "Remains in the graph but does not start its transport or scheduler integration.",
            "endpointIdentity": "Endpoint names are globally unique.",
        },
        "cycles": {
            "rule": "Use CycleLink for intentional feedback; do not create an ordinary graph cycle.",
            "designRequirement": "State the termination, delay, deadline, or bounded-progress mechanism.",
        },
    },
    "authoring": {
        "python": {
            "root": "Create one Project and register topology objects through typed factories.",
            "constraints": [
                "Keep topology declarations deterministic and free of unrelated application logic.",
                "Do not use network access, environment-dependent branches or loops that make graph shape unpredictable.",
                "Use Package, Module, Pool, language and configuration objects instead of stringly typed references.",
            ],
        }
    },
    "schema": {
        "dsl": {
            "schemaVersion": "1.0",
            "topLevel": ["settings", "modules", "types", "pools", "dataConnectors", "services"],
            "identity": "Canonical collections are mappings keyed by stable graph identity.",
        },
        "manifest": {
            "version": 1,
            "sections": ["project", "authoring", "canonical", "generation"],
            "authoringModes": ["python", "yaml"],
        },
    },
    "examples": {
        **QUERY_EXAMPLES,
        "index": {
            "examples": [{
                "id": "processorder",
                "description": "Canonical topology covering HTTP, gRPC, Kafka, Cron, Temporal and keyed operators.",
                "repository": "https://github.com/gorundebug/sa-python-dsl/tree/main/examples/processorder",
            }]
        }
    },
    "patterns": {
        "index": {
            "patterns": [
                "request-response-endpoint", "kafka-consume-process-publish",
                "keyed-join", "error-flow", "temporal-on-demand", "temporal-schedule",
            ],
            "guidance": "Load only the pattern relevant to the requested topology change.",
        }
    },
}


RESOURCE_CATALOG["authoring"].update(
    {
        "typed-api": build_typed_api_catalog(),
        "connector-capabilities": build_connector_capabilities(),
        "implementation-guidelines": IMPLEMENTATION_GUIDE,
        "change-gates": CHANGE_GATES,
        "change-gates-subsystems": SUBSYSTEM_GATES,
        "endpoint-handlers": ENDPOINT_HANDLERS,
        "architecture-rules": ARCHITECTURE_RULES,
        "business-modeling": {
            "implementationResource": GUIDANCE_RESOURCES["implementation"],
            "nodeSelectionResource": "servicegen://semantics/node-selection",
            "connectorSelectionResource": "servicegen://semantics/connector-selection",
            "adoptionResource": "servicegen://semantics/incremental-adoption",
            "compositionResource": "servicegen://semantics/service-composition",
            "projectSurfaceResource": "servicegen://semantics/project-surface",
            "changeGatesResource": "servicegen://authoring/change-gates",
            "purpose": "Reduce the context needed to understand a system, simplify changes, accelerate review, and communicate explicit constraints on agent changes to functionality. The graph is not intended to represent or generate all application code.",
            "rules": [
                "Code generation is a supporting capability, not the graph's purpose or a measure of model completeness. Optimize for concise understanding, change impact, and reviewable behavioral contracts.",
                "Preserve explicitly declared responsibilities, input/output contracts, business rules, outcomes, ordering, and failure/completion policies during edits. Distinguish requirements from assumptions and examples.",
                "Record functional constraints using supported contracts and descriptions; do not invent DSL fields or claim that prose constraints are automatically enforced by validation.",
                "Use the graph to locate affected stages and shared logic, then inspect the relevant implementation. Details omitted from the graph are neither missing coverage nor permission to alter existing behavior.",
                "Keep implementation-only changes local when they preserve the process contract. Make constraint-changing impacts explicit and obtain authorization if they exceed agreed scope; never silently weaken constraints to accommodate code edits.",
                "Update the graph for process-level behavior changes and review semantic impact on responsibilities, contracts, and outcomes, not source-statement coverage or generated-code volume.",
                "Choose business-stage boundaries before selecting operators. A separate node needs an independently meaningful responsibility, outcome, or process-level execution contract.",
                "Do not translate every function call, if, loop, goroutine, wait, conversion, SDK call, or storage operation into a graph node. These may remain inside one cohesive stage function.",
                "Do not force either one node per source function or one function per endpoint. Preserve independently meaningful business stages without expanding their internals into AST.",
                "Expose streaming, ordering, concurrency, completion, durability, and failure semantics when they matter to understanding or changing the process. Do not hide a boundary the user explicitly wants to control.",
                "Case/When represents a business alternative, not every local condition. Split/Join represents graph-visible branches and completion, not every pair of internal concurrent calls.",
                "Examples and operator recipes demonstrate capabilities, not mandatory decompositions. Two internal parallel calculations and result combination may belong in one business function.",
                "Use supported native endpoints for external message ingress/egress and scheduled processing. Do not hide Kafka readers/producers or process orchestration inside a generic Process or Custom Sink. Cohesive SQL, encoding and algorithms can remain inside the owning stage; do not create a node per library call.",
                "Expose errors that affect process continuation, fallback, compensation, or business outcomes. Locally handled technical errors need not have separate nodes.",
                "After choosing graph-visible boundaries, honor their actual operator and transport contracts. Abstraction is not permission to invent ordering, drop completion events, or hide important outcomes.",
                "Each independent handler owns a named pipeline and fresh processing/error/reply nodes. Reuse function identities and construction helpers, not stream instances. Never merge unrelated handlers merely because they share types or code.",
                "Discover components from actual repeated business logic; do not split stages merely to manufacture repeated fragments or increase component counts.",
            ],
            "reviewQuestions": [
                "Does the graph provide enough compact context to understand this change and review its functional impact?",
                "Which explicit functional constraints apply, and does the change preserve them or deliberately change them within authorized scope?",
                "Have omitted implementation details been inspected where necessary rather than treated as unconstrained behavior?",
                "What business purpose or independently important execution contract justifies each node and branch?",
                "Would merging this technical step into its owner preserve the process contract and improve readability?",
                "Are independently meaningful stages and outcome-changing decisions still visible?",
                "Can each independent handler be opened and changed as its own pipeline without changing another handler?",
                "Are native SDK mechanisms used and stage-specific capabilities injected, rather than hidden orchestration behind business labels?",
                "Was an operator demonstration mistakenly treated as a universal modeling requirement?",
            ],
            "reviewResource": "servicegen://authoring/review-checklist",
        },
        "review-checklist": REVIEW_CHECKLIST,
        "review-queue": {
            "purpose": "Review only the applicable rules for the artifact changed.",
            "before": "Read the choice resource named in the task checklist.",
            "after": "Run next_review_item with the stable task ID, or use the generated architecture-check --review-queue --task command.",
            "answer": "Use answer_review_item with the issued subject and rule fingerprints, verdict, exact file/line/fragment citations, and a short note for a finding. CLI uses --review-answer. Effect rules require at least one citation to the issued implementation code.",
            "finding": "Read the guidance URI returned for a finding, correct the artifact and answer the newly issued unit.",
            "status": "inspect_review_queue reports counts and persists verified citation line shifts within the issued source ranges. A missing, stale or blocked answer remains review_required; gated rules are checked at their action gates."
        },
    }
)
RESOURCE_CATALOG["patterns"].update(PATTERN_CATALOG)


# Keep protocol responses small: clients may truncate the full reflected catalog.
_TYPED_API = RESOURCE_CATALOG["authoring"]["typed-api"]
RESOURCE_CATALOG["authoring"]["typed-api"] = {
    "generated": True,
    "source": _TYPED_API["source"],
    "rule": "Read a class index, then its method resource for the complete signature and parameters.",
    "classes": {
        name: {"resource": f"servicegen://authoring/typed-api-{name}"}
        for name in _TYPED_API["classes"]
    },
}
for _class_name, _class in _TYPED_API["classes"].items():
    RESOURCE_CATALOG["authoring"][f"typed-api-{_class_name}"] = {
        "generated": True,
        "methods": {
            name: {"resource": f"servicegen://authoring/typed-api-{_class_name}-{name}"}
            for name in _class["methods"]
        },
    }
    for _method_name, _method in _class["methods"].items():
        RESOURCE_CATALOG["authoring"][f"typed-api-{_class_name}-{_method_name}"] = {
            "generated": True,
            "class": _class_name,
            **_method,
        }

for _slug, _leaf in STEP_LEAVES.items():
    RESOURCE_CATALOG["authoring"][f"gate-{_slug}"] = _leaf

RESOURCE_CATALOG["semantics"]["http-grpc"] = {
    "intent": "An HTTP request invokes a unary gRPC operation in another service and receives its result.",
    "rules": [
        "Use an HTTP connector route for the public request and one shared gRPC connector endpoint for the internal operation.",
        "The caller owns the gRPC Sink; the callee owns the gRPC Input. Do not connect streams directly across services.",
        "The gRPC Sink input type must match the callee Input output type; its result must match the callee response type.",
        "Connect the service-local response stream back to its request Input as the response source, as shown in the canonical example.",
        "A gRPC connector requires a contract Module; calling it through a Sink also requires an address.",
        "Choose explicit failure behavior and bounded request timeouts; transport failures are not successful reservations.",
        "Topology does not implement business logic: inventory checks, atomic reservation and idempotency belong in user functions.",
    ],
    "exampleResource": "servicegen://examples/http-grpc",
    "apiResource": "servicegen://authoring/typed-api",
}
RESOURCE_CATALOG["examples"]["http-grpc"] = {
    "description": "HTTP Order Service calls the unary Inventory Service API in the canonical processorder project.",
    "repository": "https://github.com/gorundebug/sa-python-dsl/tree/main/examples/processorder",
    "paths": [
        "connectors/order_service_api.py",
        "connectors/inventory_service_api.py",
        "endpoints/inventory_service_api.py",
        "services/inventory_service/pipelines/inventory_item.py",
    ],
    "semanticsResource": "servicegen://semantics/http-grpc",
    "scope": "A guide to the canonical example, not an embedded runnable project.",
}


def rule_resource(rule_id: str) -> str:
    """Return the complete text of one architecture rule."""
    resource = f"servicegen://rules/{rule_id}"
    rule = next((rule for rule in ARCHITECTURE_RULES["rules"] if rule["id"] == rule_id), None)
    if rule is None:
        return json_resource({"schemaVersion": "1.0", "resource": resource, "status": "not_found",
                              "message": f"Unknown architecture rule {rule_id!r}.",
                              "indexResource": GUIDANCE_RESOURCES["rules"]})
    return json_resource({"schemaVersion": "1.0", "resource": resource,
                          "catalogVersion": ARCHITECTURE_RULES["version"], "rule": rule})


def catalog_resource(category: str, topic: str) -> str:
    if category == "authoring" and topic.startswith("object-"):
        value = architecture_object_index() if topic == "object-index" else describe_architecture_object(topic[7:])
        return json_resource({"resource": f"servicegen://{category}/{topic}", **value})
    category_values = RESOURCE_CATALOG.get(category)
    value = category_values.get(topic) if category_values else None
    if topic == "index" and category_values is not None:
        # Preserve existing index metadata while making every topic discoverable.
        value = {
            **(value or {}),
            "topics": sorted(name for name in category_values if name != "index"),
            "resources": [
                f"servicegen://{category}/{name}"
                for name in sorted(category_values) if name != "index"
            ],
        }
        if category == "authoring":
            value["topics"] = sorted([*value["topics"], "object-index"])
            value["resources"] = sorted([*value["resources"], "servicegen://authoring/object-index"])
    if value is None:
        return json_resource({
            "schemaVersion": "1.0",
            "resource": f"servicegen://{category}/{topic}",
            "status": "not_found",
            "message": f"Unknown {category} resource {topic!r}; read the index for available topics.",
            "indexResource": f"servicegen://{category}/index",
        })
    return json_resource({
        "schemaVersion": "1.0",
        "resource": f"servicegen://{category}/{topic}",
        **value,
    })


def json_resource(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"))
