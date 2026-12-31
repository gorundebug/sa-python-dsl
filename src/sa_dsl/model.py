from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .validation import Diagnostic

import re
from collections import OrderedDict
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Any, Iterable, Literal, Mapping, Sequence, TypedDict

import yaml
from .deployment import Deployment
from .visual_components import normalize_components
from .connector_bindings import normalize_connector_implementations, require_connector_fields
from .native_bindings import NativeTypeBinding, normalize_native_type_bindings, require_type_fields


class DslValidationError(ValueError):
    """An authoring error that would produce an invalid or ambiguous graph."""


class _ExplicitNull:
    def __repr__(self) -> str:
        return "NULL"


NULL = _ExplicitNull()


class _LocalModule:
    def __repr__(self) -> str:
        return "LOCAL_MODULE"


LOCAL_MODULE = _LocalModule()


@dataclass(frozen=True, slots=True)
class Package:
    path: str = ""

    def __post_init__(self) -> None:
        if self.path.startswith("/"):
            raise DslValidationError("Package.path must be relative")
        parts = self.path.split("/") if self.path else []
        if any(part in {"", ".", ".."} for part in parts):
            raise DslValidationError(
                "Package.path must contain non-empty relative path segments"
            )


ROOT_PACKAGE = Package()


class ProgrammingLanguage(str, Enum):
    GO = "GoLang"
    CPP_USERVER = "CppUserver"
    PYTHON = "Python"
    RUST = "Rust"
    TYPESCRIPT = "TypeScript"
    CPP_CORO = "CppCoro"


class Environment(str, Enum):
    UNDEFINED = ""
    LOCAL = "local"
    DEBUG = "debug"
    STAGING = "staging"
    PRODUCTION = "production"


class LogLevel(str, Enum):
    UNDEFINED = ""
    CRITICAL = "CRITICAL"
    FATAL = "FATAL"
    ERROR = "ERROR"
    WARNING = "WARNING"
    INFO = "INFO"
    DEBUG = "DEBUG"


class KubernetesWorkloadType(str, Enum):
    DEPLOYMENT = "Deployment"
    STATEFUL_SET = "StatefulSet"


class ConnectorType(str, Enum):
    HTTP = "HTTP"
    GRPC = "gRPC"
    KAFKA = "Kafka"
    CUSTOM = "Custom"
    CRON = "Cron"
    TEMPORAL = "Temporal"
    NATS = "NATS"
    JETSTREAM = "JetStream"
    RABBITMQ = "RabbitMQ"
    REDIS_STREAMS = "RedisStreams"
    PULSAR = "Pulsar"
    POSTGRESQL_BUN = "PostgreSQLBun"
    POSTGRESQL_KYSELY = "PostgreSQLKysely"
    POSTGRESQL_SQLALCHEMY = "PostgreSQLSQLAlchemy"
    POSTGRESQL_SQLX = "PostgreSQLSQLx"
    POSTGRESQL_USERVER = "PostgreSQLUserver"
    POSTGRESQL_LIBPQ = "PostgreSQLLibpq"
    S3_AWS = "S3AWS"
    S3_USERVER = "S3Userver"



class DataConnectorImplementation(str, Enum):
    UNDEFINED = ""
    AIOHTTP = "aiohttp"
    AIOKAFKA = "aiokafka"
    ASIO_GRPC = "asio/grpc"
    BOOST_BEAST_HTTP = "boost/beast-http"
    CONFLUENT_KAFKA_JAVASCRIPT = "confluent/kafka-javascript"
    CPP_LIBCRON = "cpp/libcron"
    FUNCTION = "function"
    GO_GOCRON = "go/gocron"
    GOOGLE_GRPC = "google/grpc"
    GRPC_JS = "grpc/grpc-js"
    IBM_SARAMA = "IBM/Sarama"
    LIBRDKAFKA = "librdkafka"
    NET_HTTP = "net/http"
    NODE_CRONER = "node/croner"
    NODE_HTTP = "node/http"
    PYTHON_APSCHEDULER = "python/apscheduler"
    RUST_AXUM = "rust/axum"
    RUST_CRONER = "rust/croner"
    RUST_RDKAFKA = "rust/rdkafka"
    RUST_TONIC = "rust/tonic"
    TEMPORAL_GO = "temporal/go"
    TEMPORAL_PYTHON = "temporal/python"
    TEMPORAL_TYPESCRIPT = "temporal/typescript"
    USERVER_GRPC = "userver/grpc"
    USERVER_HTTP = "userver/http"
    USERVER_KAFKA = "userver/kafka"


class StreamType(str, Enum):
    INPUT = "Input"
    SUBSTREAM = "SubStream"
    MAP = "Map"
    CONVERT = "Convert"
    FILTER = "Filter"
    JOIN = "Join"
    MULTI_JOIN = "MultiJoin"
    PROCESS = "Process"
    FLAT_MAP = "FlatMap"
    FLAT_MAP_ITERABLE = "FlatMapIterable"
    KEY_BY = "KeyBy"
    MERGE = "Merge"
    SPLIT = "Split"
    CASE = "Case"
    SINK = "Sink"
    QUERY = "Query"
    TRANSACTION = "Transaction"
    STATEMENT = "Statement"
    CALL_GROUP = "CallGroup"
    CYCLE_LINK = "CycleLink"
    ERROR = "Error"
    DELAY = "Delay"
    WHEN = "When"


class CallSemantics(str, Enum):
    INHERITED = "Inherited"
    FUNCTION_CALL = "FunctionCall"
    TASK_POOL = "TaskPool"
    PRIORITY_TASK_POOL = "PriorityTaskPool"
    PARALLEL_CALL = "ParallelCall"


class HTTPMethodType(str, Enum):
    GET = "GET"
    POST = "POST"
    PUT = "PUT"
    PATCH = "PATCH"
    DELETE = "DELETE"
    HEAD = "HEAD"
    OPTIONS = "OPTIONS"
    TRACE = "TRACE"
    CONNECT = "CONNECT"


class GrpcMethodType(str, Enum):
    NO_STREAMING = "NoStreaming"
    CLIENT_STREAMING = "ClientStreaming"
    SERVER_STREAMING = "ServerStreaming"
    BIDIRECTIONAL_STREAMING = "BidirectionalStreaming"


class JoinType(str, Enum):
    INNER = "Inner"
    LEFT = "Left"
    RIGHT = "Right"
    OUTER = "Outer"


class JoinStorageType(str, Enum):
    HASH_MAP = "HashMap"
    ROCKS_DB = "RocksDB"
    AEROSPIKE = "Aerospike"


class HashMapJoinStorageConfig(TypedDict):
    pass


class RocksDBJoinStorageConfig(TypedDict, total=False):
    path: str


class AerospikeJoinStorageConfig(TypedDict, total=False):
    hosts: str
    namespace: str
    set: str
    username: str
    password: str
    timeoutMs: int


class JoinStorageSettings(TypedDict, total=False):
    hashMap: HashMapJoinStorageConfig
    rocksdb: RocksDBJoinStorageConfig
    aerospike: AerospikeJoinStorageConfig


class VisualStyle(str, Enum):
    """Optional Process presentation metadata. See servicegen://semantics/process-visual-style."""

    READ = "read"
    REPORT = "report"
    INVOKE = "invoke"
    AUTHORIZE = "authorize"
    VERIFY = "verify"
    SELECT = "select"
    PREPARE = "prepare"
    RECORD = "record"
    RESERVE = "reserve"
    RELEASE = "release"
    ADMIT = "admit"
    RECONCILE = "reconcile"
    PUBLISH = "publish"
    AWAIT = "await"
    RETRY = "retry"
    ANALYZE = "analyze"
    ROUTE = "route"
    PURGE = "purge"
    ACCOUNT = "account"
    AUTHENTICATE = "authenticate"


class TypeDefinitionFormat(str, Enum):
    NATIVE = "Native"
    PROTOBUF = "Protobuf"
    FLAT_BUFFERS = "FlatBuffers"
    CAP_N_PROTO = "CapNProto"
    OPEN_API = "OpenAPI"


class KafkaSecurityProtocol(str, Enum):
    PLAINTEXT = "PLAINTEXT"
    SASL_PLAINTEXT = "SASL_PLAINTEXT"
    SASL_SSL = "SASL_SSL"


class KafkaSaslMechanism(str, Enum):
    PLAIN = "PLAIN"
    SCRAM_SHA_256 = "SCRAM-SHA-256"
    SCRAM_SHA_512 = "SCRAM-SHA-512"


class TemporalExecutionType(str, Enum):
    ACTIVITY = "Activity"
    WORKFLOW = "Workflow"


class ScheduleOverlapPolicy(str, Enum):
    ALLOW = "Allow"
    SKIP = "Skip"


class ScheduleMissedRunPolicy(str, Enum):
    SKIP = "Skip"
    FIRE_ONCE = "FireOnce"


class DataType(str, Enum):
    INT = "int"
    UINT = "uint"
    BYTE = "byte"
    CHAR = "char"
    BOOLEAN = "boolean"
    UNICODE_CHAR = "unicode char"
    STRING = "string"
    UNICODE_STRING = "unicode string"
    FLOAT = "float"
    DOUBLE = "double"
    INT8 = "int8"
    INT16 = "int16"
    INT32 = "int32"
    INT64 = "int64"
    UINT8 = "uint8"
    UINT16 = "uint16"
    UINT32 = "uint32"
    UINT64 = "uint64"
    ANY = "any"
    ERROR = "error"
    ARRAY = "array"
    MAP = "map"
    STRUCT = "struct"
    CUSTOM = "custom"


_IDENTIFIER = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")


def _enum_value(value: Any) -> Any:
    if isinstance(value, Enum):
        return value.value
    if isinstance(value, TypeDefinition):
        return value.key
    if isinstance(value, Module):
        return value.name
    if value is LOCAL_MODULE:
        return ""
    if isinstance(value, Package):
        return value.path
    return value


def _camel(name: str) -> str:
    if name.endswith("_"):
        name = name[:-1]
    if name == "renew_ttl":
        return "renewTTL"
    head, *tail = name.split("_")
    return head + "".join(part[:1].upper() + part[1:] for part in tail)


def _key(value: str | None, name: str) -> str:
    if value is None:
        if not name:
            raise DslValidationError(f"Cannot derive a key from {name!r}")
        value = re.sub(
            r"[^A-Za-z0-9]+([A-Za-z0-9])?",
            lambda match: match.group(1).upper() if match.group(1) else "",
            name,
        )
        value = value[:1].lower() + value[1:] or "item"
        if value[0].isdigit():
            value = "_" + value
    if not _IDENTIFIER.fullmatch(value):
        raise DslValidationError(
            f"{value!r} is not a valid graph key; use letters, digits and underscores, "
            "and do not start with a digit"
        )
    return value


def _properties(values: Mapping[str, Any]) -> dict[str, Any]:
    return {
        _camel(name): _enum_value(value)
        for name, value in values.items()
        if value is not None or value is NULL
    }


def _declare_calls(declared: list[Stream], entries: tuple[Stream, ...], method: str = "calls") -> None:
    for entry in entries:
        if not isinstance(entry, Stream):
            raise DslValidationError(f"{method}() accepts SubStream and Transaction nodes of this project")
        declared.append(entry)


def _document(values: Mapping[str, Any]) -> dict[str, Any]:
    result: dict[str, Any] = OrderedDict()
    for name, value in values.items():
        if value is NULL:
            result[name] = NULL
            continue
        if value is None:
            continue
        if isinstance(value, Enum):
            result[name] = value.value
        elif isinstance(value, Mapping):
            result[name] = _document(value)
        elif isinstance(value, (list, tuple)):
            result[name] = [
                _document(item) if isinstance(item, Mapping) else _enum_value(item)
                for item in value
            ]
        else:
            result[name] = value
    return dict(result)


def _insert_unique(collection: dict[str, Any], key: str, value: Any, kind: str) -> Any:
    if key in collection:
        raise DslValidationError(f"Duplicate {kind} key {key!r}")
    collection[key] = value
    return value


@dataclass(slots=True)
class TypeDefinition:
    key: str
    name: str
    type: DataType | str
    properties: dict[str, Any] = field(default_factory=dict)

    def to_document(self) -> dict[str, Any]:
        try:
            require_type_fields(self.properties)
        except ValueError as error:
            raise DslValidationError(str(error)) from error
        return _document(
            {"name": self.name, "type": _enum_value(self.type), **self.properties}
        )


@dataclass(slots=True)
class Module:
    key: str
    name: str
    module_path: str
    golang_version: str

    def to_document(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "modulePath": self.module_path,
            "golangVersion": self.golang_version,
        }


@dataclass(frozen=True, slots=True)
class InitializerGroup:
    name: str = ""


@dataclass(frozen=True, slots=True)
class Appearance:
    x: float | None = None
    y: float | None = None
    color: str | None = None


@dataclass(frozen=True, slots=True)
class ServiceModule:
    path: str


class ServiceLanguage:
    programming_language: ProgrammingLanguage

    def to_properties(self) -> dict[str, Any]:
        return {}


@dataclass(frozen=True, slots=True)
class Golang(ServiceLanguage):
    version: str | None = None
    programming_language = ProgrammingLanguage.GO

    def to_properties(self) -> dict[str, Any]:
        return _properties({"golang_version": self.version})


@dataclass(frozen=True, slots=True)
class CppUserver(ServiceLanguage):
    programming_language = ProgrammingLanguage.CPP_USERVER


@dataclass(frozen=True, slots=True)
class CppCoro(ServiceLanguage):
    programming_language = ProgrammingLanguage.CPP_CORO


@dataclass(frozen=True, slots=True)
class Python(ServiceLanguage):
    programming_language = ProgrammingLanguage.PYTHON


@dataclass(frozen=True, slots=True)
class Rust(ServiceLanguage):
    programming_language = ProgrammingLanguage.RUST


@dataclass(frozen=True, slots=True)
class TypeScript(ServiceLanguage):
    programming_language = ProgrammingLanguage.TYPESCRIPT


@dataclass(frozen=True, slots=True)
class HttpServer:
    host: str | None = None
    port: int | None = None

    def to_properties(self) -> dict[str, Any]:
        return _properties({"http_host": self.host, "http_port": self.port})


@dataclass(frozen=True, slots=True)
class GrpcServer:
    host: str | None = None
    port: int | None = None
    default_timeout: int | None = None

    def to_properties(self) -> dict[str, Any]:
        return _properties(
            {
                "grpc_host": self.host,
                "grpc_port": self.port,
                "default_grpc_timeout": self.default_timeout,
            }
        )


@dataclass(frozen=True, slots=True)
class Observability:
    metrics_handler: str | None = None
    status_handler: str | None = None
    startup_handler: str | None = None
    readiness_handler: str | None = None
    liveness_handler: str | None = None

    def to_properties(self) -> dict[str, Any]:
        return _properties(
            {
                "metrics_handler": self.metrics_handler,
                "status_handler": self.status_handler,
                "startup_handler": self.startup_handler,
                "readiness_handler": self.readiness_handler,
                "liveness_handler": self.liveness_handler,
            }
        )


@dataclass(frozen=True, slots=True)
class Kubernetes:
    workload_type: KubernetesWorkloadType | str | None = None

    def to_properties(self) -> dict[str, Any]:
        return _properties({"kubernetes_workload_type": self.workload_type})


@dataclass(frozen=True, slots=True)
class CronSchedule:
    expression: str
    timezone: str = "UTC"
    overlap_policy: ScheduleOverlapPolicy = ScheduleOverlapPolicy.SKIP
    missed_run_policy: ScheduleMissedRunPolicy = ScheduleMissedRunPolicy.SKIP

    def to_properties(self) -> dict[str, Any]:
        return _properties({"schedule": self.expression, "timezone": self.timezone, "overlap_policy": self.overlap_policy, "missed_run_policy": self.missed_run_policy})


@dataclass(frozen=True, slots=True)
class IntervalSchedule:
    """Process-local fixed cadence; no durable replay across service restarts."""

    milliseconds: int
    overlap_policy: ScheduleOverlapPolicy = ScheduleOverlapPolicy.SKIP
    missed_run_policy: ScheduleMissedRunPolicy = ScheduleMissedRunPolicy.SKIP

    def __post_init__(self) -> None:
        if type(self.milliseconds) is not int or not 10 <= self.milliseconds <= 86_400_000:
            raise DslValidationError("IntervalSchedule.milliseconds must be an integer from 10 to 86400000")

    def to_properties(self) -> dict[str, Any]:
        return _properties({
            "schedule": f"@every {self.milliseconds}ms",
            "timezone": "UTC",
            "overlap_policy": self.overlap_policy,
            "missed_run_policy": self.missed_run_policy,
        })


@dataclass(frozen=True, slots=True)
class TemporalSchedule:
    expression: str
    id: str
    timezone: str = "UTC"
    overlap_policy: ScheduleOverlapPolicy = ScheduleOverlapPolicy.SKIP
    missed_run_policy: ScheduleMissedRunPolicy = ScheduleMissedRunPolicy.FIRE_ONCE

    def to_properties(self) -> dict[str, Any]:
        return _properties({"schedule": self.expression, "schedule_id": self.id, "timezone": self.timezone, "overlap_policy": self.overlap_policy, "missed_run_policy": self.missed_run_policy})


@dataclass(frozen=True, slots=True)
class ActivityWorker:
    task_queue: str
    max_concurrent: int

    def to_properties(self) -> dict[str, Any]:
        return _properties({"task_queue": self.task_queue, "max_concurrent_activities": self.max_concurrent})


@dataclass(frozen=True, slots=True)
class WorkflowWorker:
    task_queue: str
    max_concurrent: int

    def to_properties(self) -> dict[str, Any]:
        return _properties({"task_queue": self.task_queue, "max_concurrent_workflow_tasks": self.max_concurrent})


@dataclass(frozen=True, slots=True)
class ActivityTimeouts:
    start_to_close: int
    heartbeat: int | None = None
    workflow_execution: int | None = None

    def to_properties(self) -> dict[str, Any]:
        return _properties({"activity_start_to_close_timeout": self.start_to_close, "activity_heartbeat_timeout": self.heartbeat, "workflow_execution_timeout": self.workflow_execution})


@dataclass(frozen=True, slots=True)
class WorkflowTimeouts:
    execution: int | None = None

    def to_properties(self) -> dict[str, Any]:
        return _properties({"workflow_execution_timeout": self.execution})


@dataclass(frozen=True, slots=True)
class RetryPolicy:
    maximum_attempts: int = 1

    def to_properties(self) -> dict[str, Any]:
        return _properties({"maximum_attempts": self.maximum_attempts})


@dataclass(frozen=True, slots=True)
class KafkaCluster:
    brokers: str
    version: str | None = None
    dial_timeout: float | None = None

    def to_properties(self) -> dict[str, Any]:
        return _properties({"brokers": self.brokers, "version": self.version, "dial_timeout": self.dial_timeout})


@dataclass(frozen=True, slots=True)
class KafkaSecurity:
    protocol: KafkaSecurityProtocol
    mechanism: KafkaSaslMechanism | None = None
    username: str | None = None
    password: str | None = None

    def to_properties(self) -> dict[str, Any]:
        return _properties({"security_protocol": self.protocol, "sasl_mechanism": self.mechanism, "username": self.username, "password": self.password})


@dataclass(frozen=True, slots=True)
class LocalType:
    pass


@dataclass(slots=True)
class Function:
    name: str
    package: Package = ROOT_PACKAGE
    description: str = ""
    initializer_group: InitializerGroup = field(default_factory=InitializerGroup)
    module: Module | _LocalModule | None = None
    public: bool | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.package, Package):
            raise DslValidationError("Function.package must be a Package")
        if (
            self.module is not None
            and self.module is not LOCAL_MODULE
            and not isinstance(self.module, Module)
        ):
            raise DslValidationError(
                "Function.module must be a Module, LOCAL_MODULE, or None"
            )

    def to_properties(self) -> dict[str, Any]:
        return _properties(
            {
                "function_name": self.name,
                "function_package": self.package.path,
                "function_description": self.description,
                "function_initializer_group": self.initializer_group.name,
                "function_module": self.module,
                "public_function": self.public,
            }
        )


@dataclass(slots=True)
class Pool:
    key: str
    name: str
    executors_count: int
    queue_capacity: int | None = None

    def to_document(self) -> dict[str, Any]:
        return _document(
            {
                "name": self.name,
                "executorsCount": self.executors_count,
                "queueCapacity": self.queue_capacity,
            }
        )


@dataclass(slots=True)
class Component:
    """A named repeated graph fragment, never a runtime execution wrapper.

    Register concrete repetitions after declaring streams and their connections.
    Each repetition remains independent; no occurrence identity is generated.
    """

    key: str
    name: str
    service: Service
    description: str | None = None
    fragments: list[tuple[tuple[Stream, ...], Appearance]] = field(default_factory=list)

    def fragment(self, *streams: Stream, appearance: Appearance | None = None) -> None:
        """Add one concrete, non-overlapping repetition of this component."""
        if not streams:
            raise DslValidationError("A component fragment must contain at least one stream")
        if appearance is not None and not isinstance(appearance, Appearance):
            raise DslValidationError("Fragment appearance must be an Appearance")
        if self.service.components.get(self.key) is not self:
            raise DslValidationError("Component must be registered in its service")
        occupied = {id(stream) for component in self.service.components.values()
                    for members, _ in component.fragments for stream in members}
        for stream in streams:
            if (not isinstance(stream, Stream) or stream.service is not self.service
                    or self.service.pipelines.get(stream.pipeline.key) is not stream.pipeline
                    or stream.pipeline.streams.get(stream.key) is not stream):
                raise DslValidationError("Component streams must be registered in its service")
            if id(stream) in occupied:
                raise DslValidationError("Component fragments must not overlap or nest")
            occupied.add(id(stream))
        point = appearance or Appearance()
        if point.color is not None:
            raise DslValidationError("Fragment appearance supports position only")
        self.fragments.append((tuple(streams), point))

    def to_document(self) -> dict[str, Any]:
        fragments = []
        for members, appearance in self.fragments:
            for stream in members:
                if (stream.service is not self.service
                        or self.service.pipelines.get(stream.pipeline.key) is not stream.pipeline
                        or stream.pipeline.streams.get(stream.key) is not stream):
                    raise DslValidationError("Unknown or foreign component stream")
            fragment = {"streams": [[stream.pipeline.key, stream.key] for stream in members]}
            position = {axis: getattr(appearance, axis) for axis in ("x", "y") if getattr(appearance, axis) is not None}
            if position:
                fragment["position"] = position
            fragments.append(fragment)
        return {"name": self.name, "fragments": fragments,
                **({"description": self.description} if self.description else {})}


@dataclass(slots=True)
class Pipeline:
    key: str
    name: str
    service: Service
    streams: dict[str, Stream] = field(default_factory=dict)

    def _stream(
        self,
        name: str,
        stream_type: StreamType | str,
        *,
        source: Stream | None = None,
        sources: Sequence[Stream] = (),
        endpoint: Endpoint | None = None,
        value_type: TypeDefinition | None = None,
        key_type: TypeDefinition | None = None,
        function: Function | None = None,
        appearance: Appearance | None = None,
        **properties: Any,
    ) -> Stream:
        if appearance is not None and not isinstance(appearance, Appearance):
            raise DslValidationError("Stream appearance must be an Appearance")
        stream_key = _key(None, name)
        all_streams = {
            item.key
            for pipeline in self.service.pipelines.values()
            for item in pipeline.streams.values()
        }
        if stream_key in all_streams:
            raise DslValidationError(
                f"Duplicate stream key {stream_key!r} in service {self.service.key!r}"
            )
        dependencies = ([source] if source else []) + list(sources)
        if any(item.service is not self.service for item in dependencies):
            raise DslValidationError("A stream source must belong to the same service")
        stream = Stream(
            key=stream_key,
            name=name,
            type=str(_enum_value(stream_type)),
            service=self.service,
            pipeline=self,
            source=source,
            sources=list(sources),
            endpoint=endpoint,
            function=function,
            appearance=appearance or Appearance(),
            properties=_properties(
                {
                    "value_type": value_type,
                    "key_type": key_type,
                    **(function.to_properties() if function else {}),
                    **properties,
                }
            ),
        )
        self.streams[stream.key] = stream
        return stream

    def input(
        self,
        name: str,
        *,
        endpoint: Endpoint,
        value_type: TypeDefinition | None = None,
        source: Stream | None = None,
        sources: Sequence[Stream] = (),
        appearance: Appearance | None = None,
    ) -> Stream:
        return self._stream(
            name,
            StreamType.INPUT,
            endpoint=endpoint,
            value_type=value_type,
            source=source,
            sources=sources,
            appearance=appearance,
        )

    def substream(
        self,
        name: str,
        *,
        value_type: TypeDefinition,
        source: Stream | None = None,
        appearance: Appearance | None = None,
    ) -> Stream:
        """Declare a service-local callable entry, without a transport endpoint.

        Connect the body with ordinary stream edges. Its final result producer
        connects back to this entry through ``source`` or ``result >> entry``.
        The entry value_type describes the argument, not the returned values.
        """
        return self._stream(
            name,
            StreamType.SUBSTREAM,
            value_type=value_type,
            source=source,
            appearance=appearance,
        )

    def transaction(
        self,
        name: str,
        *,
        endpoint: Endpoint,
        value_type: TypeDefinition,
        source: Stream | None = None,
        appearance: Appearance | None = None,
    ) -> Stream:
        """Declare a callable entry whose body runs inside one transaction.

        It is called and returns its result as a SubStream does. The endpoint
        selects the connector and the transaction options. The caller's
        collector decides to commit or to roll back.
        """
        return self._stream(
            name,
            StreamType.TRANSACTION,
            endpoint=endpoint,
            value_type=value_type,
            source=source,
            appearance=appearance,
        )

    def statement(
        self,
        name: str,
        *,
        query_operation: str,
        function: Function,
        value_type: TypeDefinition,
        source: Stream | None = None,
        appearance: Appearance | None = None,
    ) -> Stream:
        """Execute one operation on the connection of the current transaction.

        It has no endpoint: the connector is that of the innermost transaction
        that is open when the message arrives.
        """
        return self._stream(
            name,
            StreamType.STATEMENT,
            function=function,
            value_type=value_type,
            source=source,
            appearance=appearance,
            query_operation=query_operation,
        )

    def call_group(
        self,
        name: str,
        *,
        call_mode: str,
        timeout: int,
        function: Function,
        value_type: TypeDefinition,
        source: Stream | None = None,
        stop_early: bool = False,
        appearance: Appearance | None = None,
    ) -> Stream:
        """Call several SubStreams and pass all their results to one function.

        List the entries with ``group.calls(first, second)``: the operator calls
        them itself. ``call_mode`` is ``"Parallel"`` or ``"Sequential"``.
        ``timeout`` limits the whole group, in milliseconds. With ``stop_early``
        the function gets a method ``Done`` that is asked after every finished
        call and may end the group; the condition is business code.
        """
        return self._stream(
            name,
            StreamType.CALL_GROUP,
            function=function,
            value_type=value_type,
            source=source,
            appearance=appearance,
            call_mode=call_mode,
            timeout=timeout,
            stop_early=stop_early or None,
        )

    def map(
        self,
        name: str,
        *,
        function: Function,
        value_type: TypeDefinition | None = None,
        source: Stream | None = None,
        appearance: Appearance | None = None,
    ) -> Stream:
        return self._stream(
            name,
            StreamType.MAP,
            function=function,
            value_type=value_type,
            source=source,
            appearance=appearance,
        )

    def convert(
        self,
        name: str,
        *,
        value_type: TypeDefinition,
        source: Stream | None = None,
        appearance: Appearance | None = None,
    ) -> Stream:
        return self._stream(name, StreamType.CONVERT, value_type=value_type, source=source, appearance=appearance)

    def filter(
        self,
        name: str,
        *,
        function: Function,
        source: Stream | None = None,
        appearance: Appearance | None = None,
    ) -> Stream:
        return self._stream(
            name, StreamType.FILTER, function=function, source=source, appearance=appearance
        )

    def join(
        self,
        name: str,
        *,
        function: Function,
        join_type: JoinType,
        join_storage: JoinStorageType,
        ttl: int,
        value_type: TypeDefinition | None = None,
        join_storage_config: JoinStorageSettings | None = None,
        renew_ttl: bool | None = None,
        source: Stream | None = None,
        sources: Sequence[Stream] = (),
        appearance: Appearance | None = None,
    ) -> Stream:
        return self._stream(
            name,
            StreamType.JOIN,
            function=function,
            value_type=value_type,
            source=source,
            sources=sources,
            appearance=appearance,
            join_type=join_type,
            join_storage=join_storage,
            join_storage_config=join_storage_config,
            ttl=ttl,
            renew_ttl=renew_ttl,
        )

    def multi_join(
        self,
        name: str,
        *,
        function: Function,
        join_storage: JoinStorageType,
        ttl: int,
        value_type: TypeDefinition | None = None,
        join_storage_config: JoinStorageSettings | None = None,
        renew_ttl: bool | None = None,
        source: Stream | None = None,
        sources: Sequence[Stream] = (),
        appearance: Appearance | None = None,
    ) -> Stream:
        return self._stream(
            name,
            StreamType.MULTI_JOIN,
            function=function,
            value_type=value_type,
            source=source,
            sources=sources,
            appearance=appearance,
            join_storage=join_storage,
            join_storage_config=join_storage_config,
            ttl=ttl,
            renew_ttl=renew_ttl,
        )

    def process(
        self,
        name: str,
        *,
        function: Function,
        visual_style: VisualStyle | None = None,
        value_type: TypeDefinition | None = None,
        source: Stream | None = None,
        appearance: Appearance | None = None,
    ) -> Stream:
        return self._stream(
            name,
            StreamType.PROCESS,
            function=function,
            source=source,
            appearance=appearance,
            visual_style=visual_style,
            value_type=value_type,
        )

    def delay(
        self,
        name: str,
        *,
        function: Function,
        duration: int,
        source: Stream | None = None,
        appearance: Appearance | None = None,
    ) -> Stream:
        return self._stream(
            name,
            StreamType.DELAY,
            function=function,
            source=source,
            appearance=appearance,
            duration=duration,
        )

    def flat_map(
        self,
        name: str,
        *,
        function: Function,
        value_type: TypeDefinition | None = None,
        source: Stream | None = None,
        appearance: Appearance | None = None,
    ) -> Stream:
        return self._stream(
            name,
            StreamType.FLAT_MAP,
            function=function,
            value_type=value_type,
            source=source,
            appearance=appearance,
        )

    def flat_map_iterable(
        self,
        name: str,
        *,
        value_type: TypeDefinition | None = None,
        source: Stream | None = None,
        appearance: Appearance | None = None,
    ) -> Stream:
        return self._stream(
            name,
            StreamType.FLAT_MAP_ITERABLE,
            value_type=value_type,
            source=source,
            appearance=appearance,
        )

    def key_by(
        self,
        name: str,
        *,
        function: Function,
        key_type: TypeDefinition,
        value_type: TypeDefinition | None = None,
        source: Stream | None = None,
        appearance: Appearance | None = None,
    ) -> Stream:
        return self._stream(
            name,
            StreamType.KEY_BY,
            function=function,
            key_type=key_type,
            value_type=value_type,
            source=source,
            appearance=appearance,
        )

    def merge(
        self, name: str, *, sources: Sequence[Stream] = (), appearance: Appearance | None = None
    ) -> Stream:
        return self._stream(name, StreamType.MERGE, sources=sources, appearance=appearance)

    def split(
        self, name: str, *, source: Stream | None = None, appearance: Appearance | None = None
    ) -> Stream:
        return self._stream(name, StreamType.SPLIT, source=source, appearance=appearance)

    def case(
        self,
        name: str,
        *,
        function: Function,
        source: Stream | None = None,
        appearance: Appearance | None = None,
    ) -> Stream:
        return self._stream(
            name, StreamType.CASE, function=function, source=source, appearance=appearance
        )

    def sink(
        self,
        name: str,
        *,
        endpoint: Endpoint,
        value_type: TypeDefinition | None = None,
        source: Stream | None = None,
        appearance: Appearance | None = None,
    ) -> Stream:
        return self._stream(
            name,
            StreamType.SINK,
            endpoint=endpoint,
            value_type=value_type,
            source=source,
            appearance=appearance,
        )

    def query(
        self,
        name: str,
        *,
        endpoint: Endpoint,
        value_type: TypeDefinition | None = None,
        source: Stream | None = None,
        appearance: Appearance | None = None,
    ) -> Stream:
        return self._stream(
            name,
            StreamType.QUERY,
            endpoint=endpoint,
            value_type=value_type,
            source=source,
            appearance=appearance,
        )

    def cycle_link(
        self, name: str, *, source: Stream | None = None, appearance: Appearance | None = None
    ) -> Stream:
        return self._stream(name, StreamType.CYCLE_LINK, source=source, appearance=appearance)

    def error(
        self,
        name: str,
        *,
        value_type: TypeDefinition | None = None,
        source: Stream | None = None,
        appearance: Appearance | None = None,
    ) -> Stream:
        return self._stream(
            name,
            StreamType.ERROR,
            value_type=value_type,
            source=source,
            appearance=appearance,
        )

    def when(
        self,
        name: str,
        *,
        value_type: TypeDefinition | None = None,
        source: Stream | None = None,
        appearance: Appearance | None = None,
    ) -> Stream:
        return self._stream(
            name, StreamType.WHEN, value_type=value_type, source=source, appearance=appearance
        )


@dataclass(slots=True)
class Endpoint:
    key: str
    name: str
    connector: Connector
    function: Function
    properties: dict[str, Any] = field(default_factory=dict)
    declared_calls: list[Stream] = field(default_factory=list)

    @property
    def function_name(self) -> str:
        return self.function.name

    def calls(self, *entries: Stream) -> Endpoint:
        """Declare which SubStreams and Transactions the handler of this endpoint may call.

        An entry must belong to a service that uses the endpoint. The declaration
        adds a typed field, named after the entry, to that handler's Dependencies.
        """
        _declare_calls(self.declared_calls, entries)
        return self

    def to_document(self) -> dict[str, Any]:
        return _document(
            {
                "name": self.name,
                "calls": [entry.key for entry in self.declared_calls] or None,
                **self.function.to_properties(),
                **self.properties,
            }
        )


@dataclass(slots=True)
class Connector:
    key: str
    name: str
    type: str
    properties: dict[str, Any] = field(default_factory=dict)
    endpoints: dict[str, Endpoint] = field(default_factory=dict)

    def _endpoint(
        self,
        name: str,
        *,
        function: Function,
        **properties: Any,
    ) -> Endpoint:
        endpoint_key = _key(None, name)
        endpoint = Endpoint(
            key=endpoint_key,
            name=name,
            connector=self,
            function=function,
            properties=_properties(properties),
        )
        return _insert_unique(self.endpoints, endpoint_key, endpoint, "endpoint")

    def to_document(self) -> dict[str, Any]:
        try:
            require_connector_fields(self.properties)
            normalize_connector_implementations(self.properties.get("implementations"))
        except ValueError as error:
            raise DslValidationError(str(error)) from error
        return _document(
            {
                "name": self.name,
                "type": self.type,
                **self.properties,
                "endpoints": {
                    key: endpoint.to_document()
                    for key, endpoint in self.endpoints.items()
                },
            }
        )


class HttpConnector(Connector):
    def _route(
        self,
        name: str,
        *,
        function: Function,
        method: HTTPMethodType,
        path: str,
        tracing_enabled: bool | None = None,
    ) -> Endpoint:
        return self._endpoint(
            name,
            function=function,
            http_method_type=method,
            path=path,
            tracing_enabled=tracing_enabled,
        )

    def get(self, name: str, *, function: Function, path: str, tracing_enabled: bool | None = None) -> Endpoint:
        return self._route(name, function=function, method=HTTPMethodType.GET, path=path, tracing_enabled=tracing_enabled)

    def post(self, name: str, *, function: Function, path: str, tracing_enabled: bool | None = None) -> Endpoint:
        return self._route(name, function=function, method=HTTPMethodType.POST, path=path, tracing_enabled=tracing_enabled)

    def put(self, name: str, *, function: Function, path: str, tracing_enabled: bool | None = None) -> Endpoint:
        return self._route(name, function=function, method=HTTPMethodType.PUT, path=path, tracing_enabled=tracing_enabled)

    def patch(self, name: str, *, function: Function, path: str, tracing_enabled: bool | None = None) -> Endpoint:
        return self._route(name, function=function, method=HTTPMethodType.PATCH, path=path, tracing_enabled=tracing_enabled)

    def delete(self, name: str, *, function: Function, path: str, tracing_enabled: bool | None = None) -> Endpoint:
        return self._route(name, function=function, method=HTTPMethodType.DELETE, path=path, tracing_enabled=tracing_enabled)

    def head(self, name: str, *, function: Function, path: str, tracing_enabled: bool | None = None) -> Endpoint:
        return self._route(name, function=function, method=HTTPMethodType.HEAD, path=path, tracing_enabled=tracing_enabled)

    def options(self, name: str, *, function: Function, path: str, tracing_enabled: bool | None = None) -> Endpoint:
        return self._route(name, function=function, method=HTTPMethodType.OPTIONS, path=path, tracing_enabled=tracing_enabled)

    def trace(self, name: str, *, function: Function, path: str, tracing_enabled: bool | None = None) -> Endpoint:
        return self._route(name, function=function, method=HTTPMethodType.TRACE, path=path, tracing_enabled=tracing_enabled)

    def connect(self, name: str, *, function: Function, path: str, tracing_enabled: bool | None = None) -> Endpoint:
        return self._route(name, function=function, method=HTTPMethodType.CONNECT, path=path, tracing_enabled=tracing_enabled)


class GrpcConnector(Connector):
    def _method(
        self,
        name: str,
        *,
        function: Function,
        method_type: GrpcMethodType,
        method_name: str | None = None,
        tracing_enabled: bool | None = None,
    ) -> Endpoint:
        return self._endpoint(
            name,
            function=function,
            grpc_method_type=method_type,
            method_name=method_name or function.name,
            tracing_enabled=tracing_enabled,
        )

    def unary_method(self, name: str, *, function: Function, method_name: str | None = None, tracing_enabled: bool | None = None) -> Endpoint:
        return self._method(name, function=function, method_type=GrpcMethodType.NO_STREAMING, method_name=method_name, tracing_enabled=tracing_enabled)

    def client_streaming_method(self, name: str, *, function: Function, method_name: str | None = None, tracing_enabled: bool | None = None) -> Endpoint:
        return self._method(name, function=function, method_type=GrpcMethodType.CLIENT_STREAMING, method_name=method_name, tracing_enabled=tracing_enabled)

    def server_streaming_method(self, name: str, *, function: Function, method_name: str | None = None, tracing_enabled: bool | None = None) -> Endpoint:
        return self._method(name, function=function, method_type=GrpcMethodType.SERVER_STREAMING, method_name=method_name, tracing_enabled=tracing_enabled)

    def bidirectional_streaming_method(self, name: str, *, function: Function, method_name: str | None = None, tracing_enabled: bool | None = None) -> Endpoint:
        return self._method(name, function=function, method_type=GrpcMethodType.BIDIRECTIONAL_STREAMING, method_name=method_name, tracing_enabled=tracing_enabled)


class KafkaConnector(Connector):
    def topic(
        self,
        name: str,
        *,
        function: Function,
        topic: str,
        enabled: bool = True,
        tracing_enabled: bool | None = None,
        create_topic: bool | None = None,
        partitions: int | None = None,
        consumer_group: str | None = None,
        replication_factor: int | None = None,
        use_partitioner: bool | None = None,
    ) -> Endpoint:
        return self._endpoint(
            name,
            function=function,
            topic=topic,
            enabled=enabled,
            tracing_enabled=tracing_enabled,
            create_topic=create_topic,
            partitions=partitions,
            consumer_group=consumer_group,
            replication_factor=replication_factor,
            use_partitioner=use_partitioner,
        )


class NATSConnector(Connector):
    def subject(
        self, name: str, *, function: Function, subject: str,
        queue_group: str | None = None, enabled: bool = True,
        tracing_enabled: bool | None = None,
    ) -> Endpoint:
        """Core pub/sub; queue groups apply only to Input endpoints, without ACKs."""
        return self._endpoint(
            name, function=function, subject=subject, queue_group=queue_group,
            enabled=enabled, tracing_enabled=tracing_enabled,
        )


class JetStreamConnector(Connector):
    def subject(
        self, name: str, *, function: Function, subject: str, stream_name: str,
        durable_name: str | None = None, create_stream: bool | None = None,
        create_consumer: bool | None = None, enabled: bool = True,
        tracing_enabled: bool | None = None,
    ) -> Endpoint:
        """Durable pub/sub; Input requires a pull consumer with explicit ACKs.

        Omitted creation flags mean existing resources only. No implicit provisioning.
        """
        return self._endpoint(
            name, function=function, subject=subject, stream_name=stream_name,
            durable_name=durable_name, create_stream=create_stream,
            create_consumer=create_consumer, enabled=enabled,
            tracing_enabled=tracing_enabled,
        )


class PulsarConnector(Connector):
    def endpoint(
        self, name: str, *, function: Function, topic: str,
        subscription_name: str | None = None,
        subscription_type: Literal["Shared", "Exclusive", "Failover"] | None = None,
        create_topic: bool | None = None, partitions: int | None = None,
        create_subscription: bool | None = None,
        subscription_initial_position: Literal["Earliest", "Latest"] | None = None,
        receiver_queue_size: int | None = None,
        negative_ack_redelivery_delay_ms: int | None = None,
        publisher_max_in_flight: int | None = None,
        enabled: bool = True, tracing_enabled: bool | None = None,
    ) -> Endpoint:
        """Persistent Pulsar topic. ACK is explicit; Done never settles a delivery.

        Creation is opt-in. Tenant/namespace and disabled auto-creation policies
        must already exist; initial position never resets an existing subscription.
        """
        return self._endpoint(
            name, function=function, topic=topic, subscription_name=subscription_name,
            subscription_type=subscription_type, create_topic=create_topic, partitions=partitions,
            create_subscription=create_subscription,
            subscription_initial_position=subscription_initial_position,
            receiver_queue_size=receiver_queue_size,
            negative_ack_redelivery_delay_ms=negative_ack_redelivery_delay_ms,
            publisher_max_in_flight=publisher_max_in_flight,
            enabled=enabled, tracing_enabled=tracing_enabled,
        )


class RedisStreamsConnector(Connector):
    def endpoint(
        self, name: str, *, function: Function, stream_key: str,
        consumer_group: str | None = None, consumer_name: str | None = None,
        create_consumer_group: bool | None = None, group_start_id: str | None = None,
        read_count: int | None = None, read_block_ms: int | None = None,
        claim_idle_ms: int | None = None, claim_interval_ms: int | None = None,
        create_stream: bool | None = None, publisher_max_in_flight: int | None = None,
        enabled: bool = True, tracing_enabled: bool | None = None,
    ) -> Endpoint:
        """Standalone Redis stream; explicit XACK is independent of request completion.

        Group creation and sink stream creation are opt-in. Reclaim may duplicate
        processing; it does not fence a previous worker's business side effects.
        """
        return self._endpoint(
            name, function=function, stream_key=stream_key, consumer_group=consumer_group,
            consumer_name=consumer_name, create_consumer_group=create_consumer_group,
            group_start_id=group_start_id, read_count=read_count, read_block_ms=read_block_ms,
            claim_idle_ms=claim_idle_ms, claim_interval_ms=claim_interval_ms,
            create_stream=create_stream, publisher_max_in_flight=publisher_max_in_flight,
            enabled=enabled, tracing_enabled=tracing_enabled,
        )


class RabbitMQConnector(Connector):
    def endpoint(
        self, name: str, *, function: Function,
        queue_name: str | None = None, exchange_name: str | None = None,
        routing_key: str | None = None, queue_type: Literal["quorum", "classic"] | None = None,
        exchange_type: Literal["direct", "topic", "fanout"] | None = None, create_queue: bool | None = None,
        create_exchange: bool | None = None, create_binding: bool | None = None,
        consumer_credits: int | None = None, publisher_max_in_flight: int | None = None,
        enabled: bool = True, tracing_enabled: bool | None = None,
    ) -> Endpoint:
        """AMQP 1.0 queue input or queue/exchange output with explicit settlement.

        Resource creation is opt-in. Completing a request does not accept a delivery.
        consumer_credits applies to inputs; publisher_max_in_flight to outputs.
        """
        return self._endpoint(
            name, function=function, queue_name=queue_name, exchange_name=exchange_name,
            routing_key=routing_key, queue_type=queue_type, exchange_type=exchange_type,
            create_queue=create_queue, create_exchange=create_exchange,
            create_binding=create_binding, consumer_credits=consumer_credits,
            publisher_max_in_flight=publisher_max_in_flight, enabled=enabled,
            tracing_enabled=tracing_enabled,
        )


class CronConnector(Connector):
    def schedule(
        self,
        name: str,
        *,
        function: Function,
        trigger: CronSchedule | IntervalSchedule,
        enabled: bool = True,
        tracing_enabled: bool | None = None,
    ) -> Endpoint:
        if not isinstance(trigger, (CronSchedule, IntervalSchedule)):
            raise DslValidationError("Cron trigger must be a CronSchedule or IntervalSchedule")
        return self._endpoint(
            name,
            function=function,
            enabled=enabled,
            tracing_enabled=tracing_enabled,
            **trigger.to_properties(),
        )


class TemporalConnector(Connector):
    def activity(
        self,
        name: str,
        *,
        function: Function,
        worker: ActivityWorker,
        timeouts: ActivityTimeouts,
        retry: RetryPolicy | None = None,
        schedule: TemporalSchedule | None = None,
        enabled: bool = True,
    ) -> Endpoint:
        if not isinstance(worker, ActivityWorker):
            raise DslValidationError("Temporal Activity worker must be an ActivityWorker")
        if not isinstance(timeouts, ActivityTimeouts):
            raise DslValidationError("Temporal Activity timeouts must be ActivityTimeouts")
        if retry is not None and not isinstance(retry, RetryPolicy):
            raise DslValidationError("Temporal retry must be a RetryPolicy")
        if schedule is not None and not isinstance(schedule, TemporalSchedule):
            raise DslValidationError("Temporal schedule must be a TemporalSchedule")
        schedule_properties = schedule.to_properties() if schedule else _properties({
            "schedule": "", "schedule_id": "", "timezone": "UTC",
            "overlap_policy": ScheduleOverlapPolicy.SKIP,
            "missed_run_policy": ScheduleMissedRunPolicy.FIRE_ONCE,
        })
        return self._endpoint(
            name,
            function=function,
            temporal_execution_type=TemporalExecutionType.ACTIVITY,
            enabled=enabled,
            **worker.to_properties(),
            **timeouts.to_properties(),
            **(retry or RetryPolicy()).to_properties(),
            **schedule_properties,
        )

    def workflow(
        self,
        name: str,
        *,
        function: Function,
        worker: WorkflowWorker,
        timeouts: WorkflowTimeouts | None = None,
        retry: RetryPolicy | None = None,
        schedule: TemporalSchedule | None = None,
        enabled: bool = True,
        tracing_enabled: bool | None = None,
    ) -> Endpoint:
        if not isinstance(worker, WorkflowWorker):
            raise DslValidationError("Temporal Workflow worker must be a WorkflowWorker")
        if timeouts is not None and not isinstance(timeouts, WorkflowTimeouts):
            raise DslValidationError("Temporal Workflow timeouts must be WorkflowTimeouts")
        if retry is not None and not isinstance(retry, RetryPolicy):
            raise DslValidationError("Temporal retry must be a RetryPolicy")
        if schedule is not None and not isinstance(schedule, TemporalSchedule):
            raise DslValidationError("Temporal schedule must be a TemporalSchedule")
        schedule_properties = schedule.to_properties() if schedule else _properties({
            "schedule": "", "schedule_id": "", "timezone": "UTC",
            "overlap_policy": ScheduleOverlapPolicy.SKIP,
            "missed_run_policy": ScheduleMissedRunPolicy.FIRE_ONCE,
        })
        return self._endpoint(
            name,
            function=function,
            temporal_execution_type=TemporalExecutionType.WORKFLOW,
            enabled=enabled,
            tracing_enabled=tracing_enabled,
            **worker.to_properties(),
            **(timeouts or WorkflowTimeouts()).to_properties(),
            **(retry or RetryPolicy()).to_properties(),
            **schedule_properties,
        )


class PostgreSQLConnector(Connector):
    def endpoint(
        self, name: str, *, function: Function, query_operation: str = "Rows",
        sql_file: str | None = None, fetch_size: int = 256,
        enabled: bool = True,
    ) -> Endpoint:
        return self._endpoint(name, function=function, query_operation=query_operation,
                              sql_file=sql_file, fetch_size=fetch_size, enabled=enabled)

    def transaction_endpoint(
        self, name: str, *, function: Function,
        isolation_level: str | None = None, read_only: bool | None = None,
        enabled: bool = True,
    ) -> Endpoint:
        """Options of a transaction. Without isolation_level the database default applies."""
        return self._endpoint(name, function=function, query_operation="Transaction",
                              isolation_level=isolation_level, read_only=read_only, enabled=enabled)


class S3Connector(Connector):
    def endpoint(
        self, name: str, *, function: Function, query_operation: str,
        bucket: str | None = None, fetch_size: int = 256,
        enabled: bool = True,
    ) -> Endpoint:
        return self._endpoint(name, function=function, query_operation=query_operation,
                              bucket=bucket, fetch_size=fetch_size, enabled=enabled)


class CustomConnector(Connector):
    def endpoint(
        self, name: str, *, function: Function, enabled: bool = True,
        tracing_enabled: bool | None = None
    ) -> Endpoint:
        return self._endpoint(
            name, function=function, enabled=enabled, tracing_enabled=tracing_enabled
        )


@dataclass(slots=True)
class Stream:
    key: str
    name: str
    type: str
    service: Service
    pipeline: Pipeline
    source: Stream | None = None
    sources: list[Stream] = field(default_factory=list)
    endpoint: Endpoint | None = None
    function: Function | None = None
    error_stream: Stream | None = None
    appearance: Appearance = field(default_factory=Appearance)
    properties: dict[str, Any] = field(default_factory=dict)
    declared_calls: list[Stream] = field(default_factory=list)
    declared_requests: list[Stream] = field(default_factory=list)

    def __rshift__(self, target: Stream) -> Stream:
        if not isinstance(target, Stream):
            return NotImplemented
        if target.service is not self.service:
            raise DslValidationError(
                "Connected streams must belong to the same service"
            )
        target.source = self
        return target

    def __lshift__(self, source: Stream) -> Stream:
        if not isinstance(source, Stream):
            return NotImplemented
        if source.service is not self.service:
            raise DslValidationError(
                "All stream sources must belong to the same service"
            )
        self.sources.append(source)
        return self

    def __or__(self, error_stream: Stream) -> Stream:
        self.on_error(error_stream)
        return error_stream

    def from_sources(self, *sources: Stream) -> Stream:
        if any(source.service is not self.service for source in sources):
            raise DslValidationError(
                "All stream sources must belong to the same service"
            )
        self.sources = list(sources)
        return self

    def on_error(self, error_stream: Stream) -> Stream:
        if error_stream.service is not self.service:
            raise DslValidationError("An error stream must belong to the same service")
        if error_stream.type != StreamType.ERROR.value:
            raise DslValidationError("on_error() target must be an Error stream")
        self.error_stream = error_stream
        return self

    def calls(self, *entries: Stream) -> Stream:
        """Declare which SubStreams and Transactions the business function of this node may call.

        This is a dependency, not dataflow: it adds a typed field, named after the
        entry, to the function's Dependencies and lets validation follow the call.
        """
        _declare_calls(self.declared_calls, entries)
        return self

    def requests(self, *entries: Stream) -> Stream:
        """Let the function of a CallGroup build the argument of these calls.

        A call whose argument type differs from the input of the group always has
        such a method. Name here only the calls of the same type that need one.
        """
        _declare_calls(self.declared_requests, entries, "requests")
        return self

    def function_call(
        self,
        target: Stream,
        *,
        order: int | None = None,
    ) -> Link:
        return self.service._link(
            self,
            target,
            call_semantics=CallSemantics.FUNCTION_CALL,
            order=order,
        )

    def task_pool_call(
        self,
        target: Stream,
        *,
        pool: Pool,
        order: int | None = None,
    ) -> Link:
        return self.service._link(
            self,
            target,
            call_semantics=CallSemantics.TASK_POOL,
            pool=pool,
            order=order,
        )

    def priority_task_pool_call(
        self,
        target: Stream,
        *,
        pool: Pool,
        priority: int,
        order: int | None = None,
    ) -> Link:
        return self.service._link(
            self,
            target,
            call_semantics=CallSemantics.PRIORITY_TASK_POOL,
            pool=pool,
            order=order,
            priority=priority,
        )

    def parallel_call(self, target: Stream, *, order: int | None = None) -> Link:
        return self.service._link(
            self,
            target,
            call_semantics=CallSemantics.PARALLEL_CALL,
            order=order,
        )

    def ordered_call(self, target: Stream, *, order: int) -> Link:
        return self.service._link(self, target, order=order)

    def to_document(self) -> dict[str, Any]:
        return _document(
            {
                "name": self.name,
                "type": self.type,
                "source": self.source.key if self.source else None,
                "sources": (
                    [source.key for source in self.sources] if self.sources else None
                ),
                "endpoint": self.endpoint.key if self.endpoint else None,
                "errorStream": self.error_stream.key if self.error_stream else None,
                "calls": [entry.key for entry in self.declared_calls] or None,
                "requests": [entry.key for entry in self.declared_requests] or None,
                **self.properties,
            }
        )


@dataclass(slots=True)
class Link:
    key: str
    source: Stream
    target: Stream
    properties: dict[str, Any] = field(default_factory=dict)

    def to_document(self) -> dict[str, Any]:
        return _document(
            {"from": self.source.key, "to": self.target.key, **self.properties}
        )


@dataclass(slots=True)
class Service:
    key: str
    name: str
    programming_language: str
    module_path: str
    appearance: Appearance = field(default_factory=Appearance)
    properties: dict[str, Any] = field(default_factory=dict)
    pipelines: dict[str, Pipeline] = field(default_factory=dict)
    links: dict[str, Link] = field(default_factory=dict)
    components: dict[str, Component] = field(default_factory=dict)

    def component(self, name: str, *, description: str | None = None) -> Component:
        component_key = _key(None, name)
        value = Component(component_key, name, self, description)
        normalize_components({"version": 2, "groups": {component_key: value.to_document()}}, {})
        return _insert_unique(self.components, component_key, value, "component")

    def pipeline(self, name: str) -> Pipeline:
        pipeline_key = _key(None, name)
        value = Pipeline(pipeline_key, name, self)
        return _insert_unique(self.pipelines, pipeline_key, value, "pipeline")

    def _link(
        self,
        source: Stream,
        target: Stream,
        *,
        call_semantics: CallSemantics | str | None = CallSemantics.INHERITED,
        order: int | None = None,
        pool: Pool | None = None,
        priority: int | None = None,
    ) -> Link:
        if source.service is not self or target.service is not self:
            raise DslValidationError(
                "Both ends of a persisted link must belong to this service"
            )
        if target.source is not source and source not in target.sources:
            raise DslValidationError(
                f"Cannot configure link {source.key!r} -> {target.key!r}: "
                "create the graph connection with >> or << first"
            )
        if order is not None:
            if source.type != StreamType.SPLIT.value:
                raise DslValidationError("order is only supported on outgoing Split links")
            if type(order) is not int or order <= 0:
                raise DslValidationError("Split link order must be a positive integer")
            if any(link.source is source and link.properties.get("order") == order for link in self.links.values()):
                raise DslValidationError(f"duplicate Split link order {order}")
        link_key = f"{source.key}_{target.key}"
        if not link_key.strip():
            raise DslValidationError("A persisted link key must not be empty")
        pool_name = pool.name if pool is not None else None
        link = Link(
            key=link_key,
            source=source,
            target=target,
            properties=_properties(
                {
                    "call_semantics": call_semantics,
                    "order": order,
                    "pool_name": pool_name,
                    "priority": priority,
                }
            ),
        )
        return _insert_unique(self.links, link_key, link, "link")

    def to_document(self, positions: Mapping[int, tuple[int, int]] | None = None) -> dict[str, Any]:
        """Render the service; positions place streams that declare no coordinates."""
        service_properties = dict(self.properties)
        automatic = positions or {}
        appearance = {
            "color": self.appearance.color or "#4A90D9",
            "pipelines": {
                pipeline.key: {
                    key: {
                        axis: declared if (declared := getattr(stream.appearance, axis)) is not None
                        else automatic.get(id(stream), (0, 0))[index]
                        for index, axis in enumerate(("x", "y"))
                    }
                    for key, stream in pipeline.streams.items()
                }
                for pipeline in self.pipelines.values()
            },
        }
        if self.components:
            groups = {}
            for key, component in self.components.items():
                if component.service is not self or component.key != key:
                    raise DslValidationError("Component identity or service ownership changed")
                output_key = _key(None, component.name)
                if output_key in groups:
                    raise DslValidationError(f"Duplicate component: {output_key}")
                groups[output_key] = component.to_document()
            appearance["components"] = normalize_components(
                {"version": 2, "groups": groups},
                {pipeline.key: pipeline.streams for pipeline in self.pipelines.values()},
            )
        body = {
            "name": self.name,
            "programmingLanguage": self.programming_language,
            "modulePath": self.module_path,
            **service_properties,
            "appearance": appearance,
            "pipelines": {
                pipeline.key: {
                    key: stream.to_document()
                    for key, stream in pipeline.streams.items()
                }
                for pipeline in self.pipelines.values()
            },
        }
        if self.links:
            body["links"] = {
                key: link.to_document() for key, link in self.links.items()
            }
        return _document(body)


class _NoAliasDumper(yaml.SafeDumper):
    def ignore_aliases(self, data: Any) -> bool:
        return True


_NoAliasDumper.add_representer(
    _ExplicitNull,
    lambda dumper, _: dumper.represent_scalar("tag:yaml.org,2002:null", "null"),
)


@dataclass(slots=True)
class Project:
    name: str
    module_version: str | None = None
    repo_path: str | None = None
    properties: dict[str, Any] = field(default_factory=dict)
    modules: dict[str, Module] = field(default_factory=dict)
    pools: dict[str, Pool] = field(default_factory=dict)
    types: dict[str, TypeDefinition] = field(default_factory=dict)
    services: dict[str, Service] = field(default_factory=dict)
    connectors: dict[str, Connector] = field(default_factory=dict)
    deployment: Deployment | None = None

    def _type(
        self,
        name: str,
        data_type: DataType | str,
        *,
        module: Module | LocalType | _ExplicitNull | None = None,
        package: Package | None = None,
        bindings: Mapping[str, NativeTypeBinding] | None = None,
        **properties: Any,
    ) -> TypeDefinition:
        if isinstance(module, LocalType):
            module = NULL
        if module is not None and module is not NULL and not isinstance(module, Module):
            raise DslValidationError("Type.module must be a Module, LocalType, or None")
        if package is not None and not isinstance(package, Package):
            raise DslValidationError("Type.package must be a Package or None")
        try:
            native_bindings = normalize_native_type_bindings(bindings)
        except ValueError as error:
            raise DslValidationError(str(error)) from error
        type_key = _key(None, name)
        value = TypeDefinition(
            type_key,
            name,
            data_type,
            _properties({"module": module, "package": package, "bindings": native_bindings, **properties}),
        )
        return _insert_unique(self.types, type_key, value, "type")

    def _scalar_type(
        self,
        name: str,
        data_type: DataType,
        *,
        use_alias: bool | None = None,
        description: str | None = None,
        public_type: bool | None = None,
        module: Module | LocalType | _ExplicitNull | None = None,
        package: Package | None = None,
        bindings: Mapping[str, NativeTypeBinding] | None = None,
    ) -> TypeDefinition:
        return self._type(
            name,
            data_type,
            use_alias=use_alias,
            description=description,
            public_type=public_type,
            module=module,
            package=package,
            bindings=bindings,
        )

    def int_type(
        self,
        name: str,
        *,
        use_alias: bool | None = None,
        description: str | None = None,
        public_type: bool | None = None,
        module: Module | LocalType | _ExplicitNull | None = None,
        package: Package | None = None,
        bindings: Mapping[str, NativeTypeBinding] | None = None,
    ) -> TypeDefinition:
        return self._scalar_type(
            name,
            DataType.INT,
            use_alias=use_alias,
            description=description,
            public_type=public_type,
            module=module,
            package=package,
            bindings=bindings,
        )

    def uint_type(
        self,
        name: str,
        *,
        use_alias: bool | None = None,
        description: str | None = None,
        public_type: bool | None = None,
        module: Module | LocalType | _ExplicitNull | None = None,
        package: Package | None = None,
        bindings: Mapping[str, NativeTypeBinding] | None = None,
    ) -> TypeDefinition:
        return self._scalar_type(
            name,
            DataType.UINT,
            use_alias=use_alias,
            description=description,
            public_type=public_type,
            module=module,
            package=package,
            bindings=bindings,
        )

    def byte_type(
        self,
        name: str,
        *,
        use_alias: bool | None = None,
        description: str | None = None,
        public_type: bool | None = None,
        module: Module | LocalType | _ExplicitNull | None = None,
        package: Package | None = None,
        bindings: Mapping[str, NativeTypeBinding] | None = None,
    ) -> TypeDefinition:
        return self._scalar_type(
            name,
            DataType.BYTE,
            use_alias=use_alias,
            description=description,
            public_type=public_type,
            module=module,
            package=package,
            bindings=bindings,
        )

    def char_type(
        self,
        name: str,
        *,
        use_alias: bool | None = None,
        description: str | None = None,
        public_type: bool | None = None,
        module: Module | LocalType | _ExplicitNull | None = None,
        package: Package | None = None,
        bindings: Mapping[str, NativeTypeBinding] | None = None,
    ) -> TypeDefinition:
        return self._scalar_type(
            name,
            DataType.CHAR,
            use_alias=use_alias,
            description=description,
            public_type=public_type,
            module=module,
            package=package,
            bindings=bindings,
        )

    def boolean_type(
        self,
        name: str,
        *,
        use_alias: bool | None = None,
        description: str | None = None,
        public_type: bool | None = None,
        module: Module | LocalType | _ExplicitNull | None = None,
        package: Package | None = None,
        bindings: Mapping[str, NativeTypeBinding] | None = None,
    ) -> TypeDefinition:
        return self._scalar_type(
            name,
            DataType.BOOLEAN,
            use_alias=use_alias,
            description=description,
            public_type=public_type,
            module=module,
            package=package,
            bindings=bindings,
        )

    def unicode_char_type(
        self,
        name: str,
        *,
        use_alias: bool | None = None,
        description: str | None = None,
        public_type: bool | None = None,
        module: Module | LocalType | _ExplicitNull | None = None,
        package: Package | None = None,
        bindings: Mapping[str, NativeTypeBinding] | None = None,
    ) -> TypeDefinition:
        return self._scalar_type(
            name,
            DataType.UNICODE_CHAR,
            use_alias=use_alias,
            description=description,
            public_type=public_type,
            module=module,
            package=package,
            bindings=bindings,
        )

    def string_type(
        self,
        name: str,
        *,
        use_alias: bool | None = None,
        description: str | None = None,
        public_type: bool | None = None,
        module: Module | LocalType | _ExplicitNull | None = None,
        package: Package | None = None,
        bindings: Mapping[str, NativeTypeBinding] | None = None,
    ) -> TypeDefinition:
        return self._scalar_type(
            name,
            DataType.STRING,
            use_alias=use_alias,
            description=description,
            public_type=public_type,
            module=module,
            package=package,
            bindings=bindings,
        )

    def unicode_string_type(
        self,
        name: str,
        *,
        use_alias: bool | None = None,
        description: str | None = None,
        public_type: bool | None = None,
        module: Module | LocalType | _ExplicitNull | None = None,
        package: Package | None = None,
        bindings: Mapping[str, NativeTypeBinding] | None = None,
    ) -> TypeDefinition:
        return self._scalar_type(
            name,
            DataType.UNICODE_STRING,
            use_alias=use_alias,
            description=description,
            public_type=public_type,
            module=module,
            package=package,
            bindings=bindings,
        )

    def float_type(
        self,
        name: str,
        *,
        use_alias: bool | None = None,
        description: str | None = None,
        public_type: bool | None = None,
        module: Module | LocalType | _ExplicitNull | None = None,
        package: Package | None = None,
        bindings: Mapping[str, NativeTypeBinding] | None = None,
    ) -> TypeDefinition:
        return self._scalar_type(
            name,
            DataType.FLOAT,
            use_alias=use_alias,
            description=description,
            public_type=public_type,
            module=module,
            package=package,
            bindings=bindings,
        )

    def double_type(
        self,
        name: str,
        *,
        use_alias: bool | None = None,
        description: str | None = None,
        public_type: bool | None = None,
        module: Module | LocalType | _ExplicitNull | None = None,
        package: Package | None = None,
        bindings: Mapping[str, NativeTypeBinding] | None = None,
    ) -> TypeDefinition:
        return self._scalar_type(
            name,
            DataType.DOUBLE,
            use_alias=use_alias,
            description=description,
            public_type=public_type,
            module=module,
            package=package,
            bindings=bindings,
        )

    def int8_type(
        self,
        name: str,
        *,
        use_alias: bool | None = None,
        description: str | None = None,
        public_type: bool | None = None,
        module: Module | LocalType | _ExplicitNull | None = None,
        package: Package | None = None,
        bindings: Mapping[str, NativeTypeBinding] | None = None,
    ) -> TypeDefinition:
        return self._scalar_type(
            name,
            DataType.INT8,
            use_alias=use_alias,
            description=description,
            public_type=public_type,
            module=module,
            package=package,
            bindings=bindings,
        )

    def int16_type(
        self,
        name: str,
        *,
        use_alias: bool | None = None,
        description: str | None = None,
        public_type: bool | None = None,
        module: Module | LocalType | _ExplicitNull | None = None,
        package: Package | None = None,
        bindings: Mapping[str, NativeTypeBinding] | None = None,
    ) -> TypeDefinition:
        return self._scalar_type(
            name,
            DataType.INT16,
            use_alias=use_alias,
            description=description,
            public_type=public_type,
            module=module,
            package=package,
            bindings=bindings,
        )

    def int32_type(
        self,
        name: str,
        *,
        use_alias: bool | None = None,
        description: str | None = None,
        public_type: bool | None = None,
        module: Module | LocalType | _ExplicitNull | None = None,
        package: Package | None = None,
        bindings: Mapping[str, NativeTypeBinding] | None = None,
    ) -> TypeDefinition:
        return self._scalar_type(
            name,
            DataType.INT32,
            use_alias=use_alias,
            description=description,
            public_type=public_type,
            module=module,
            package=package,
            bindings=bindings,
        )

    def int64_type(
        self,
        name: str,
        *,
        use_alias: bool | None = None,
        description: str | None = None,
        public_type: bool | None = None,
        module: Module | LocalType | _ExplicitNull | None = None,
        package: Package | None = None,
        bindings: Mapping[str, NativeTypeBinding] | None = None,
    ) -> TypeDefinition:
        return self._scalar_type(
            name,
            DataType.INT64,
            use_alias=use_alias,
            description=description,
            public_type=public_type,
            module=module,
            package=package,
            bindings=bindings,
        )

    def uint8_type(
        self,
        name: str,
        *,
        use_alias: bool | None = None,
        description: str | None = None,
        public_type: bool | None = None,
        module: Module | LocalType | _ExplicitNull | None = None,
        package: Package | None = None,
        bindings: Mapping[str, NativeTypeBinding] | None = None,
    ) -> TypeDefinition:
        return self._scalar_type(
            name,
            DataType.UINT8,
            use_alias=use_alias,
            description=description,
            public_type=public_type,
            module=module,
            package=package,
            bindings=bindings,
        )

    def uint16_type(
        self,
        name: str,
        *,
        use_alias: bool | None = None,
        description: str | None = None,
        public_type: bool | None = None,
        module: Module | LocalType | _ExplicitNull | None = None,
        package: Package | None = None,
        bindings: Mapping[str, NativeTypeBinding] | None = None,
    ) -> TypeDefinition:
        return self._scalar_type(
            name,
            DataType.UINT16,
            use_alias=use_alias,
            description=description,
            public_type=public_type,
            module=module,
            package=package,
            bindings=bindings,
        )

    def uint32_type(
        self,
        name: str,
        *,
        use_alias: bool | None = None,
        description: str | None = None,
        public_type: bool | None = None,
        module: Module | LocalType | _ExplicitNull | None = None,
        package: Package | None = None,
        bindings: Mapping[str, NativeTypeBinding] | None = None,
    ) -> TypeDefinition:
        return self._scalar_type(
            name,
            DataType.UINT32,
            use_alias=use_alias,
            description=description,
            public_type=public_type,
            module=module,
            package=package,
            bindings=bindings,
        )

    def uint64_type(
        self,
        name: str,
        *,
        use_alias: bool | None = None,
        description: str | None = None,
        public_type: bool | None = None,
        module: Module | LocalType | _ExplicitNull | None = None,
        package: Package | None = None,
        bindings: Mapping[str, NativeTypeBinding] | None = None,
    ) -> TypeDefinition:
        return self._scalar_type(
            name,
            DataType.UINT64,
            use_alias=use_alias,
            description=description,
            public_type=public_type,
            module=module,
            package=package,
            bindings=bindings,
        )

    def any_type(
        self,
        name: str,
        *,
        use_alias: bool | None = None,
        description: str | None = None,
        public_type: bool | None = None,
        module: Module | LocalType | _ExplicitNull | None = None,
        package: Package | None = None,
        bindings: Mapping[str, NativeTypeBinding] | None = None,
    ) -> TypeDefinition:
        return self._scalar_type(
            name,
            DataType.ANY,
            use_alias=use_alias,
            description=description,
            public_type=public_type,
            module=module,
            package=package,
            bindings=bindings,
        )

    def error_type(
        self,
        name: str,
        *,
        use_alias: bool | None = None,
        description: str | None = None,
        public_type: bool | None = None,
        module: Module | LocalType | _ExplicitNull | None = None,
        package: Package | None = None,
        bindings: Mapping[str, NativeTypeBinding] | None = None,
    ) -> TypeDefinition:
        return self._scalar_type(
            name,
            DataType.ERROR,
            use_alias=use_alias,
            description=description,
            public_type=public_type,
            module=module,
            package=package,
            bindings=bindings,
        )

    def struct_type(
        self,
        name: str,
        *,
        description: str | None = None,
        public_type: bool | None = None,
        module: Module | LocalType | _ExplicitNull | None = None,
        package: Package | None = None,
        bindings: Mapping[str, NativeTypeBinding] | None = None,
        transfer_by_value: bool | None = None,
        definition_format: TypeDefinitionFormat | None = None,
    ) -> TypeDefinition:
        """Declare a message type; without definition_format it is a native language type."""
        return self._type(
            name,
            DataType.STRUCT,
            description=description,
            public_type=public_type,
            module=module,
            package=package,
            bindings=bindings,
            transfer_by_value=transfer_by_value,
            definition_format=TypeDefinitionFormat.NATIVE if definition_format is None else definition_format,
        )

    def array_type(
        self,
        name: str,
        *,
        value_type: TypeDefinition | DataType,
        description: str | None = None,
        public_type: bool | None = None,
        module: Module | LocalType | _ExplicitNull | None = None,
        package: Package | None = None,
        bindings: Mapping[str, NativeTypeBinding] | None = None,
    ) -> TypeDefinition:
        return self._type(
            name,
            DataType.ARRAY,
            value_type=value_type,
            description=description,
            public_type=public_type,
            module=module,
            package=package,
            bindings=bindings,
        )

    def map_type(
        self,
        name: str,
        *,
        key_type: TypeDefinition | DataType,
        value_type: TypeDefinition | DataType,
        description: str | None = None,
        public_type: bool | None = None,
        module: Module | LocalType | _ExplicitNull | None = None,
        package: Package | None = None,
        bindings: Mapping[str, NativeTypeBinding] | None = None,
    ) -> TypeDefinition:
        return self._type(
            name,
            DataType.MAP,
            key_type=key_type,
            value_type=value_type,
            description=description,
            public_type=public_type,
            module=module,
            package=package,
            bindings=bindings,
        )

    def custom_type(
        self,
        name: str,
        *,
        description: str | None = None,
        public_type: bool | None = None,
        module: Module | LocalType | _ExplicitNull | None = None,
        package: Package | None = None,
        bindings: Mapping[str, NativeTypeBinding] | None = None,
        definition_format: TypeDefinitionFormat | None = None,
    ) -> TypeDefinition:
        return self._type(
            name,
            DataType.CUSTOM,
            description=description,
            public_type=public_type,
            module=module,
            package=package,
            bindings=bindings,
            definition_format=definition_format,
        )

    def module(
        self,
        name: str,
        *,
        module_path: str,
        golang_version: str,
    ) -> Module:
        module_key = name
        value = Module(module_key, name, module_path, golang_version)
        return _insert_unique(self.modules, module_key, value, "module")

    def pool(
        self,
        name: str,
        *,
        executors_count: int,
        queue_capacity: int | None = None,
    ) -> Pool:
        pool_key = _key(None, name)
        value = Pool(pool_key, name, executors_count, queue_capacity)
        return _insert_unique(self.pools, pool_key, value, "pool")

    def _connector(
        self,
        name: str,
        connector_type: ConnectorType | str,
        *,
        implementations: Mapping[str, str] | None = None,
        connector_class: type[Connector] = Connector,
        module: Module | None = None,
        implementation: DataConnectorImplementation | None = None,
        **properties: Any,
    ) -> Connector:
        if "cpp_boost_implementation" in properties or "cppBoostImplementation" in properties:
            from .retired_backends import CPP_BOOST_RETIREMENT
            raise DslValidationError(CPP_BOOST_RETIREMENT)
        try:
            require_connector_fields(properties)
        except ValueError as error:
            raise DslValidationError(str(error)) from error
        if module is not None and not isinstance(module, Module):
            raise DslValidationError("Connector.module must be a Module or None")
        connector_key = _key(None, name)
        value = connector_class(
            connector_key,
            name,
            str(_enum_value(connector_type)),
            _properties(
                {
                    "module": module,
                    "implementation": implementation,
                    **properties,
                }
            ),
        )
        try:
            bindings = normalize_connector_implementations(implementations)
        except ValueError as error:
            raise DslValidationError(str(error)) from error
        if bindings is not None:
            value.properties["implementations"] = bindings
        return _insert_unique(self.connectors, connector_key, value, "connector")

    def http_connector(
        self,
        name: str,
        *,
        implementations: Mapping[str, str] | None = None,
        module: Module | None = None,
        host: str | None = None,
        port: int | None = None,
        use_dedicated_listener: bool | None = None,
    ) -> HttpConnector:
        return self._connector(
            name,
            ConnectorType.HTTP,
            connector_class=HttpConnector,
            implementations=implementations,
            module=module,
            host=host,
            port=port,
            use_dedicated_listener=use_dedicated_listener,
        )

    def grpc_connector(
        self,
        name: str,
        *,
        implementations: Mapping[str, str] | None = None,
        module: Module | None = None,
        programming_language: ProgrammingLanguage | None = None,
        address: str | None = None,
        connections_count: int | None = None,
    ) -> GrpcConnector:
        return self._connector(
            name,
            ConnectorType.GRPC,
            connector_class=GrpcConnector,
            implementations=implementations,
            module=module,
            programming_language=programming_language,
            address=address,
            connections_count=connections_count,
        )

    def postgresql_bun_connector(
        self, name: str, *, connection_string: str | None = None,
        connections_count: int = 10,
        connect_timeout_ms: int | None = None, operation_timeout_ms: int | None = None,
    ) -> PostgreSQLConnector:
        return self._connector(name, ConnectorType.POSTGRESQL_BUN,
                               connector_class=PostgreSQLConnector,
                               connection_string=connection_string,
                               connections_count=connections_count,
                               connect_timeout_ms=connect_timeout_ms,
                               operation_timeout_ms=operation_timeout_ms)

    def postgresql_kysely_connector(
        self, name: str, *, connection_string: str | None = None,
        connections_count: int = 10,
        connect_timeout_ms: int | None = None, operation_timeout_ms: int | None = None,
    ) -> PostgreSQLConnector:
        return self._connector(name, ConnectorType.POSTGRESQL_KYSELY,
                               connector_class=PostgreSQLConnector,
                               connection_string=connection_string,
                               connections_count=connections_count,
                               connect_timeout_ms=connect_timeout_ms,
                               operation_timeout_ms=operation_timeout_ms)

    def postgresql_sqlalchemy_connector(
        self, name: str, *, connection_string: str | None = None,
        connections_count: int = 10,
        connect_timeout_ms: int | None = None, operation_timeout_ms: int | None = None,
    ) -> PostgreSQLConnector:
        return self._connector(name, ConnectorType.POSTGRESQL_SQLALCHEMY,
                               connector_class=PostgreSQLConnector,
                               connection_string=connection_string,
                               connections_count=connections_count,
                               connect_timeout_ms=connect_timeout_ms,
                               operation_timeout_ms=operation_timeout_ms)

    def postgresql_sqlx_connector(
        self, name: str, *, connection_string: str | None = None,
        connections_count: int = 10,
        connect_timeout_ms: int | None = None, operation_timeout_ms: int | None = None,
    ) -> PostgreSQLConnector:
        return self._connector(name, ConnectorType.POSTGRESQL_SQLX,
                               connector_class=PostgreSQLConnector,
                               connection_string=connection_string,
                               connections_count=connections_count,
                               connect_timeout_ms=connect_timeout_ms,
                               operation_timeout_ms=operation_timeout_ms)

    def postgresql_userver_connector(
        self, name: str, *, connection_string: str | None = None,
        connections_count: int = 10,
        operation_timeout_ms: int | None = None,
    ) -> PostgreSQLConnector:
        return self._connector(name, ConnectorType.POSTGRESQL_USERVER,
                               connector_class=PostgreSQLConnector,
                               connection_string=connection_string,
                               connections_count=connections_count,
                               operation_timeout_ms=operation_timeout_ms)

    def postgresql_libpq_connector(
        self, name: str, *, connection_string: str | None = None,
        connections_count: int = 10,
        connect_timeout_ms: int | None = None, operation_timeout_ms: int | None = None,
    ) -> PostgreSQLConnector:
        return self._connector(name, ConnectorType.POSTGRESQL_LIBPQ,
                               connector_class=PostgreSQLConnector,
                               connection_string=connection_string,
                               connections_count=connections_count,
                               connect_timeout_ms=connect_timeout_ms,
                               operation_timeout_ms=operation_timeout_ms)

    def s3_aws_connector(
        self, name: str, *, region: str | None = None,
        address: str | None = None, force_path_style: bool = False,
    ) -> S3Connector:
        return self._connector(name, ConnectorType.S3_AWS,
                               connector_class=S3Connector, region=region,
                               address=address, force_path_style=force_path_style)

    def s3_userver_connector(
        self, name: str, *, region: str | None = None,
        address: str | None = None, force_path_style: bool = False,
    ) -> S3Connector:
        return self._connector(name, ConnectorType.S3_USERVER,
                               connector_class=S3Connector, region=region,
                               address=address, force_path_style=force_path_style)

    def kafka_connector(
        self,
        name: str,
        *,
        implementations: Mapping[str, str] | None = None,
        cluster: KafkaCluster,
        security: KafkaSecurity | None = None,
        use_partitioner: bool | None = None,
        async_: bool | None = None,
    ) -> KafkaConnector:
        if not isinstance(cluster, KafkaCluster):
            raise DslValidationError("Kafka cluster must be a KafkaCluster")
        if security is not None and not isinstance(security, KafkaSecurity):
            raise DslValidationError("Kafka security must be KafkaSecurity or None")
        return self._connector(
            name,
            ConnectorType.KAFKA,
            connector_class=KafkaConnector,
            implementations=implementations,
            use_partitioner=use_partitioner,
            async_=async_,
            **cluster.to_properties(),
            **(security.to_properties() if security else {}),
        )

    def nats_connector(
        self, name: str, *, servers: list[str],
        implementations: Mapping[str, str] | None = None,
        connect_timeout_ms: int | None = None,
        operation_timeout_ms: int | None = None,
        username: str | None = None, password: str | None = None,
        token: str | None = None, credentials_file: str | None = None,
        tls_enabled: bool | None = None, tls_server_name: str | None = None,
        tls_ca_file: str | None = None, tls_cert_file: str | None = None,
        tls_key_file: str | None = None,
    ) -> NATSConnector:
        """Author native pub/sub configuration, without selecting a runtime adapter.

        Supply secrets through runtime overrides, never in topology source. Timeouts
        are integer milliseconds; omitted defaults are 2000 connect / 5000 operation.
        """
        return self._connector(
            name, ConnectorType.NATS, connector_class=NATSConnector,
            implementations=implementations,
            servers=list(servers) if isinstance(servers, list) else servers,
            connect_timeout_ms=connect_timeout_ms,
            operation_timeout_ms=operation_timeout_ms,
            username=username,
            password=password,
            token=token,
            credentials_file=credentials_file,
            tls_enabled=tls_enabled,
            tls_server_name=tls_server_name,
            tls_ca_file=tls_ca_file,
            tls_cert_file=tls_cert_file,
            tls_key_file=tls_key_file,
        )

    def jetstream_connector(
        self, name: str, *, servers: list[str],
        implementations: Mapping[str, str] | None = None,
        connect_timeout_ms: int | None = None,
        operation_timeout_ms: int | None = None,
        username: str | None = None, password: str | None = None,
        token: str | None = None, credentials_file: str | None = None,
        tls_enabled: bool | None = None, tls_server_name: str | None = None,
        tls_ca_file: str | None = None, tls_cert_file: str | None = None,
        tls_key_file: str | None = None,
    ) -> JetStreamConnector:
        """Author native pub/sub configuration, without selecting a runtime adapter.

        Supply secrets through runtime overrides, never in topology source. Timeouts
        are integer milliseconds; omitted defaults are 2000 connect / 5000 operation.
        """
        return self._connector(
            name, ConnectorType.JETSTREAM, connector_class=JetStreamConnector,
            implementations=implementations,
            servers=list(servers) if isinstance(servers, list) else servers,
            connect_timeout_ms=connect_timeout_ms,
            operation_timeout_ms=operation_timeout_ms,
            username=username,
            password=password,
            token=token,
            credentials_file=credentials_file,
            tls_enabled=tls_enabled,
            tls_server_name=tls_server_name,
            tls_ca_file=tls_ca_file,
            tls_cert_file=tls_cert_file,
            tls_key_file=tls_key_file,
        )

    def rabbitmq_connector(
        self, name: str, *, servers: list[str], virtual_host: str | None = None,
        implementations: Mapping[str, str] | None = None,
        connect_timeout_ms: int | None = None, operation_timeout_ms: int | None = None,
        username: str | None = None, password: str | None = None,
        tls_enabled: bool | None = None, tls_server_name: str | None = None,
        tls_ca_file: str | None = None, tls_cert_file: str | None = None,
        tls_key_file: str | None = None,
    ) -> RabbitMQConnector:
        """Official AMQP 1.0 transport; credentials must be runtime overrides.

        servers uses amqp:// or amqps:// without credentials or paths. Virtual host
        is configured separately. No queue/exchange is created implicitly.
        """
        return self._connector(
            name, ConnectorType.RABBITMQ, connector_class=RabbitMQConnector,
            servers=list(servers) if isinstance(servers, list) else servers,
            virtual_host=virtual_host, implementations=implementations,
            connect_timeout_ms=connect_timeout_ms, operation_timeout_ms=operation_timeout_ms,
            username=username, password=password, tls_enabled=tls_enabled,
            tls_server_name=tls_server_name, tls_ca_file=tls_ca_file,
            tls_cert_file=tls_cert_file, tls_key_file=tls_key_file,
        )

    def pulsar_connector(
        self, name: str, *, servers: list[str], admin_url: str,
        implementations: Mapping[str, str] | None = None,
        connect_timeout_ms: int | None = None, operation_timeout_ms: int | None = None,
        tls_ca_file: str | None = None, tls_cert_file: str | None = None,
        tls_key_file: str | None = None,
    ) -> PulsarConnector:
        """Official Pulsar binary and admin URLs; token credentials are runtime-only."""
        return self._connector(
            name, ConnectorType.PULSAR, connector_class=PulsarConnector,
            servers=list(servers) if isinstance(servers, list) else servers,
            admin_url=admin_url, implementations=implementations,
            connect_timeout_ms=connect_timeout_ms, operation_timeout_ms=operation_timeout_ms,
            tls_ca_file=tls_ca_file, tls_cert_file=tls_cert_file, tls_key_file=tls_key_file,
        )

    def redis_streams_connector(
        self, name: str, *, servers: list[str], redis_database: int | None = None,
        implementations: Mapping[str, str] | None = None,
        connect_timeout_ms: int | None = None, operation_timeout_ms: int | None = None,
        username: str | None = None, password: str | None = None,
        tls_enabled: bool | None = None, tls_server_name: str | None = None,
        tls_ca_file: str | None = None, tls_cert_file: str | None = None,
        tls_key_file: str | None = None,
    ) -> RedisStreamsConnector:
        """Standalone redis:// or rediss:// server; credentials are runtime-only.

        Supply exactly one server and a separate database index. No implicit
        creation, trimming, retry of ambiguous publications or automatic XACK.
        """
        return self._connector(
            name, ConnectorType.REDIS_STREAMS, connector_class=RedisStreamsConnector,
            servers=list(servers) if isinstance(servers, list) else servers,
            redis_database=redis_database, implementations=implementations,
            connect_timeout_ms=connect_timeout_ms, operation_timeout_ms=operation_timeout_ms,
            username=username, password=password, tls_enabled=tls_enabled,
            tls_server_name=tls_server_name, tls_ca_file=tls_ca_file,
            tls_cert_file=tls_cert_file, tls_key_file=tls_key_file,
        )

    def cron_connector(
        self,
        name: str,
        *,
        implementations: Mapping[str, str] | None = None,
    ) -> CronConnector:
        return self._connector(
            name,
            ConnectorType.CRON,
            connector_class=CronConnector,
            implementations=implementations,
        )

    def temporal_connector(
        self,
        name: str,
        *,
        implementations: Mapping[str, str] | None = None,
        address: str,
        namespace: str,
        identity: str | None = None,
        api_key: str | None = None,
        tls_enabled: bool | None = None,
        tls_server_name: str | None = None,
        tls_ca_file: str | None = None,
        tls_cert_file: str | None = None,
        tls_key_file: str | None = None,
        worker_stop_timeout: int | None = None,
    ) -> TemporalConnector:
        return self._connector(
            name,
            ConnectorType.TEMPORAL,
            connector_class=TemporalConnector,
            implementations=implementations,
            address=address,
            namespace=namespace,
            identity=identity,
            api_key=api_key,
            tls_enabled=tls_enabled,
            tls_server_name=tls_server_name,
            tls_ca_file=tls_ca_file,
            tls_cert_file=tls_cert_file,
            tls_key_file=tls_key_file,
            worker_stop_timeout=worker_stop_timeout,
        )

    def custom_connector(
        self,
        name: str,
        *,
        implementations: Mapping[str, str] | None = None,
        implementation: DataConnectorImplementation = DataConnectorImplementation.FUNCTION,
        module: Module | None = None,
    ) -> CustomConnector:
        return self._connector(
            name,
            ConnectorType.CUSTOM,
            connector_class=CustomConnector,
            implementations=implementations,
            implementation=implementation,
            module=module,
        )

    def service(
        self,
        name: str,
        *,
        language: ServiceLanguage,
        module: ServiceModule,
        appearance: Appearance | None = None,
        http_server: HttpServer | None = None,
        grpc_server: GrpcServer | None = None,
        observability: Observability | None = None,
        kubernetes: Kubernetes | None = None,
        deployment: Deployment | None = None,
        **properties: Any,
    ) -> Service:
        if not isinstance(language, ServiceLanguage):
            raise DslValidationError(
                "Service language must be Golang, CppUserver, CppCoro, Python, Rust, or TypeScript"
            )
        if not isinstance(module, ServiceModule):
            raise DslValidationError("Service module must be a ServiceModule")
        if appearance is not None and not isinstance(appearance, Appearance):
            raise DslValidationError("Service appearance must be an Appearance")
        if "color" in properties:
            raise DslValidationError(
                "Service color must be provided as appearance=Appearance(color=...)"
            )
        groups = (
            ("http_server", http_server, HttpServer),
            ("grpc_server", grpc_server, GrpcServer),
            ("observability", observability, Observability),
            ("kubernetes", kubernetes, Kubernetes),
        )
        for group_name, group, expected_type in groups:
            if group is not None and not isinstance(group, expected_type):
                raise DslValidationError(
                    f"Service {group_name} must be a {expected_type.__name__}"
                )
        grouped_properties = {
            "programming_language",
            "module_path",
            "golang_version",
            "http_host",
            "http_port",
            "grpc_host",
            "grpc_port",
            "default_grpc_timeout",
            "metrics_handler",
            "status_handler",
            "startup_handler",
            "readiness_handler",
            "liveness_handler",
            "kubernetes_workload_type",
        }
        direct_grouped_properties = grouped_properties.intersection(properties)
        if direct_grouped_properties:
            names = ", ".join(sorted(direct_grouped_properties))
            raise DslValidationError(
                f"Grouped service properties must use their configuration objects: {names}"
            )
        service_key = _key(None, name)
        defaults = {
            "default_call_semantics": CallSemantics.FUNCTION_CALL,
            "environment": "",
            "http_host": "0.0.0.0",
            "http_port": 8080,
            "grpc_host": "0.0.0.0",
            "grpc_port": 9200,
            "default_grpc_timeout": 30000,
            "shutdown_timeout": 30000,
            "kubernetes_workload_type": "Deployment",
            "status_handler": "status",
            "metrics_handler": "metrics",
            "startup_handler": "health/startup",
            "readiness_handler": "health/ready",
            "liveness_handler": "health/live",
        }
        defaults.update(properties)
        if deployment is not None:
            if not isinstance(deployment, Deployment):
                raise DslValidationError("Service deployment must be Deployment")
            try:
                defaults["deployment"] = deployment.to_document()
            except ValueError as error:
                raise DslValidationError(str(error)) from error
        defaults.update(language.to_properties())
        for group in (http_server, grpc_server, observability, kubernetes):
            if group is not None:
                defaults.update(group.to_properties())
        value = Service(
            key=service_key,
            name=name,
            programming_language=str(_enum_value(language.programming_language)),
            module_path=module.path,
            appearance=appearance or Appearance(),
            properties=_properties(defaults),
        )
        return _insert_unique(self.services, service_key, value, "service")

    def _validate_references(self) -> None:
        endpoint_keys: set[str] = set()
        stream_keys: set[str] = set()
        for connector in self.connectors.values():
            for endpoint in connector.endpoints.values():
                if endpoint.key in endpoint_keys:
                    raise DslValidationError(
                        f"Endpoint key {endpoint.key!r} must be globally unique"
                    )
                endpoint_keys.add(endpoint.key)
        for service in self.services.values():
            for pipeline in service.pipelines.values():
                for stream in pipeline.streams.values():
                    if stream.key in stream_keys:
                        raise DslValidationError(
                            f"Stream key {stream.key!r} must be globally unique"
                        )
                    stream_keys.add(stream.key)
                    if (
                        stream.endpoint is not None
                        and stream.endpoint.key not in endpoint_keys
                    ):
                        raise DslValidationError(
                            f"Stream {stream.key!r} references an endpoint outside this project"
                        )

    def validate(self) -> list[Diagnostic]:
        """Return diagnostics ported from servicegen.ValidateStreamApp."""
        self._validate_references()
        from .validation import validate_project

        return validate_project(self)

    def to_document(self) -> dict[str, Any]:
        self._validate_references()
        if "deployment" in self.properties:
            raise DslValidationError("Project deployment must use deployment=Deployment(...)")
        settings = {
            "name": self.name,
            "moduleVersion": self.module_version,
            "repoPath": self.repo_path,
            **_properties(self.properties),
        }
        if self.deployment is not None:
            if not isinstance(self.deployment, Deployment):
                raise DslValidationError("Project deployment must be Deployment")
            try:
                settings["deployment"] = self.deployment.to_document()
            except ValueError as error:
                raise DslValidationError(str(error)) from error
        from .auto_layout import automatic_positions

        positions = automatic_positions(self.services.values())
        services = {key: service.to_document(positions) for key, service in self.services.items()}
        from ._deployment_validation import resolve_deployment, validate_deployment

        for service in services.values():
            effective = resolve_deployment(
                settings.get("deployment", {}).get("kubernetes"),
                service.get("deployment", {}).get("kubernetes"),
            )
            if effective is not None:
                try:
                    validate_deployment(effective, effective=True)
                except ValueError as error:
                    raise DslValidationError(str(error)) from error
        return _document(
            {
                "dataConnectors": {
                    key: connector.to_document()
                    for key, connector in self.connectors.items()
                },
                "modules": {
                    key: module.to_document() for key, module in self.modules.items()
                },
                "pools": {key: pool.to_document() for key, pool in self.pools.items()},
                "services": services,
                "settings": settings,
                "types": {
                    key: type_.to_document() for key, type_ in self.types.items()
                },
            }
        )

    def to_yaml(self) -> str:
        return yaml.dump(
            self.to_document(),
            Dumper=_NoAliasDumper,
            allow_unicode=True,
            default_flow_style=False,
            sort_keys=False,
            width=100,
        )

    def generate_code(
        self,
        *,
        id_token: str | None = None,
        username: str | None = None,
        password: str | None = None,
        env_file: str = ".env",
        base_url: str | None = None,
        timeout: float = 120,
        cpp_graph: str | None = None,
        cpp_io_backend: str | None = None,
    ):
        from .code_generation import ServiceArchitectClient

        return ServiceArchitectClient.from_env(
            env_file,
            id_token=id_token,
            username=username,
            password=password,
            base_url=base_url,
            timeout=timeout,
        ).generate_code(self, cpp_graph=cpp_graph, cpp_io_backend=cpp_io_backend)

    def write_yaml(self, path: str | Path) -> Path:
        destination = Path(path)
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(self.to_yaml(), encoding="utf-8")
        return destination
