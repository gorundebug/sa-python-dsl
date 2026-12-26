from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import MISSING, fields as dataclass_fields, is_dataclass
from enum import Enum
import inspect
import re
from typing import Any

from . import model
from .model import (
    Component,
    CronConnector,
    CustomConnector,
    GrpcConnector,
    HttpConnector,
    KafkaConnector,
    NATSConnector,
    JetStreamConnector,
    RabbitMQConnector,
    RedisStreamsConnector,
    PulsarConnector,
    PostgreSQLConnector,
    S3Connector,
    Pipeline,
    Project,
    Service,
    Stream,
    TemporalConnector,
)


PUBLIC_API_CLASSES = (
    Project,
    Service,
    Component,
    Pipeline,
    Stream,
    HttpConnector,
    GrpcConnector,
    KafkaConnector,
    NATSConnector,
    JetStreamConnector,
    RabbitMQConnector,
    RedisStreamsConnector,
    PulsarConnector,
    PostgreSQLConnector,
    S3Connector,
    CronConnector,
    TemporalConnector,
    CustomConnector,
)

# Objects that a project factory returns, so no constructor is needed for them.
_PROJECT_CREATED = {"TypeDefinition", "Module", "Pool", "Endpoint", "DataType"}

CONNECTOR_FACTORIES = (
    "http_connector",
    "grpc_connector",
    "kafka_connector",
    "nats_connector",
    "jetstream_connector",
    "rabbitmq_connector",
    "redis_streams_connector",
    "cron_connector",
    "temporal_connector",
    "custom_connector",
    "pulsar_connector",
    "postgresql_bun_connector", "postgresql_kysely_connector",
    "postgresql_sqlalchemy_connector", "postgresql_sqlx_connector",
    "postgresql_userver_connector", "postgresql_libpq_connector",
    "s3_aws_connector", "s3_userver_connector",
)


def describe_typed_factory(owner: str, method: str) -> dict[str, Any]:
    """Describe a public DSL method without importing or executing a project."""
    class_ = next((item for item in PUBLIC_API_CLASSES if item.__name__ == owner), None)
    member = class_.__dict__.get(method) if class_ is not None else None
    if method.startswith("_") or not callable(member):
        raise ValueError(f"Unknown public DSL factory: {owner}.{method}")
    return {
        "owner": owner,
        "resource": f"servicegen://authoring/typed-api-{owner}-{method}",
        **_method(method, member),
    }


def describe_argument_types(factories: Iterable[Mapping[str, Any]]) -> dict[str, str]:
    """Constructors and enum values of the argument types which the factories name."""
    annotations = " ".join(str(item["annotation"]) for factory in factories for item in factory["parameters"])
    found: dict[str, str] = {}
    for name in sorted(set(re.findall(r"[A-Za-z_]+", annotations))):
        value = getattr(model, name, None)
        if not inspect.isclass(value) or value.__module__ != model.__name__ or name.startswith("_"):
            continue
        if value in PUBLIC_API_CLASSES or name in _PROJECT_CREATED:
            continue
        if issubclass(value, Enum):
            found[name] = " | ".join(f"{name}.{item.name}" for item in value)
        elif value.__subclasses__() and not is_dataclass(value):
            found[name] = " | ".join(_constructor(item) for item in value.__subclasses__())
        elif is_dataclass(value):
            found[name] = _constructor(value)
    if "LocalType" in found:
        found["LocalType"] = "LocalType(), only for project types; a Function in the service itself uses LOCAL_MODULE"
    if "TypeDefinition" in annotations:
        found["TypeDefinition"] = (
            'a type declared in the project, for example project.string_type("RequestID", module=contracts) or '
            'project.struct_type("Order", module=contracts). A stream cannot use a built-in type such as '
            "DataType.STRING directly, and a type cannot be named like one."
        )
    return found


def _constructor(class_: type) -> str:
    fields = [item for item in dataclass_fields(class_) if item.init and not item.name.startswith("_")]
    arguments = [
        f"{item.name}: {_annotation(item.type)}"
        + ("" if item.default is MISSING and item.default_factory is MISSING
           else f" = {item.default!r}" if item.default is None or isinstance(item.default, (str, int, bool))
           else " = ...")
        for item in fields
    ]
    return f"{class_.__name__}({', '.join(arguments)})"


def _annotation(value: Any) -> str | None:
    if value is inspect.Parameter.empty or value is inspect.Signature.empty:
        return None
    if isinstance(value, str):
        return value
    return inspect.formatannotation(value)


def _default(value: Any) -> Any:
    if value is inspect.Parameter.empty:
        return None
    if isinstance(value, Enum):
        return value.value
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    return repr(value)


def _method(name: str, member: Any) -> dict[str, Any]:
    signature = inspect.signature(member)
    parameters = []
    for parameter in signature.parameters.values():
        if parameter.name == "self":
            continue
        parameters.append(
            {
                "name": parameter.name,
                "kind": parameter.kind.description,
                "required": parameter.default is inspect.Parameter.empty,
                "default": _default(parameter.default),
                "annotation": _annotation(parameter.annotation),
            }
        )
    return {
        "name": name,
        "signature": f"{name}{signature}",
        "parameters": parameters,
        "returns": _annotation(signature.return_annotation),
    }


def build_typed_api_catalog() -> dict[str, Any]:
    classes: dict[str, Any] = {}
    for class_ in PUBLIC_API_CLASSES:
        methods = {
            name: _method(name, member)
            for name, member in class_.__dict__.items()
            if callable(member) and not name.startswith("_")
        }
        classes[class_.__name__] = {"methods": methods}
    return {
        "generated": True,
        "source": "runtime reflection over sa_dsl.model public methods",
        "rule": "Use these signatures instead of inventing factory names or parameters.",
        "classes": classes,
    }


def build_connector_capabilities() -> dict[str, Any]:
    from .connector_directions import direction_capabilities
    connectors: dict[str, Any] = {}
    for factory_name in CONNECTOR_FACTORIES:
        signature = inspect.signature(getattr(Project, factory_name))
        connectors[factory_name] = {
            "selection": ({
                "parameter": "implementations",
                "type": _annotation(signature.parameters["implementations"].annotation),
                "defaultSource": "selected template pack",
            } if "implementations" in signature.parameters else {
                "parameter": None,
                "defaultSource": "connector type selects the native library",
                "semanticsResource": "servicegen://semantics/query",
            }),
            "requiredParameters": [
                parameter.name
                for parameter in signature.parameters.values()
                if parameter.name != "self"
                and parameter.default is inspect.Parameter.empty
            ],
        }
    return {
        "generated": True,
        "source": "Project connector factory signatures",
        "scope": "Factory parameters and builtin direction guidance; selected template packs remain generation authority.",
        "directionCapabilities": direction_capabilities(),
        "connectors": connectors,
    }
