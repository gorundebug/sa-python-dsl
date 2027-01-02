from __future__ import annotations

from typing import Any, Mapping


PATTERN_CATALOG: Mapping[str, dict[str, Any]] = {
    "index": {
        "nodeSelectionResource": "servicegen://semantics/node-selection",
        "connectorSelectionResource": "servicegen://semantics/connector-selection",
        "selectionRule": "Choose meaningful business-stage boundaries using servicegen://authoring/business-modeling before selecting a recipe. Recipes describe graph-visible semantics, not a requirement to expose internal calls or conditions.",
        "implementationResource": "servicegen://authoring/implementation-guidelines",
        "topics": [
            "kafka-processing",
            "storage-query",
            "storage-transaction",
            "parallel-request-aggregation",
            "service-to-service-call",
            "iterable-worker-aggregation",
            "broadcast-fan-out",
            "conditional-routing",
            "temporal-sequential",
            "temporal-parallel",
            "temporal-scheduled",
            "failure-compensation",
            "bounded-feedback",
        ],
    },
    "storage-query": {
        "intent": "Read or write storage as an explicit request-driven business stage.",
        "prerequisites": ["compatible PostgreSQL/S3 library profile", "typed request and result", "runtime secrets"],
        "topology": ["request producer", "Query bound to a storage endpoint", "result continuation", "optional Error branch"],
        "decisions": ["Rows/Execute or native S3 operation", "parameterized request construction", "empty result behavior", "partial results and cancellation", "application completion value if needed"],
        "antiPatterns": ["inherit Query from Sink", "automatic completion port", "credentials in the model", "automatic retries after partial output or unknown write outcomes", "one node for each SQL expression"],
        "semanticsResource": "servicegen://semantics/query",
        "exampleResources": ["servicegen://examples/query-postgresql", "servicegen://examples/query-s3"],
        "acceptance": "Validate/export the Python model, then verify generation, compilation and native execution with selected capabilities. An authoring recipe is not runtime acceptance.",
    },
    "storage-transaction": {
        "intent": "Commit or roll back several storage operations together.",
        "prerequisites": ["PostgreSQL connector", "typed argument and result", "runtime secrets"],
        "topology": ["caller with a function", "Transaction", "one Statement per operation", "Error of every Statement mapped to the result type", "Merge as the result", "Merge >> Transaction"],
        "decisions": ["isolation level", "which results commit", "retry after a conflict", "unknown outcome", "deadline of the call"],
        "antiPatterns": ["several Query nodes that must commit together", "a Statement error that does not reach the result", "replying to the client in the collector", "expecting a broker or HTTP call to roll back", "one Statement for each SQL expression"],
        "semanticsResource": "servicegen://semantics/query",
    },
    "call-group": {
        "intent": "Gather the results of several SubStreams for one message.",
        "prerequisites": ["a service in any supported language", "one SubStream per called capability"],
        "topology": ["request producer", "CallGroup", "result continuation", "each called SubStream in its own pipeline"],
        "decisions": ["Parallel or Sequential", "timeout of the whole group", "whether the function may end the group early", "which arguments the function builds", "the answer when some calls have no result", "the answer when no call has a result"],
        "antiPatterns": ["a Process that manually coordinates concurrent SubStream calls", "registering the calls in the maker", "a call to a Transaction", "ignoring the error of a call", "reporting that nothing was found when every call failed", "a CallGroup inside a Temporal Workflow"],
        "semanticsResource": "servicegen://semantics/substreams",
    },
    "kafka-processing": {
        "intent": "Consume broker messages, process them, and optionally publish results.",
        "prerequisites": ["Kafka cluster", "input topic", "consumer group", "message type"],
        "topology": ["Kafka endpoint", "Input", "narrow transformation operators", "optional Error", "optional Sink using output topic"],
        "decisions": ["delivery/idempotency", "partition key", "consumer concurrency", "retry versus error flow", "output topic"],
        "antiPatterns": ["DSL-embedded Kafka credentials", "missing consumer group on Input", "using Process for every transformation"],
    },
    "iterable-worker-aggregation": {
        "intent": "Process every item from one collection and combine correlated results.",
        "topology": ["FlatMapIterable or FlatMap", "KeyBy when aggregation needs correlation", "worker stream", "Error decision", "Join or MultiJoin"],
        "decisions": ["item type", "correlation key", "worker call semantics", "pool capacity", "join storage", "TTL", "partial failure policy"],
        "antiPatterns": ["using Split to expand an iterable", "using ParallelCall as collection expansion", "joining unkeyed streams", "stateful join without retention decision"],
    },
    "broadcast-fan-out": {
        "intent": "Deliver every unchanged message to multiple independent consumers.",
        "topology": ["source", "Split", "two or more consumer edges", "optional keyed aggregation"],
        "decisions": ["call semantics per edge", "whether completion waits for branches", "branch-specific error handling"],
        "antiPatterns": ["using Split when outputs are elements of an iterable", "adding Join when no result synchronization is required"],
    },
    "conditional-routing": {
        "intent": "Select exactly one typed branch for each message.",
        "topology": ["source", "Case Function returning zero-based index", "ordered When branches"],
        "decisions": ["branch order", "result types", "unmatched/out-of-range behavior", "recombination need"],
        "antiPatterns": ["multiple unconditional edges for mutually exclusive behavior", "assuming When evaluates its own condition"],
    },
    "temporal-sequential": {
        "intent": "Execute durable steps in a defined order with retries or compensation.",
        "topology": ["on-demand or scheduled Workflow endpoint", "Workflow Input", "Activity Sink/Input pairs in sequence", "Workflow result"],
        "decisions": ["task queues", "worker concurrency", "Activity timeouts", "retry ownership", "workflow execution timeout", "compensation"],
        "antiPatterns": ["side effects in Workflow code", "schedule fields on an on-demand endpoint", "confusing Activity retry with compensation"],
    },
    "temporal-parallel": {
        "intent": "Run several durable Activities concurrently and combine their results.",
        "topology": ["Workflow", "explicit Activity branches", "result observation", "deterministic aggregation"],
        "decisions": ["all-or-partial success", "cancellation", "per-Activity retry/timeout", "aggregation order"],
        "antiPatterns": ["using stream ParallelCall as a substitute for Workflow fan-out semantics", "leaving partial failure undefined"],
    },
    "temporal-scheduled": {
        "intent": "Start a durable Workflow or Activity from a Temporal namespace schedule.",
        "prerequisites": ["five-field cron expression", "stable schedule ID", "timezone"],
        "decisions": ["overlap policy", "missed-run policy", "endpoint enabled state", "task queue"],
        "antiPatterns": ["changing a published schedule ID casually", "supplying only expression or only schedule ID", "using Temporal schedule ID for ordinary Cron"],
    },
    "failure-compensation": {
        "intent": "Make failure flow and any compensating action explicit.",
        "topology": ["Input, Process, or Sink owner", "Error stream", "classification", "optional compensation branch"],
        "decisions": ["retryable versus domain failure", "fail-fast versus partial result", "idempotency", "compensation ordering"],
        "antiPatterns": ["Error stream without owner edge and on_error", "retry and compensation treated as the same mechanism", "more than one Error consumer per owner"],
    },
    "bounded-feedback": {
        "intent": "Feed a result back into an earlier stage deliberately.",
        "topology": ["acyclic forward graph", "CycleLink", "explicit feedback target"],
        "decisions": ["termination predicate", "maximum attempts or deadline", "delay/backoff", "failure destination"],
        "antiPatterns": ["ordinary graph cycle", "feedback with no bounded-progress rule", "retry loop without idempotency"],
    },
}


from .architecture_guidance import ARCHITECTURE_RULES

REVIEW_CHECKLIST = {
    "architectureRulesResource": "servicegen://authoring/architecture-rules",
    "ruleGroups": ARCHITECTURE_RULES["groups"]["review"],
    "architectureVerification": [
        "Inspect affected tasks and run generated architecture-check; examine the status of every applicable rule, including review_required and unverified.",
        "Mark tasks complete only after their checklist and required verification evidence have been recorded for the current code.",
    ],
    "businessAbstraction": [
        "The graph reduces understanding and review context and states functional constraints; completeness is not coverage of all implementation code",
        "Changes preserve explicit process contracts or identify authorized changes to those contracts; omitted internals are not permission to change behavior",
        "Every node or branch exposes a meaningful business responsibility, outcome, or process-level execution contract, not merely a source-code statement",
        "Technical conditions, helpers, waits, logging and storage details remain inside their owner unless independently meaningful",
        "Independently meaningful stages are not hidden inside one oversized endpoint function",
        "Shared function identity is reused on distinct nodes in independent handler pipelines",
        "Operator examples are not treated as mandatory decompositions; components are not manufactured by over-fragmenting the model",
    ],
    "implementationResource": "servicegen://authoring/implementation-guidelines",
    "handlerOwnership": [
        "Every independent handler has a selectable named pipeline and fresh processing/error/reply nodes",
        "Changing a handler stage does not alter another handler; shared factories create fresh instances",
        "No artificial merge of unrelated inputs or reply-routing machinery to undo it",
        "Endpoint consolidation is deliberate and limited to one request/response contract; genuine shared business boundaries remain explicit",
    ],
    "transactions": [
        "Operations that must commit together are Statements of one Transaction; a sequence of Query nodes was not left where a partial write is wrong",
        "Every path of a transaction body, error outputs included, reaches its result, and the collector decides for every kind of result",
        "The caller answers after the call has returned, and treats a conflict and an unknown outcome on purpose",
        "The body has no broker, HTTP or other external action that is expected to roll back",
    ],
    "framework": [
        "Before external integration implementation, local/test substitution without changing business logic was checked; if substitution required rewriting the application process, the dependency boundary was reconsidered",
        "Business implementation review explicitly analyzes external systems/components, especially external APIs, cloud services and storage; alternative real/test implementations sharing a contract use a justified responsibility boundary and DI, not direct provider coupling or formal abstractions without a substitution need",
        "Substitutable external systems expose narrow domain-operation interfaces selected through normal makers/DI; vendor wire formats and authentication remain inside their adapters, not orchestration policy. Existing SDK/connector contracts are reused where sufficient",
        "Test adapters implement the same contract while preserving the real application/controller and service lifecycle; resource state, failure/cancellation/uncertainty and confirmed cleanup are exercised, not fabricated. Protocol mocks and local substitutes are not evidence of real provider/hardware acceptance; boundary quality requires review, not only a static interface check",
        "Existing SDK contracts and canonical examples were inspected before custom orchestration or extensions",
        "Native transport/scheduling/result/error mechanisms are used where supported; no hidden parallel execution framework",
        "Makers inject only stage-specific capabilities; context and ID registries do not conceal business payload/control flow",
        "Record messages use struct_type; custom_type represents interfaces or genuinely opaque shapes",
        "SDK changes have a demonstrated reusable gap and an explicit implementation/verification matrix across applicable backends",
    ],
    "buildAndDeployment": [
        "Build, test, lint and code generation run in Docker through make targets; new tools were added to a Dockerfile, not installed on the developer's machine",
        "Everything the project needs exists in both Compose and Kubernetes, stateful services in Kubernetes come from operators, and both deployments were tested; a deployment that was not run is reported",
        "Builds, container/image preparation, Compose and Kubernetes lifecycle use generator-provided project entrypoints; ordinary, local and acceptance commands share the same implementation and artifact contract",
        "Missing environment and test requirements extend supported hooks/configuration/Compose profiles or overrides/Helm values; scenario helpers delegate deployment instead of maintaining independent build or deployment stacks",
        "Regeneration preserves project extensions; reusable configurable generator improvements stay project-independent, and broken standard commands are fixed and verified rather than bypassed",
    ],
    "lifecycleAndModules": [
        "Each generated business-function type retains its own execution method and maker; shared logic lives in a separate non-generated package/module and is explicitly delegated to, not substituted through aliases or inherited execution methods",
        "The own maker validates and constructs using its typed nullable Dependencies parameter; generated defaults pass null, application closures pass populated dependencies, and callable fields use actual modeled SubStream names",
        "Non-empty Go struct literals use named fields, one field per line with a trailing comma; dependencies and capability changes are individually visible in wiring diffs",
        "Sibling functions, typed constructors and maker wiring were checked after extracting shared logic; actual generated output distinguishes legitimate contract aliases from manual business-function substitutions",
        "Every pipeline has a known endpoint, schedule, SubStream or startup/CLI trigger",
        "Startup coordination respects actual SDK concurrency and cancellation instead of assuming new phases are required",
        "Service API modules own their contracts independently of service implementations",
        "Destination merge hooks and existing ownership contracts are preserved",
    ],
    "contractConsistency": [
        "Dependency configuration review covers signed/unsigned scalars and named records, traces actual producers/consumers, and distinguishes node Properties from immutable resource/identity/security snapshots; build-time, invocation and frozen Workflow settings preserve their own validation and ownership",
        "Configuration-dependent behavior that preserves the stage/process contract is selected as an interface implementation in the registered maker, not encoded as missing dependencies, scattered runtime mode checks or a new generator mechanism",
        "Each configured implementation validates its own dependencies; restrictive policies have explicit outcomes and cannot manufacture stronger authority or completion",
        "Model/types/signatures, configuration, dependencies, initialization, execution/callbacks and shutdown agree on required/optional behavior, ownership and failure handling",
        "Mandatory construction requirements fail before activation; optional capabilities work without hidden later requirements, and future request validation remains at its actual boundary",
        "All maker kinds receive their real callback context/environment, including nested calls and tests; nullable Dependencies is not permission for null context/environment. The runtime supplies the root; application code inherits the received context or derives a child, never creates a replacement root",
        "Configuration registers factories instead of eagerly constructing business objects; construction follows the backend's actual readiness order and resources are released on partial failure and shutdown",
        "Effective application registrations are explicit; supported default overrides are distinguished from silent application-to-application overwrites of authorization or mode semantics",
        "Supported variants are verified through normal initialization and execution, not only isolated maker or Process tests",
    ],
    "identity": ["Names derive stable unique keys", "references use project-owned objects"],
    "types": ["Every edge has compatible value types", "KeyBy uses a comparable key type", "Join inputs share key type"],
    "boundaries": ["Input/Sink use the intended endpoint direction", "runtime credentials are not embedded", "disabled endpoints are intentional"],
    "cardinality": ["FlatMap changes cardinality", "Split only broadcasts", "Case selects one ordered When"],
    "execution": ["Call semantics are selected per existing edge", "pool concurrency and capacity are intentional", "priority range and direction are understood", "Emission is not downstream completion: locally cancelled read contexts never escape to queued work; invocation-owned deadlines/cancellation remain active until actual result/error/timeout/shutdown, not source or Process return"],
    "state": ["Join storage is supported", "TTL and renewTTL match retention needs", "correlation is explicit"],
    "failure": ["Failure owner has at most one Error stream", "retry, domain failure, and compensation are distinct", "partial failure behavior is stated"],
    "durability": ["Temporal is used only for durable orchestration", "Workflow code remains deterministic", "timeouts and retry ownership are explicit"],
    "scheduling": ["Local scheduling uses five-field CronSchedule or bounded IntervalSchedule", "Temporal uses a five-field expression and stable ID, never a local interval", "timezone/overlap/missed-run policies are intentional", "Replica ownership and completion are explicit; a local restart does not replay missed work"],
    "cycles": ["Only CycleLink closes feedback", "termination or bounded progress is explicit"],
    "proof": ["validate_project succeeds", "semantic diff matches the intent card", "canonical YAML is exported only after review", "Implementation changes compile and exercise affected generated paths through makers/endpoints, not just isolated functions", "Verify complete connected changes together and repeat only affected acceptance; distinguish implemented, tested and unsupported behavior"],
}


# Recipes and conceptual guidance share the same resource catalogue. Keep examples
# independent of MCP registration so they can also be checked by the export worker.
from .pattern_recipes import PATTERN_RECIPES

for _name, _recipe in PATTERN_RECIPES.items():
    PATTERN_CATALOG.setdefault(_name, {}).update(_recipe)
