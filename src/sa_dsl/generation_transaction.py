from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import stat
import subprocess
import tempfile
import time
import zipfile
from pathlib import Path, PurePosixPath
from typing import Any, Callable

import yaml

from .auth import AuthenticationError, AuthenticationUnavailableError
from .code_generation import (
    CodeGenerationError,
    GeneratedProjectArchive,
    ServiceArchitectClient,
    authentication_diagnostic,
    credential_source,
    credential_values,
    generation_build_options,
    has_credentials,
)
from .execution import execute_project
from .destination_lock import DestinationBusyError, lock_generation_destination
from .manifest import ProjectManifest
from .generation_report import configuration_diagnostics, missing_configuration_values
from .generation_workspace import generation_directory, protect_authoring
from .mcp_workspace import WorkspaceBoundaryError
from .process_execution import run_bounded_process
from .semantic_diff import document_revision


PREVIEWS_RELATIVE_PATH = ".service-architect/previews"
PREVIEW_TTL_SECONDS = 15 * 60
# The first merge may also build the formatter images.
MERGE_TIMEOUT_SECONDS = 15 * 60
# The merge formats sources in Docker. These names select the Docker daemon, the
# package proxy and the formatting switch; none of them holds a credential.
MERGE_ENVIRONMENT = (
    "HOME", "LANG", "LC_ALL", "PATH", "TMPDIR",
    "DOCKER_CERT_PATH", "DOCKER_CONFIG", "DOCKER_CONTEXT", "DOCKER_HOST", "DOCKER_TLS_VERIFY",
    "DEPENDENCY_PROXY_DIR", "SERVICEGEN_MERGE_FORMAT",
)
MAX_ARCHIVE_FILES = 100_000
MAX_ARCHIVE_UNCOMPRESSED_BYTES = 2 * 1024 * 1024 * 1024
_PREVIEW_ID = re.compile(r"^[A-Za-z0-9_-]{20,128}$")
_IGNORED_DIRECTORIES = frozenset(
    {
        ".git",
        ".venv",
        "__pycache__",
        "build",
        "dist",
        "dist-test",
        "node_modules",
        "target",
        "tmp",
    }
)


class GenerationTransactionError(ValueError):
    def __init__(self, code: str, message: str, path: str = "$.generation") -> None:
        super().__init__(message)
        self.code = code
        self.path = path


class _CanonicalProject:
    def __init__(self, source: str) -> None:
        self._source = source

    def to_yaml(self) -> str:
        return self._source


def preview_generation_transaction(
    manifest: ProjectManifest,
    *,
    env_file: str = ".env",
    remove_stale: bool = False,
    cpp_graph: str | None = None,
    cpp_io_backend: str | None = None,
    client_factory: Callable[[Path], ServiceArchitectClient] = ServiceArchitectClient.from_env,
    now: Callable[[], float] = time.time,
    boundary_root: Path | None = None,
) -> dict[str, Any]:
    try:
        destination = generation_directory(manifest, boundary_root=boundary_root)
        workspace_revision = _workspace_revision(manifest.workspace)
        output_revision = _output_revision(destination)
    except (OSError, ValueError) as error:
        return _failure(manifest, "preview-generation", _transaction_error(error, "SA_GENERATION_PREVIEW_FAILED"))
    try:
        environment_path = _workspace_path(manifest.workspace, env_file)
    except ValueError as error:
        return _failure(manifest, "preview-generation", _transaction_error(error, "SA_GENERATION_PREVIEW_FAILED"))
    if not has_credentials(credential_values(environment_path)):
        return _authentication_failure(manifest, "preview-generation", env_file)
    exported = execute_project(manifest, "export")
    if not exported.succeeded:
        return _execution_payload("preview-generation", exported.to_payload())
    if exported.rendered_yaml is None:
        return _failure(
            manifest,
            "preview-generation",
            GenerationTransactionError(
                "SA_EXECUTION_PROTOCOL_ERROR",
                "Python authoring succeeded without returning canonical YAML",
                "$.authoring.entrypoint",
            ),
        )

    try:
        archive = client_factory(environment_path).generate_code(
            _CanonicalProject(exported.rendered_yaml),
            **generation_build_options(cpp_graph, cpp_io_backend),
        )
        if _workspace_revision(manifest.workspace) != workspace_revision or _output_revision(destination) != output_revision:
            raise GenerationTransactionError("SA_STALE_WORKSPACE", "workspace changed while generating; request a fresh preview")
        canonical_document = yaml.safe_load(exported.rendered_yaml)
        if not isinstance(canonical_document, dict):
            raise GenerationTransactionError(
                "SA_CANONICAL_INVALID", "canonical YAML must contain an object"
            )
        canonical_revision = document_revision(canonical_document)
        archive_revision = _bytes_revision(archive.content)
        created_at = int(now())
        preview_id = _new_preview_id()

        with tempfile.TemporaryDirectory(prefix="sa-generation-preview-") as temporary:
            staging = Path(temporary)
            archive_path = staging / "generated-project.zip"
            archive_path.write_bytes(archive.content)
            incoming = staging / "incoming"
            merge_script = _extract_merge_script(archive_path, incoming)
            protect_authoring(manifest, destination, merge_script.parent.parent, exported.source_files, env_file)
            report_path = staging / "merge-report.json"
            preview_destination = destination
            if not destination.exists():
                preview_destination = staging / "empty-output"
                preview_destination.mkdir()
            report = _run_merge(
                merge_script,
                archive_path,
                preview_destination,
                report_path,
                dry_run=True,
                remove_stale=remove_stale,
            )
            if _workspace_revision(manifest.workspace) != workspace_revision or _output_revision(destination) != output_revision:
                raise GenerationTransactionError(
                    "SA_PREVIEW_MUTATED_WORKSPACE",
                    "merge preview changed the workspace; inspect local merge hooks",
                )

            gaps = missing_configuration_values(merge_script.parent.parent, destination, report)
            metadata: dict[str, Any] = {
                "schemaVersion": "1.0",
                "previewId": preview_id,
                "project": manifest.name,
                "createdAt": created_at,
                "expiresAt": created_at + PREVIEW_TTL_SECONDS,
                "canonicalRevision": canonical_revision,
                "workspaceRevision": workspace_revision,
                "outputDirectory": str(destination),
                "outputRevision": output_revision,
                "sourceFiles": list(exported.source_files),
                "envFile": env_file,
                "archiveRevision": archive_revision,
                "archiveFilename": archive.filename,
                "removeStale": remove_stale,
                "buildOptions": generation_build_options(cpp_graph, cpp_io_backend),
            }
            metadata["previewRevision"] = _json_revision(metadata)
            preview_directory = _preview_directory(manifest.workspace, preview_id)
            preview_directory.mkdir(parents=True, exist_ok=False)
            _atomic_write(preview_directory / "archive.zip", archive.content)
            _atomic_write(
                preview_directory / "metadata.json",
                _json_bytes(metadata),
            )
            _atomic_write(preview_directory / "report.json", _json_bytes(report))
    except AuthenticationUnavailableError as error:
        return _failure(manifest, "preview-generation", GenerationTransactionError(
            "SA_GENERATION_PREVIEW_FAILED", str(error)))
    except AuthenticationError as error:
        return _authentication_failure(
            manifest, "preview-generation", env_file, detail=str(error),
            source=credential_source(environment_path))
    except (CodeGenerationError, GenerationTransactionError, OSError, ValueError) as error:
        if isinstance(error, CodeGenerationError) and error.diagnostics:
            return {
                "schemaVersion": "1.0",
                "operation": "preview-generation",
                "status": "failed",
                "project": {"name": manifest.name},
                "diagnostics": list(error.diagnostics),
            }
        transaction_error = _transaction_error(error, "SA_GENERATION_PREVIEW_FAILED")
        return _failure(manifest, "preview-generation", transaction_error)

    return {
        "schemaVersion": "1.0",
        "operation": "preview-generation",
        "status": "success",
        "project": {"name": manifest.name},
        "preview": {**metadata, "merge": report},
        "model": exported.model,
        "configurationValues": gaps,
        "diagnostics": [*exported.diagnostics, *configuration_diagnostics(gaps)],
    }


def apply_generation_transaction(
    manifest: ProjectManifest,
    *,
    preview_id: str,
    preview_revision: str,
    now: Callable[[], float] = time.time,
    boundary_root: Path | None = None,
) -> dict[str, Any]:
    try:
        destination = generation_directory(manifest, boundary_root=boundary_root)
        with lock_generation_destination(destination):
            return _apply_generation_transaction_locked(
                manifest, preview_id=preview_id, preview_revision=preview_revision,
                now=now, boundary_root=boundary_root,
            )
    except DestinationBusyError as error:
        return _failure(manifest, "apply-generation", GenerationTransactionError(
            "SA_GENERATION_APPLY_BUSY", str(error),
        ))
    except (OSError, ValueError) as error:
        return _failure(manifest, "apply-generation", _transaction_error(error, "SA_GENERATION_APPLY_FAILED"))


def _apply_generation_transaction_locked(
    manifest: ProjectManifest,
    *,
    preview_id: str,
    preview_revision: str,
    now: Callable[[], float],
    boundary_root: Path | None,
) -> dict[str, Any]:
    try:
        destination = generation_directory(manifest, boundary_root=boundary_root)
        directory = _preview_directory(manifest.workspace, preview_id)
        if any((directory / name).is_symlink() for name in ("metadata.json", "archive.zip", "applied.json")):
            raise GenerationTransactionError("SA_PREVIEW_INVALID", "preview files must not be symlinks")
        metadata = _read_json(directory / "metadata.json")
        if metadata.get("previewId") != preview_id:
            raise GenerationTransactionError(
                "SA_PREVIEW_INVALID", "preview metadata does not match its identifier"
            )
        if metadata.get("previewRevision") != preview_revision:
            raise GenerationTransactionError(
                "SA_STALE_PREVIEW",
                "preview revision does not match; request a fresh generation preview",
                "$.preview_revision",
            )
        unsigned = dict(metadata)
        stored_revision = unsigned.pop("previewRevision", None)
        if stored_revision != _json_revision(unsigned):
            raise GenerationTransactionError(
                "SA_PREVIEW_INVALID", "preview metadata integrity check failed"
            )
        if (directory / "applied.json").exists():
            raise GenerationTransactionError(
                "SA_PREVIEW_ALREADY_APPLIED", "generation preview was already applied"
            )
        if int(metadata.get("expiresAt", 0)) <= int(now()):
            raise GenerationTransactionError(
                "SA_PREVIEW_EXPIRED", "generation preview expired; request a new preview"
            )
        if metadata.get("project") != manifest.name:
            raise GenerationTransactionError(
                "SA_PREVIEW_INVALID", "generation preview belongs to another project"
            )
        if metadata.get("outputDirectory") != str(destination):
            raise GenerationTransactionError("SA_STALE_WORKSPACE", "generation output changed; request a fresh preview")
        current_workspace_revision = _workspace_revision(manifest.workspace)
        if current_workspace_revision != metadata.get("workspaceRevision") or _output_revision(destination) != metadata.get("outputRevision"):
            raise GenerationTransactionError(
                "SA_STALE_WORKSPACE",
                "workspace changed after preview; request a fresh generation preview",
            )
        archive_path = directory / "archive.zip"
        if _file_revision(archive_path) != metadata.get("archiveRevision"):
            raise GenerationTransactionError(
                "SA_PREVIEW_INVALID", "preview archive integrity check failed"
            )

        with tempfile.TemporaryDirectory(prefix="sa-generation-apply-") as temporary:
            staging = Path(temporary)
            merge_script = _extract_merge_script(archive_path, staging / "incoming")
            source_files = metadata.get("sourceFiles")
            env_file = metadata.get("envFile")
            if not isinstance(source_files, list) or any(not isinstance(item, str) for item in source_files) or not isinstance(env_file, str):
                raise GenerationTransactionError("SA_PREVIEW_INVALID", "preview source protection metadata is invalid")
            protect_authoring(manifest, destination, merge_script.parent.parent, tuple(source_files), env_file)
            destination.mkdir(parents=True, exist_ok=True)
            report = _run_merge(
                merge_script,
                archive_path,
                destination,
                staging / "merge-report.json",
                dry_run=False,
                remove_stale=bool(metadata.get("removeStale")),
            )
            gaps = missing_configuration_values(merge_script.parent.parent, destination, report)
        applied = {
            "schemaVersion": "1.0",
            "previewId": preview_id,
            "previewRevision": preview_revision,
            "appliedAt": int(now()),
            "workspaceRevision": _workspace_revision(manifest.workspace),
            "outputDirectory": str(destination),
            "outputRevision": _output_revision(destination),
            "merge": report,
        }
        _atomic_write(directory / "applied.json", _json_bytes(applied))
    except (GenerationTransactionError, OSError, ValueError) as error:
        transaction_error = _transaction_error(error, "SA_GENERATION_APPLY_FAILED")
        return _failure(manifest, "apply-generation", transaction_error)

    return {
        "schemaVersion": "1.0",
        "operation": "apply-generation",
        "status": "success",
        "project": {"name": manifest.name},
        "application": applied,
        "configurationValues": gaps,
        "diagnostics": configuration_diagnostics(gaps),
    }


def _extract_merge_script(archive_path: Path, destination: Path) -> Path:
    try:
        with zipfile.ZipFile(archive_path) as archive:
            members = archive.infolist()
            if len(members) > MAX_ARCHIVE_FILES:
                raise GenerationTransactionError(
                    "SA_ARCHIVE_LIMIT_EXCEEDED", "generated archive contains too many files"
                )
            if sum(member.file_size for member in members) > MAX_ARCHIVE_UNCOMPRESSED_BYTES:
                raise GenerationTransactionError(
                    "SA_ARCHIVE_LIMIT_EXCEEDED", "generated archive is too large when extracted"
                )
            for member in members:
                path = PurePosixPath(member.filename)
                mode = member.external_attr >> 16
                if (
                    not member.filename
                    or path.is_absolute()
                    or ".." in path.parts
                    or "\\" in member.filename
                    or stat.S_ISLNK(mode)
                ):
                    raise GenerationTransactionError(
                        "SA_ARCHIVE_INVALID_PATH",
                        f"generated archive contains unsafe path: {member.filename!r}",
                    )
            archive.extractall(destination)
            for member in members:
                mode = (member.external_attr >> 16) & 0o777
                extracted = destination.joinpath(*PurePosixPath(member.filename).parts)
                if mode and extracted.is_file():
                    extracted.chmod(mode)
    except zipfile.BadZipFile as error:
        raise GenerationTransactionError(
            "SA_ARCHIVE_INVALID", "generated artifact is not a valid ZIP archive"
        ) from error
    scripts = sorted(destination.glob("*/scripts/merge.generated.sh"))
    if not scripts:
        scripts = sorted(destination.glob("scripts/merge.generated.sh"))
    if len(scripts) != 1:
        raise GenerationTransactionError(
            "SA_MERGE_CONTRACT_UNSUPPORTED",
            "generated archive must contain exactly one scripts/merge.generated.sh",
        )
    return scripts[0]


def _run_merge(
    merge_script: Path,
    archive_path: Path,
    workspace: Path,
    report_path: Path,
    *,
    dry_run: bool,
    remove_stale: bool,
) -> dict[str, Any]:
    # Existing projects own their merge hooks and overwrite policy. Executing
    # an archive's fresh script would select its default hooks instead.
    installed_script = workspace / "scripts" / "merge.generated.sh"
    if installed_script.is_file():
        merge_script = installed_script
    command = ["bash", str(merge_script)]
    if dry_run:
        command.append("--dry-run")
    if remove_stale:
        command.append("--remove-stale")
    command.extend(["--report-json", str(report_path), str(archive_path)])
    environment = {
        key: os.environ[key]
        for key in MERGE_ENVIRONMENT
        if key in os.environ
    }
    # Hooks may need project-specific reproducible build inputs, but generation
    # credentials must not be inherited implicitly. The caller names inputs;
    # never log their values or copy the complete process environment.
    for name in os.environ.get("SERVICEGEN_MERGE_ENV_ALLOWLIST", "").split(","):
        name = name.strip()
        if not name:
            continue
        if re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", name) is None:
            raise GenerationTransactionError("SA_MERGE_ENV_INVALID", "Invalid merge environment variable name")
        if name in os.environ:
            environment[name] = os.environ[name]
    environment["SERVICEGEN_PROJECT_DIR_OVERRIDE"] = str(workspace.resolve())
    try:
        completed = run_bounded_process(
            command,
            cwd=workspace,
            env=environment,
            capture_output=True,
            text=True,
            timeout=MERGE_TIMEOUT_SECONDS,
            check=False,
        )
    except subprocess.TimeoutExpired as error:
        raise GenerationTransactionError(
            "SA_MERGE_TIMEOUT", "ServiceGen merge operation timed out"
        ) from error
    if not report_path.is_file():
        detail = completed.stderr.strip() or completed.stdout.strip()
        raise GenerationTransactionError(
            "SA_MERGE_CONTRACT_UNSUPPORTED",
            "ServiceGen merge did not produce its JSON report"
            + (f": {_bounded(detail)}" if detail else ""),
        )
    report = _read_json(report_path)
    expected_operation = "merge-preview" if dry_run else "merge-apply"
    if (
        report.get("schemaVersion") != "1.0"
        or report.get("operation") != expected_operation
        or report.get("status") not in {"success", "failed"}
        or not isinstance(report.get("summary"), dict)
        or not isinstance(report.get("files"), list)
    ):
        raise GenerationTransactionError(
            "SA_MERGE_PROTOCOL_ERROR", "ServiceGen merge returned an invalid JSON report"
        )
    if completed.returncode != 0 or report["status"] != "success":
        raise GenerationTransactionError(
            "SA_MERGE_FAILED",
            f"ServiceGen merge failed with exit code {completed.returncode}",
        )
    return report


def _workspace_revision(workspace: Path) -> str:
    digest = hashlib.sha256()
    root = workspace.resolve()
    for current, directories, files in os.walk(root, followlinks=False):
        relative_directory = Path(current).relative_to(root)
        directories[:] = sorted(
            directory
            for directory in directories
            if directory not in _IGNORED_DIRECTORIES
            and not (
                relative_directory.name == ".service-architect"
                and directory in {"previews", "edits"}
            )
        )
        for filename in sorted(files):
            relative = relative_directory / filename
            if relative.parts[-2:] == (".servicegen", "merge.log"):
                continue
            if relative.parts[-2:] == (".service-architect", "audit.jsonl"):
                continue
            path = root / relative
            digest.update(relative.as_posix().encode("utf-8") + b"\0")
            if path.is_symlink():
                digest.update(b"L\0" + os.readlink(path).encode("utf-8") + b"\0")
            else:
                digest.update(b"F\0")
                with path.open("rb") as source:
                    for block in iter(lambda: source.read(1024 * 1024), b""):
                        digest.update(block)
                digest.update(b"\0")
    return f"sha256:{digest.hexdigest()}"


def _preview_directory(workspace: Path, preview_id: str) -> Path:
    if not _PREVIEW_ID.fullmatch(preview_id):
        raise GenerationTransactionError(
            "SA_PREVIEW_INVALID", "preview ID has an invalid format", "$.preview_id"
        )
    root = _workspace_path(workspace, PREVIEWS_RELATIVE_PATH)
    directory = (root / preview_id).resolve(strict=False)
    if directory.parent != root:
        raise GenerationTransactionError(
            "SA_PREVIEW_INVALID", "preview ID resolves outside preview storage"
        )
    return directory


def _workspace_path(workspace: Path, relative_path: str) -> Path:
    candidate = Path(relative_path)
    if candidate.is_absolute() or ".." in candidate.parts or "\\" in relative_path:
        raise GenerationTransactionError(
            "SA_WORKSPACE_BOUNDARY_VIOLATION",
            "path must be relative to the project workspace",
        )
    root = workspace.resolve()
    destination = (root / candidate).resolve(strict=False)
    if destination != root and root not in destination.parents:
        raise GenerationTransactionError(
            "SA_WORKSPACE_BOUNDARY_VIOLATION", "path resolves outside the project workspace"
        )
    return destination


def _new_preview_id() -> str:
    import secrets

    return secrets.token_urlsafe(24)


def _output_revision(directory: Path) -> str | None:
    return _workspace_revision(directory) if directory.exists() else None


def _transaction_error(error: Exception, fallback_code: str) -> GenerationTransactionError:
    if isinstance(error, GenerationTransactionError):
        return error
    code = "SA_WORKSPACE_BOUNDARY_VIOLATION" if isinstance(error, WorkspaceBoundaryError) else fallback_code
    return GenerationTransactionError(code, str(error))


def _file_revision(path: Path) -> str:
    return _bytes_revision(path.read_bytes())


def _bytes_revision(value: bytes) -> str:
    return f"sha256:{hashlib.sha256(value).hexdigest()}"


def _json_revision(value: dict[str, Any]) -> str:
    return _bytes_revision(_json_bytes(value))


def _json_bytes(value: dict[str, Any]) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":")).encode("utf-8") + b"\n"


def _read_json(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise GenerationTransactionError(
            "SA_MERGE_PROTOCOL_ERROR", f"JSON document must be an object: {path.name}"
        )
    return value


def _atomic_write(path: Path, content: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(f".{path.name}.tmp.{os.getpid()}")
    temporary.write_bytes(content)
    temporary.replace(path)


def _execution_payload(operation: str, payload: dict[str, Any]) -> dict[str, Any]:
    result = dict(payload)
    result["operation"] = operation
    return result


def _authentication_failure(
    manifest: ProjectManifest, operation: str, env_file: str, *, detail: str = "", source: str | None = None
) -> dict[str, Any]:
    return {
        "schemaVersion": "1.0",
        "operation": operation,
        "status": "failed",
        "project": {"name": manifest.name},
        "diagnostics": [authentication_diagnostic(env_file, detail=detail, source=source)],
    }


def _failure(
    manifest: ProjectManifest,
    operation: str,
    error: GenerationTransactionError,
) -> dict[str, Any]:
    return {
        "schemaVersion": "1.0",
        "operation": operation,
        "status": "failed",
        "project": {"name": manifest.name},
        "diagnostics": [
            {
                "code": error.code,
                "severity": "error",
                "path": error.path,
                "message": str(error),
            }
        ],
    }


def _bounded(value: str, limit: int = 1000) -> str:
    return value if len(value) <= limit else f"{value[:limit]}..."
