from __future__ import annotations

from typing import Any, Mapping


# Availability is projected from the authoritative ServiceGen language packs
# (templates/<language>-service/targets.json). Connector and endpoint
# configuration fields are taken from the runtime configuration types in
# servicelib/runtime/config. Granularity and broker choice are review guidance.
CONNECTOR_SELECTION: Mapping[str, Any] = {
    "purpose": "Choose the connector for an external boundary, decide how many connectors to declare, and reject a boundary that should not be an endpoint at all.",
    "order": [
        "Decide that the stage really crosses the service boundary: servicegen://semantics/node-selection.",
        "Choose the connector and the service language together. Some connectors exist in only a few language packs, so this pair is one decision, not two.",
        "Choose the connector class: storage endpoints serve Query, transport endpoints serve Input and Sink.",
        "Decide how many connectors to declare, by configuration rather than by operation.",
        "Then configure the endpoint: the operation, its contract and its policies.",
    ],
    "connectorVersusEndpoint": {
        "rule": "A connector is one externally configured connection. An endpoint is one operation on it. A second connector of the same type is justified by a second configuration, never by a second operation.",
        "test": "Two connectors of the same type carrying identical configuration are one connector.",
        "carriedByConnector": {
            "Cron": "name and implementation selection only",
            "Custom": "name and implementation selection only",
            "HTTP": "module, host, port, useDedicatedListener",
            "gRPC": "module, address, connectionsCount",
            "Temporal": "address, namespace, identity, API key, TLS settings, worker stop timeout",
            "Kafka": "cluster",
            "NATS, JetStream, RabbitMQ, RedisStreams": "servers",
            "Pulsar": "servers and adminUrl",
            "PostgreSQL and S3": "the connection and its credentials policy",
        },
        "carriedByEndpoint": "The operation itself and its policies: name, enabled, tracing, and per-protocol settings. A Cron endpoint carries its own schedule expression, timezone, overlap policy and missed-run policy; a Temporal endpoint carries its worker capacity and timeouts; an HTTP endpoint carries its method and path.",
        "consequence": "Splitting Cron or Custom into one connector per operation buys nothing: those connectors carry no connection configuration, no client and no separate lifecycle, while enabling, scheduling and tracing already live on the endpoint. It only multiplies generated configuration sections and runtime registrations.",
        "antiPattern": "A connector named after a single operation, such as one clock per scheduled sweep, or several connectors repeating the same host, port and module.",
    },
    "availability": {
        "note": "Projected from the language packs. Choosing one of the restricted connectors restricts the service language, and choosing a language restricts the connectors.",
        "everyLanguage": ["Cron", "Custom", "HTTP", "gRPC", "Kafka", "NATS", "JetStream"],
        "restricted": {
            "Temporal": ["GoLang", "Python", "TypeScript"],
            "Pulsar": ["GoLang", "CppUserver", "Python", "TypeScript", "CppCoro"],
            "RedisStreams": ["GoLang", "Python", "TypeScript", "CppCoro"],
            "RabbitMQ": ["GoLang", "Python", "TypeScript"],
        },
        "directionExceptions": {
            "RabbitMQ on TypeScript": "Sink only; Input is rejected because the official client replenishes receive credits on arrival rather than on settlement.",
        },
        "narrowestLanguage": "Rust carries nine connectors: Cron, Custom, HTTP, gRPC, Kafka, NATS, JetStream, PostgreSQLSQLx and S3AWS. It has no Temporal, Pulsar, RabbitMQ or RedisStreams.",
        "designConsequence": "A service that must own durable orchestration is a Go, Python or TypeScript service. Decide this before the language, not after.",
    },
    "storageProfile": {
        "rule": "The storage connector profile is determined by the service language, not chosen. Each language has exactly one PostgreSQL profile.",
        "postgresql": {
            "GoLang": "PostgreSQLBun",
            "CppUserver": "PostgreSQLUserver",
            "Python": "PostgreSQLSQLAlchemy",
            "Rust": "PostgreSQLSQLx",
            "TypeScript": "PostgreSQLKysely",
            "CppCoro": "PostgreSQLLibpq",
        },
        "s3": {
            "CppUserver": "S3Userver",
            "every other language": "S3AWS",
        },
        "trap": "The six postgresql_*_connector factories are not six options. Selecting the profile of another language produces an unsupported-capability diagnostic, not a portable model.",
        "verified": "This is checked: an endpoint on a connector the language pack does not carry is reported, naming the connector and the target.",
    },
    "direction": {
        "storage": "PostgreSQL and S3 endpoints serve Query only, in every language, and reject Input and Sink.",
        "transactionalUnit": "Modeling storage as Query has a limit: the endpoint operations include no transaction, so several statements that must commit together cannot become several Query nodes. Such a stage stays a Process, which is why transactional storage work legitimately has no connector in the model. The transactions section of servicegen://semantics/query covers what is possible within one endpoint.",
        "transport": "Every other connector rejects Query. A transport endpoint is an Input or a Sink.",
        "consequence": "There is no such thing as a database Sink or an HTTP Query. The connector class decides the node type, which is why the boundary and the node are one decision.",
        "nodeResource": "servicegen://semantics/node-selection",
    },
    "custom": {
        "rule": "Custom is used only and only when the boundary cannot be expressed with a standard connector.",
        "why": "A Custom connector records nothing about how the service talks to the outside world. Its endpoint declares a function and nothing else: no protocol, no address, no topic, no credentials policy. The model therefore carries no evidence of the boundary beyond the maker that implements it.",
        "beforeChoosingIt": "Name the protocol, then check it against the eleven transport connectors and the storage profiles. If one of them covers it, use it, even when a hand-written client would be shorter.",
        "legitimate": "A native integration with no protocol connector at all, such as a native capture or decode pipeline, or control of a local process supervisor.",
        "notLegitimate": "Standing in for a protocol that has a connector, wrapping an HTTP or gRPC call to avoid declaring its address, or carrying scheduled work that a Cron endpoint expresses.",
    },
    "discriminators": {
        "HTTP vs gRPC": {
            "question": "Who calls it, and is there a shared typed contract?",
            "chooseHTTP": "An externally addressable surface with verbs and paths, served on its own host and port.",
            "choosegRPC": "A service-to-service operation over a shared contract module, including the streaming modes.",
            "trap": "The caller owns the gRPC Sink and the callee owns the gRPC Input; streams are never connected directly across services. A gRPC connector requires a contract module, and calling through a Sink also requires an address.",
        },
        "NATS vs JetStream": {
            "question": "Must the message survive the consumer being absent?",
            "chooseNATS": "Core pub/sub where loss is acceptable. There is no durable storage, no ACK and no replay, and publication acceptance does not confirm consumer processing.",
            "chooseJetStream": "Durable pull consumers with explicit ACK. Requires servers, subject and streamName, and an Input requires durableName.",
            "trap": "They share a family name and a server set, and nothing in the model stops Core NATS from being used where delivery was assumed.",
        },
        "Kafka vs JetStream vs Pulsar vs RedisStreams vs RabbitMQ": {
            "question": "Which broker does the installation already run, and which languages must consume it?",
            "rule": "All five carry durable semantics, so the decision is infrastructure and language coverage, not expressiveness. Read the profile in servicegen://semantics/transports before choosing: each exposes a different subset of its broker.",
            "examples": [
                "Pulsar has no Rust adapter and does not expose KeyShared subscriptions or cumulative ACK.",
                "RedisStreams is standalone Redis 7.2+ only, with no Cluster or Sentinel profile, and XAUTOCLAIM may duplicate processing without fencing a prior worker.",
                "RabbitMQ is the AMQP 1.0 profile only, and TypeScript supports publication but not consumption.",
            ],
            "trap": "Broker acceptance is not business completion in any of them. Done never acknowledges.",
        },
        "Cron vs Temporal schedule": {
            "question": "Must the schedule be durable and centrally visible?",
            "chooseCron": "A process-local cadence. The first occurrence is one interval after a process-local anchor, a restart establishes a new anchor rather than catching up, and replicas schedule independently.",
            "chooseTemporal": "A five-field expression with a stable Temporal schedule ID, durable across restarts.",
            "trap": "Skip discards a coalesced backlog and FireOnce emits only the latest slot. Neither replays every missed occurrence, so a local interval is not a guarantee that work happened.",
        },
        "Temporal Activity vs Workflow": {
            "question": "Is this one externally executed operation, or the durable orchestration of several?",
            "chooseActivity": "An operation called by orchestration, with its own worker task queue, concurrency and timeouts.",
            "chooseWorkflow": "Durable orchestration of steps, waiting, retries and compensation.",
            "trap": "A service that admits a Temporal Workflow input accepts only HashMap join storage anywhere in that service; RocksDB and Aerospike are rejected there.",
            "identity": "A Temporal Sink starts one execution per request by default. If one request sends it several messages, its handler must return a different message ID for each: requestIdentity.sinks.temporal in servicegen://authoring/endpoint-handlers.",
        },
        "Custom vs a standard connector": {
            "question": "Does a connector exist for this protocol?",
            "chooseStandard": "Whenever one exists. The address, contract and policies then live in the model.",
            "chooseCustom": "Only when none does.",
            "trap": "Custom is the one choice that removes the boundary from the model entirely.",
        },
        "One connector vs two": {
            "question": "Is there a second configuration, or only a second operation?",
            "chooseOne": "Same host, port, module, cluster, servers, address or namespace. Add an endpoint.",
            "chooseTwo": "A genuinely separate connection: another listener, another contract module, another cluster, another Temporal namespace or address, another database or bucket.",
            "trap": "Cron and Custom carry no configuration at all, so a second one of those in a service is never justified by configuration.",
        },
    },
    "notAnEndpoint": {
        "rule": "An endpoint is a boundary the service actually crosses. These are not boundaries.",
        "items": [
            "A call from one pipeline to another inside the same service, which is a SubStream.",
            "A library or SDK call that reaches nothing outside the process.",
            "One SQL statement or one object read, which belongs to the storage interaction that has business meaning.",
            "A retry, backoff or timeout, which is a policy on the endpoint that already exists.",
            "A second connector that repeats the configuration of an existing one.",
            "A Custom endpoint standing in for a protocol that has its own connector.",
        ],
    },
    "reviewQuestions": [
        "Do any two connectors of one type carry identical configuration?",
        "Does any service declare more than one Cron or Custom connector, which carry no configuration to differ in?",
        "Does any Process reach an external system with no endpoint declared for it?",
        "Does any service need a connector its language pack does not carry, or is any language chosen before a connector requirement that constrains it?",
        "Is any Custom connector standing in for a protocol that has a connector?",
        "Does any Core NATS path assume a delivery guarantee it does not provide?",
        "Is every schedule's overlap and missed-run policy stated, rather than left at its default by accident?",
    ],
    "relatedResources": [
        "servicegen://semantics/node-selection",
        "servicegen://semantics/transports",
        "servicegen://semantics/http-grpc",
        "servicegen://semantics/query",
        "servicegen://semantics/temporal-orchestration",
        "servicegen://semantics/local-scheduling",
        "servicegen://semantics/boundaries",
        "servicegen://authoring/connector-capabilities",
        "servicegen://authoring/business-modeling",
        "servicegen://workspace/current/capabilities",
    ],
    "verification": {
        "enforced": [
            "The direction of each connector class: a Query on a transport endpoint and an Input or Sink on a storage endpoint are capability diagnostics.",
            "Per-language direction restrictions that the language packs record, such as RabbitMQ Input on TypeScript.",
            "Connector availability against the service language: an endpoint whose connector the selected language pack does not carry is a capability diagnostic, for every connector type.",
            "Required connector parameters: Temporal address and namespace, Kafka cluster, NATS, JetStream, RabbitMQ and RedisStreams servers, Pulsar servers and adminUrl, and a contract module for an HTTP or gRPC connector in use.",
        ],
        "notEnforced": [
            "Connector granularity. Duplicate configuration across connectors of one type is not detected.",
            "Broker choice, the Custom last-resort rule and the non-endpoint list are review guidance.",
        ],
    },
}
