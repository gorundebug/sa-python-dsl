from __future__ import annotations

import base64
import binascii
import io
import json
import os
import re
import time
import urllib.error
import urllib.parse
import urllib.request
import zipfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Mapping, Protocol

import yaml

from .auth import AuthenticationError, CognitoAuthenticator, load_env
from .credential_store import stored_api_key
from .generation_progress import ProgressCallback, report_progress


DEFAULT_API_URL = "https://0pc6ljy0hg.execute-api.us-east-1.amazonaws.com/test"
DEFAULT_API_KEY_URL = "https://z06e41vwnl.execute-api.us-east-1.amazonaws.com/prod"
GENERATE_CODE_PATH = "/service_architect/generateCode"
GENERATION_JOBS_PATH = "/v1/generation-jobs"
_OMIT = object()

_ENUM_VALUES = {
    "streamType": {
        "Input": 1, "Map": 2, "Filter": 3, "Join": 4, "MultiJoin": 5,
        "Process": 6, "FlatMap": 7, "FlatMapIterable": 8, "KeyBy": 9,
        "Merge": 10, "Split": 11, "Case": 12, "Sink": 13, "CycleLink": 14,
        "Error": 15, "Delay": 16, "When": 17, "SubStream": 18, "Query": 19, "Convert": 20,
        "Transaction": 21, "Statement": 22, "CallGroup": 23,
    },
    "callSemantics": {
        "Inherited": 1, "FunctionCall": 2, "TaskPool": 3,
        "PriorityTaskPool": 4, "ParallelCall": 5,
    },
    "programmingLanguage": {
        "GoLang": 1, "CppUserver": 2, "Python": 3, "Rust": 4,
        "TypeScript": 6, "CppCoro": 7,
    },
    "connectorType": {"HTTP": 1, "gRPC": 2, "Kafka": 3, "Custom": 4, "Cron": 5, "Temporal": 6, "NATS": 7, "JetStream": 8, "RabbitMQ": 9, "RedisStreams": 10, "Pulsar": 11, "PostgreSQLBun": 12, "PostgreSQLKysely": 13, "PostgreSQLSQLAlchemy": 14, "PostgreSQLSQLx": 15, "PostgreSQLUserver": 16, "PostgreSQLLibpq": 17, "S3AWS": 18, "S3Userver": 19},
    "joinType": {"Inner": 1, "Left": 2, "Right": 3, "Outer": 4},
    "joinStorage": {"HashMap": 1, "RocksDB": 2, "Aerospike": 3},
    "definitionFormat": {"Native": 1, "Protobuf": 2, "FlatBuffers": 3, "CapNProto": 4, "OpenAPI": 5},
    "grpcMethodType": {"NoStreaming": 1, "ClientStreaming": 2, "ServerStreaming": 4, "BidirectionalStreaming": 5},
}


class _Response(Protocol):
    headers: Mapping[str, str]
    status: int

    def read(self) -> bytes: ...

    def __enter__(self) -> _Response: ...

    def __exit__(self, *args: object) -> None: ...


class CodeGenerationError(RuntimeError):
    """A rejected request or malformed response from Service Architect."""

    def __init__(
        self,
        message: str,
        *,
        status_code: int | None = None,
        details: Any = None,
    ) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.details = details
        self.diagnostics = _backend_diagnostics(details)


class CredentialsRejectedError(CodeGenerationError, AuthenticationError):
    """Service Architect refused the API key or token itself."""


ACCOUNT_URL = "https://www.gorundebug.com/api-keys?auth=signup"
SIGN_IN_URL = "https://www.gorundebug.com/api-keys?auth=signin"
CREDENTIAL_KEY = "SERVICE_ARCHITECT_API_KEY"
CREDENTIAL_ENVIRONMENT = (
    "SERVICE_ARCHITECT_API_KEY",
    "SERVICE_ARCHITECT_ID_TOKEN",
    "SERVICE_ARCHITECT_USERNAME",
    "SERVICE_ARCHITECT_PASSWORD",
    "SERVICE_ARCHITECT_API_URL",
)


def _configured_values(env_file: str | Path) -> dict[str, str]:
    values = load_env(env_file)
    for name in CREDENTIAL_ENVIRONMENT:
        if name in os.environ:
            values[name] = os.environ[name]
    return values


def credential_values(env_file: str | Path = ".env") -> dict[str, str]:
    """Credentials exactly as the client reads them.

    The environment overrides the file; a key from browser sign-in is used only
    when neither configures one.
    """
    values = _configured_values(env_file)
    if not has_credentials(values):
        stored = stored_api_key(values.get("SERVICE_ARCHITECT_API_URL") or DEFAULT_API_KEY_URL)
        if stored:
            values[CREDENTIAL_KEY] = stored
    return values


def credential_source(env_file: str | Path = ".env") -> str | None:
    """Where the effective credentials come from: environment, file, sign-in or nowhere."""
    if has_credentials(os.environ):
        return "environment"
    if has_credentials(_configured_values(env_file)):
        return "file"
    return "sign-in" if has_credentials(credential_values(env_file)) else None


def has_credentials(values: Mapping[str, str]) -> bool:
    return bool(
        values.get("SERVICE_ARCHITECT_API_KEY")
        or values.get("SERVICE_ARCHITECT_ID_TOKEN")
        or (values.get("SERVICE_ARCHITECT_USERNAME") and values.get("SERVICE_ARCHITECT_PASSWORD"))
    )


def authentication_diagnostic(
    env_file: str = ".env", *, detail: str = "", source: str | None = None
) -> dict[str, Any]:
    """A generation credential problem only a person can resolve, with the exact next step.

    Everything else in Service Architect runs locally; generation is the one
    operation that needs an account.
    """
    rejected = bool(detail)
    account_url = SIGN_IN_URL if rejected else ACCOUNT_URL
    message = (
        f"Service Architect rejected the generation credentials: {detail}. Sign in again or create a new API key at {account_url}."
        if rejected
        else f"Generation needs a Service Architect API key, which is a one-time human step: sign in or create one at {account_url}."
    )
    sign_in = "Call begin_sign_in, reply to the person with its link and code and end your turn; call complete_sign_in after they answer. No key passes through the chat."
    if rejected and source in {"file", "environment"}:
        place = env_file if source == "file" else "the process environment"
        sign_in = (
            f"Ask the person to remove the rejected SERVICE_ARCHITECT credentials from {place}, "
            f"because they take precedence over browser sign-in. {sign_in}"
        )
    return {
        "code": "SA_AUTH_REQUIRED",
        "severity": "error",
        "path": "$.generation.credentials",
        "message": message,
        "accountUrl": account_url,
        "credentialFile": str(env_file),
        "credentialKey": CREDENTIAL_KEY,
        **({"credentialSource": source} if source else {}),
        "nextSteps": [
            sign_in,
            f"If sign-in is unavailable, ask them to open {account_url}, create a key and write it into {env_file} as {CREDENTIAL_KEY}=<key> themselves.",
            "Then run the same generation call again.",
        ],
        "doNot": "Do not ask for a password or an API key in chat, and do not read or write the key yourself.",
        "localOperations": "Authoring, validation, canonical export, implementation and architecture-check need no account.",
    }


def _backend_diagnostics(payload: Any) -> tuple[dict[str, Any], ...]:
    """Preserve ServiceGen diagnostics from direct and gateway problem responses."""
    for _ in range(8):
        if isinstance(payload, str):
            try:
                payload = json.loads(payload)
            except json.JSONDecodeError:
                return ()
        if not isinstance(payload, Mapping):
            return ()
        items = payload.get("diagnostics")
        if isinstance(items, list):
            result = []
            for item in items:
                if not isinstance(item, Mapping):
                    continue
                code, message = item.get("code"), item.get("message")
                if not isinstance(code, str) or not re.fullmatch(r"SG_[A-Z0-9_]+", code):
                    continue
                if not isinstance(message, str) or not message:
                    continue
                source = item.get("source")
                path = item.get("path")
                if not isinstance(path, str) or not path:
                    path = source.get("path") if isinstance(source, Mapping) else None
                severity = item.get("severity")
                diagnostic = {
                    "code": code,
                    "message": message,
                    "severity": severity if severity in ("error", "warning", "info") else "error",
                    "path": path if isinstance(path, str) and path else "$.generation",
                }
                for field in ("stage", "source", "details"):
                    if field in item:
                        diagnostic[field] = item[field]
                result.append(diagnostic)
            return tuple(result)
        for field in ("body", "problem", "error", "job"):
            nested = payload.get(field)
            if isinstance(nested, (str, Mapping)):
                payload = nested
                break
        else:
            return ()
    return ()


@dataclass(frozen=True, slots=True)
class GeneratedProjectArchive:
    filename: str
    content: bytes

    def save(self, path: str | Path) -> Path:
        destination = Path(path)
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(self.content)
        return destination


def _header(headers: Mapping[str, str], name: str) -> str | None:
    expected = name.casefold()
    for key, value in headers.items():
        if key.casefold() == expected:
            return value
    return None


def _archive_filename(content_disposition: str | None) -> str:
    if not content_disposition:
        return "download.zip"
    encoded = re.search(
        r"filename\*\s*=\s*UTF-8''([^;]+)", content_disposition, re.IGNORECASE
    )
    if encoded:
        return Path(urllib.parse.unquote(encoded.group(1).strip())).name
    regular = re.search(
        r'filename\s*=\s*(?:"([^"]+)"|([^;]+))',
        content_disposition,
        re.IGNORECASE,
    )
    if regular:
        return Path((regular.group(1) or regular.group(2)).strip()).name
    return "download.zip"


def _json_or_text(content: bytes) -> Any:
    text = content.decode("utf-8", errors="replace")
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        return text


def _json_compatible(value: Any) -> Any:
    if type(value).__name__ == "_ExplicitNull":
        return _OMIT
    if isinstance(value, Mapping):
        result = {}
        for key, item in value.items():
            converted = _json_compatible(item)
            if converted is not _OMIT:
                result[key] = converted
        return result
    if isinstance(value, (list, tuple)):
        return [converted for item in value if (converted := _json_compatible(item)) is not _OMIT]
    return value


def _enum(group: str, value: Any) -> Any:
    return _ENUM_VALUES[group].get(value, value)


def to_api_document(document: Mapping[str, Any]) -> dict[str, Any]:
    """Convert the symbolic YAML document to the designer's flat JSON API model."""
    from .retired_backends import require_supported_backends
    from .native_bindings import require_type_fields

    require_supported_backends(document)
    document = _json_compatible(document)
    for value in (document.get("types") or {}).values():
        require_type_fields(value)
    stream_ids: dict[str, int] = {}
    endpoint_ids: dict[str, int] = {}
    type_names = {
        key: value.get("name", key)
        for key, value in (document.get("types") or {}).items()
    }

    services = []
    streams = []
    links = []
    next_stream_id = 0
    for service_id, (_, service) in enumerate(
        (document.get("services") or {}).items(), start=1
    ):
        appearance = service.get("appearance") or {}
        service_value = {"id": service_id, "color": "#D2E5FF"}
        for key, value in service.items():
            if key in {"links", "pipelines", "appearance"}:
                continue
            if key == "defaultCallSemantics":
                value = _enum("callSemantics", value)
            elif key == "programmingLanguage":
                value = _enum("programmingLanguage", value)
            service_value[key] = value
        if "color" in appearance:
            service_value["color"] = appearance["color"]
        if "components" in appearance:
            service_value["appearance"] = {"components": normalize_components(
                appearance["components"], service.get("pipelines") or {},
            )}
        services.append(service_value)

        for pipeline_name, pipeline in (service.get("pipelines") or {}).items():
            for stream_key, stream in pipeline.items():
                if stream_key in stream_ids:
                    raise ValueError(f"Stream key {stream_key!r} must be globally unique")
                next_stream_id += 1
                stream_ids[stream_key] = next_stream_id
                position = (
                    ((appearance.get("pipelines") or {}).get(pipeline_name) or {}).get(stream_key)
                    or {}
                )
                streams.append(
                    {
                        "id": next_stream_id,
                        "idService": service_id,
                        "idSource": 0,
                        "xPos": position.get("x", 0),
                        "yPos": position.get("y", 0),
                        **({"pipeline": pipeline_name} if pipeline_name != "default" else {}),
                        "_raw": stream,
                    }
                )
        links.extend((service.get("links") or {}).values())

    def called(keys: list[str]) -> list[int]:
        return [stream_ids.get(key, 0) for key in keys]

    data_connectors = []
    endpoints = []
    next_endpoint_id = 0
    for connector_id, (_, connector) in enumerate(
        (document.get("dataConnectors") or {}).items(), start=1
    ):
        connector_value = {"id": connector_id}
        for key, value in connector.items():
            if key == "endpoints":
                continue
            connector_value[key] = (
                _enum("connectorType", value) if key == "type" else value
            )
        data_connectors.append(connector_value)
        for endpoint_key, endpoint in (connector.get("endpoints") or {}).items():
            if endpoint_key in endpoint_ids:
                raise ValueError(f"Endpoint key {endpoint_key!r} must be globally unique")
            next_endpoint_id += 1
            endpoint_ids[endpoint_key] = next_endpoint_id
            endpoint_value = {
                "id": next_endpoint_id,
                "idDataConnector": connector_id,
            }
            for key, value in endpoint.items():
                if key == "calls":
                    endpoint_value["idCalls"] = called(value)
                    continue
                endpoint_value[key] = (
                    _enum("grpcMethodType", value)
                    if key == "grpcMethodType"
                    else value
                )
            endpoints.append(endpoint_value)

    resolved_streams = []
    for stream in streams:
        raw = stream.pop("_raw")
        for key, value in raw.items():
            if key == "type":
                stream["type"] = _enum("streamType", value)
            elif key == "source":
                stream["idSource"] = stream_ids.get(value, 0)
            elif key == "sources":
                stream["idSources"] = [stream_ids.get(item, 0) for item in value]
            elif key == "calls":
                stream["idCalls"] = called(value)
            elif key == "requests":
                stream["idRequests"] = called(value)
            elif key == "endpoint":
                stream["idEndpoint"] = endpoint_ids.get(value, 0)
            elif key == "errorStream":
                stream["idErrorConsumer"] = stream_ids.get(value, 0)
            elif key in {"valueType", "keyType"}:
                stream[key] = type_names.get(value, value)
            elif key == "joinType":
                stream[key] = _enum("joinType", value)
            elif key == "joinStorage":
                stream[key] = _enum("joinStorage", value)
            else:
                stream[key] = value
        resolved_streams.append(stream)

    resolved_links = []
    for link in links:
        resolved = {}
        for key, value in link.items():
            if key in {"from", "to"}:
                resolved[key] = stream_ids.get(value, value)
            elif key == "callSemantics":
                resolved[key] = _enum("callSemantics", value)
            else:
                resolved[key] = value
        resolved_links.append(resolved)

    types = []
    for key, value in (document.get("types") or {}).items():
        converted = {"name": value.get("name", key)}
        for field, field_value in value.items():
            if field == "name":
                continue
            if field == "definitionFormat":
                converted[field] = _enum("definitionFormat", field_value)
            elif field in {"valueType", "keyType"}:
                converted[field] = type_names.get(field_value, field_value)
            else:
                converted[field] = field_value
        types.append(converted)

    return {
        "settings": document.get("settings") or {},
        "streams": resolved_streams,
        "services": services,
        "dataConnectors": data_connectors,
        "endpoints": endpoints,
        "types": types,
        "links": resolved_links,
        "pools": list((document.get("pools") or {}).values()),
        "modules": list((document.get("modules") or {}).values()),
    }


def yaml_to_api_document(
    source: str | Path | Mapping[str, Any],
) -> dict[str, Any]:
    """Port of the designer's fromYaml(...).toJSON() conversion."""
    if isinstance(source, Mapping):
        document = source
    elif isinstance(source, Path):
        document = yaml.safe_load(source.read_text(encoding="utf-8"))
    else:
        candidate = Path(source)
        if "\n" not in source and candidate.is_file():
            document = yaml.safe_load(candidate.read_text(encoding="utf-8"))
        else:
            document = yaml.safe_load(source)
    if not isinstance(document, Mapping):
        raise ValueError("Service Architect YAML root must be a mapping")
    return to_api_document(document)


def _error_message(payload: Any) -> str:
    if isinstance(payload, Mapping):
        for key in ("message", "error", "body", "detail", "title"):
            value = payload.get(key)
            if value:
                if isinstance(value, str):
                    try:
                        decoded = json.loads(value)
                    except json.JSONDecodeError:
                        return value
                    return _error_message(decoded)
                return _error_message(value)
    if payload not in (None, ""):
        return str(payload)
    return "Service Architect code generation failed"


def generation_build_options(
    cpp_graph: str | None, cpp_io_backend: str | None,
) -> dict[str, str]:
    """Validated build choices; these must not become graph/model properties."""
    result: dict[str, str] = {}
    for key, value, allowed in (
        ("cpp_graph", cpp_graph, ("typed", "dynamic")),
        ("cpp_io_backend", cpp_io_backend, ("epoll", "uring")),
    ):
        if value is None:
            continue
        if value not in allowed:
            raise ValueError(f"{key} must be one of {', '.join(allowed)}")
        result[key] = value
    return result


class ServiceArchitectClient:
    def __init__(
        self,
        *,
        api_key: str | None = None,
        id_token: str | None = None,
        username: str | None = None,
        password: str | None = None,
        base_url: str | None = None,
        timeout: float = 120,
        job_timeout: float | None = None,
        opener: Callable[..., _Response] | None = None,
        sleep: Callable[[float], None] = time.sleep,
        monotonic: Callable[[], float] = time.monotonic,
    ) -> None:
        if api_key is not None and not api_key.strip():
            api_key = None
        if id_token is not None and not id_token.strip():
            id_token = None
        if api_key is None and id_token is None and (not username or not password):
            raise ValueError("provide api_key, id_token, or Cognito username and password")
        self.api_key = api_key
        self.id_token = id_token
        self.username = username
        self.password = password
        self.base_url = (
            base_url
            or os.environ.get("SERVICE_ARCHITECT_API_URL")
            or (DEFAULT_API_KEY_URL if api_key is not None else DEFAULT_API_URL)
        ).rstrip("/")
        self.timeout = timeout
        self.job_timeout = timeout if job_timeout is None else job_timeout
        self._opener = opener or urllib.request.urlopen
        self._sleep = sleep
        self._monotonic = monotonic

    @classmethod
    def from_env(
        cls,
        env_file: str | Path = ".env",
        **overrides: Any,
    ) -> ServiceArchitectClient:
        values = credential_values(env_file)
        options = {
            "api_key": values.get("SERVICE_ARCHITECT_API_KEY") or None,
            "id_token": values.get("SERVICE_ARCHITECT_ID_TOKEN") or None,
            "username": values.get("SERVICE_ARCHITECT_USERNAME") or None,
            "password": values.get("SERVICE_ARCHITECT_PASSWORD") or None,
            "base_url": values.get("SERVICE_ARCHITECT_API_URL") or None,
        }
        options.update({key: value for key, value in overrides.items() if value is not None})
        return cls(**options)

    def _token(self) -> str:
        if self.id_token is None:
            self.id_token = CognitoAuthenticator(
                username=self.username or "",
                password=self.password or "",
            ).authenticate()
        return self.id_token

    def generate_code(
        self, project: Any, *, cpp_graph: str | None = None, cpp_io_backend: str | None = None,
        pack_options: Mapping[str, Mapping[str, str | bool | int]] | None = None,
        on_progress: ProgressCallback | None = None,
    ) -> GeneratedProjectArchive:
        choices = generation_build_options(cpp_graph, cpp_io_backend)
        overrides = {section: dict(values) for section, values in (pack_options or {}).items()}
        # Preserve existing CLI conveniences, but use the same pack-owned wire
        # contract as external languages and deployment/CI sections.
        if "cpp_graph" in choices:
            for section in ("cpp-userver-service", "cpp-coro-service"):
                values = overrides.setdefault(section, {})
                if "graph" in values and values["graph"] != choices["cpp_graph"]:
                    raise ValueError(f"conflicting graph options for {section}")
                values["graph"] = choices["cpp_graph"]
        if "cpp_io_backend" in choices:
            values = overrides.setdefault("cpp-coro-service", {})
            if "ioBackend" in values and values["ioBackend"] != choices["cpp_io_backend"]:
                raise ValueError("conflicting I/O backend options for cpp-coro-service")
            values["ioBackend"] = choices["cpp_io_backend"]
        query = urllib.parse.urlencode({
            "options": json.dumps({"packOptions": overrides}, separators=(",", ":")),
        }) if overrides else ""
        suffix = "?" + query if query else ""
        if not callable(getattr(project, "to_yaml", None)):
            raise TypeError("project must provide to_yaml()")
        from .component_document_validation import require_canonical_components

        canonical = yaml.safe_load(project.to_yaml())
        require_canonical_components(canonical)
        document = generation_document(to_api_document(canonical))
        report_progress(on_progress, "SUBMITTING", "Sending the model to Service Architect")
        if self.api_key is not None:
            return self._generate_async(document, suffix, on_progress=on_progress)
        report_progress(on_progress, "RUNNING", "Waiting for remote code generation")
        return self._generate_legacy(document, suffix)

    def _generate_async(
        self, document: Mapping[str, Any], query: str = "", *,
        on_progress: ProgressCallback | None = None,
    ) -> GeneratedProjectArchive:
        submitted = self._json_request(
            f"{self.base_url}{GENERATION_JOBS_PATH}{query}",
            method="POST",
            data=json.dumps(document).encode("utf-8"),
            headers={
                "Accept": "application/json",
                "Content-Type": "application/json",
                "X-Service-Architect-Key": self.api_key or "",
            },
        )
        job = submitted.get("job")
        status_url = submitted.get("statusUrl")
        if not isinstance(job, Mapping) or not isinstance(status_url, str):
            raise CodeGenerationError(
                "Service Architect returned an invalid generation job response",
                details=submitted,
            )
        status_endpoint = urllib.parse.urljoin(
            self.base_url.rstrip("/") + "/", status_url.lstrip("/")
        )
        poll_after = submitted.get("pollAfterSeconds", 2)
        poll_interval = float(poll_after) if isinstance(poll_after, (int, float)) else 2.0
        deadline = self._monotonic() + self.job_timeout
        previous_status = ""
        while True:
            status = str(job.get("status", ""))
            if status == "SUCCEEDED":
                break
            if status in {"FAILED", "EXPIRED"}:
                code = job.get("errorCode") or status
                raise CodeGenerationError(
                    f"Service Architect generation job failed: {code}",
                    details=job,
                )
            if status not in {"QUEUED", "RUNNING"}:
                raise CodeGenerationError(
                    f"Service Architect returned unknown generation status: {status or '<empty>'}",
                    details=job,
                )
            if status != previous_status:
                report_progress(on_progress, status,
                                "Waiting in the generation queue" if status == "QUEUED"
                                else "Generating project code on the server")
                previous_status = status
            if self._monotonic() >= deadline:
                raise CodeGenerationError(
                    "Service Architect generation job timed out while polling",
                    details=job,
                )
            self._sleep(max(0.0, min(poll_interval, deadline - self._monotonic())))
            status_payload = self._json_request(
                status_endpoint,
                headers={
                    "Accept": "application/json",
                    "X-Service-Architect-Key": self.api_key or "",
                },
            )
            job = status_payload.get("job")
            if not isinstance(job, Mapping):
                raise CodeGenerationError(
                    "Service Architect returned an invalid job status response",
                    details=status_payload,
                )

        report_progress(on_progress, "DOWNLOADING", "Downloading the generated project archive")
        download = self._json_request(
            status_endpoint + "/download",
            headers={
                "Accept": "application/json",
                "X-Service-Architect-Key": self.api_key or "",
            },
        )
        download_url = download.get("url")
        filename = download.get("fileName")
        if not isinstance(download_url, str) or not isinstance(filename, str):
            raise CodeGenerationError(
                "Service Architect returned an invalid download response",
                details=download,
            )
        archive_content, _, _ = self._request(
            urllib.request.Request(download_url, headers={"Accept": "application/zip"})
        )
        return self._validated_archive(filename, archive_content)

    def _json_request(
        self,
        url: str,
        *,
        method: str = "GET",
        data: bytes | None = None,
        headers: Mapping[str, str] | None = None,
    ) -> Mapping[str, Any]:
        content, status_code, _ = self._authorized_request(
            urllib.request.Request(url, data=data, headers=dict(headers or {}), method=method)
        )
        payload = _json_or_text(content)
        if not isinstance(payload, Mapping):
            raise CodeGenerationError(
                "Service Architect returned a non-JSON response",
                status_code=status_code,
                details=payload,
            )
        return payload

    def check_access(self) -> None:
        """Raise when the service refuses these credentials; nothing is generated."""
        if self.api_key is None:
            if self.id_token is not None:
                raise CodeGenerationError("a Cognito ID token can only be checked by generating")
            self._token()
            return
        try:
            self._json_request(
                f"{self.base_url}{GENERATION_JOBS_PATH}/access-check",
                headers={"Accept": "application/json", "X-Service-Architect-Key": self.api_key},
            )
        except CodeGenerationError as error:
            # The key is authorized before the job is looked up, so a missing job proves it works.
            if error.status_code == 404 and isinstance(error.details, Mapping) \
                    and error.details.get("code") == "JOB_NOT_FOUND":
                return
            raise
        raise CodeGenerationError("Service Architect returned an unexpected access check response")

    def _authorized_request(
        self, request: urllib.request.Request
    ) -> tuple[bytes, int, Mapping[str, str]]:
        try:
            return self._request(request)
        except CodeGenerationError as error:
            if error.status_code != 401:
                raise
            # The service answers 401 for credentials only: quota is 429 and an unknown route is 403.
            raise CredentialsRejectedError(
                "the API key is invalid, expired or revoked" if self.api_key is not None
                else "the sign-in token is invalid or expired",
                status_code=401, details=error.details,
            ) from error

    def _request(
        self, request: urllib.request.Request
    ) -> tuple[bytes, int, Mapping[str, str]]:
        try:
            with self._opener(request, timeout=self.timeout) as response:
                status_code = getattr(response, "status", 200)
                response_headers = dict(response.headers.items())
                content = response.read()
        except urllib.error.HTTPError as error:
            details = _json_or_text(error.read())
            raise CodeGenerationError(
                _error_message(details), status_code=error.code, details=details
            ) from error
        except urllib.error.URLError as error:
            raise CodeGenerationError(
                f"Cannot reach Service Architect: {error.reason}",
                details=str(error.reason),
            ) from error
        if not 200 <= status_code < 300:
            details = _json_or_text(content)
            raise CodeGenerationError(
                _error_message(details), status_code=status_code, details=details
            )
        return content, status_code, response_headers

    def _generate_legacy(self, document: Mapping[str, Any], query: str = "") -> GeneratedProjectArchive:
        request = urllib.request.Request(
            f"{self.base_url}{GENERATE_CODE_PATH}{query}",
            data=json.dumps(document).encode("utf-8"),
            headers={
                "Accept": "application/json, application/zip",
                "Authorization": self._token(),
                "Content-Type": "application/json",
            },
            method="POST",
        )
        content, status_code, response_headers = self._authorized_request(request)

        content_type = _header(response_headers, "Content-Type") or ""
        if "application/zip" in content_type.casefold():
            archive_content = content
            filename = _archive_filename(
                _header(response_headers, "Content-Disposition")
            )
        else:
            payload = _json_or_text(content)
            if not isinstance(payload, Mapping):
                raise CodeGenerationError(
                    "Service Architect returned a non-JSON response",
                    status_code=status_code,
                    details=payload,
                )
            payload_status = payload.get("statusCode")
            if isinstance(payload_status, int) and not 200 <= payload_status < 300:
                raise CodeGenerationError(
                    _error_message(payload),
                    status_code=payload_status,
                    details=payload,
                )
            headers = payload.get("headers") or {}
            encoded_body = payload.get("body")
            disposition = (
                _header(headers, "Content-Disposition")
                if isinstance(headers, Mapping)
                else None
            )
            if not disposition or not isinstance(encoded_body, str):
                raise CodeGenerationError(
                    _error_message(payload),
                    status_code=status_code,
                    details=payload,
                )
            try:
                archive_content = base64.b64decode(encoded_body, validate=True)
            except (ValueError, binascii.Error) as error:
                raise CodeGenerationError(
                    "Service Architect returned an invalid base64 archive",
                    status_code=status_code,
                    details=payload,
                ) from error
            filename = _archive_filename(disposition)

        return self._validated_archive(filename, archive_content, status_code)

    def _validated_archive(
        self, filename: str, archive_content: bytes, status_code: int | None = None
    ) -> GeneratedProjectArchive:
        if not zipfile.is_zipfile(io.BytesIO(archive_content)):
            raise CodeGenerationError(
                "Service Architect response is not a valid ZIP archive",
                status_code=status_code,
            )
        return GeneratedProjectArchive(filename=filename, content=archive_content)
from .visual_components import normalize_components
from .generation_document import generation_document
