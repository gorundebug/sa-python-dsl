from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any, Literal

from .auth import AuthenticationError, AuthenticationUnavailableError
from .code_generation import (
    CodeGenerationError,
    ServiceArchitectClient,
    authentication_diagnostic,
    credential_source,
    credential_values,
    generation_build_options,
    has_credentials,
)
from .execution import execute_project
from .manifest import ProjectManifest
from .generation_progress import ProgressCallback, report_progress


@dataclass(frozen=True, slots=True)
class GenerationResult:
    status: Literal["success", "failed"]
    project_name: str
    diagnostics: tuple[dict[str, Any], ...] = ()
    artifact: str | None = None
    source_files: tuple[str, ...] = ()

    @property
    def succeeded(self) -> bool:
        return self.status == "success"

    def to_payload(self) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "schemaVersion": "1.0",
            "operation": "generate",
            "status": self.status,
            "project": {"name": self.project_name},
            "diagnostics": list(self.diagnostics),
        }
        if self.artifact is not None:
            payload["artifact"] = {"kind": "generated-project-zip", "path": self.artifact}
        return payload


class _CanonicalProject:
    def __init__(self, source: str) -> None:
        self._source = source

    def to_yaml(self) -> str:
        return self._source


def generate_project_archive(
    manifest: ProjectManifest,
    *,
    output: str | None = None,
    env_file: str = ".env",
    cpp_graph: str | None = None,
    cpp_io_backend: str | None = None,
    on_progress: ProgressCallback | None = None,
    job_timeout: float | None = None,
) -> GenerationResult:
    try:
        environment_path = _workspace_path(manifest.workspace, env_file)
    except ValueError as error:
        return _failure(manifest, "SA_CODE_GENERATION_FAILED", str(error), "$.generation")
    if not has_credentials(credential_values(environment_path)):
        return _authentication_failure(manifest, env_file)
    report_progress(on_progress, "EXPORTING", "Evaluating Python DSL and preparing the model")
    exported = execute_project(manifest, "export")
    if not exported.succeeded:
        return GenerationResult(
            status="failed",
            project_name=manifest.name,
            diagnostics=exported.diagnostics,
        )
    if exported.rendered_yaml is None:
        return _failure(
            manifest,
            "SA_EXECUTION_PROTOCOL_ERROR",
            "Python authoring succeeded without returning canonical YAML",
            "$.authoring.entrypoint",
        )

    try:
        client = ServiceArchitectClient.from_env(environment_path, job_timeout=job_timeout)
        archive = client.generate_code(
            _CanonicalProject(exported.rendered_yaml),
            **generation_build_options(cpp_graph, cpp_io_backend),
            on_progress=on_progress,
        )
        relative_output = output or f"dist/{archive.filename}"
        destination = _workspace_path(manifest.workspace, relative_output)
        destination.parent.mkdir(parents=True, exist_ok=True)
        temporary = destination.with_name(f".{destination.name}.tmp")
        temporary.write_bytes(archive.content)
        temporary.replace(destination)
    except AuthenticationUnavailableError as error:
        return _failure(manifest, "SA_CODE_GENERATION_FAILED", str(error), "$.generation")
    except AuthenticationError as error:
        return _authentication_failure(
            manifest, env_file, detail=str(error), source=credential_source(environment_path))
    except (CodeGenerationError, OSError, ValueError) as error:
        if isinstance(error, CodeGenerationError) and error.diagnostics:
            return GenerationResult(
                status="failed",
                project_name=manifest.name,
                diagnostics=error.diagnostics,
            )
        return _failure(
            manifest,
            "SA_CODE_GENERATION_FAILED",
            str(error),
            "$.generation",
        )

    return GenerationResult(
        status="success",
        project_name=manifest.name,
        artifact=relative_output,
        source_files=exported.source_files,
    )


def _workspace_path(workspace: Path, relative_path: str) -> Path:
    candidate = Path(relative_path)
    if candidate.is_absolute() or ".." in candidate.parts:
        raise ValueError("path must be relative to the project workspace")
    destination = (workspace / candidate).resolve()
    root = workspace.resolve()
    if destination != root and root not in destination.parents:
        raise ValueError("path resolves outside the project workspace")
    return destination


def _authentication_failure(
    manifest: ProjectManifest, env_file: str, *, detail: str = "", source: str | None = None
) -> GenerationResult:
    return GenerationResult(
        status="failed",
        project_name=manifest.name,
        diagnostics=(authentication_diagnostic(env_file, detail=detail, source=source),),
    )


def _failure(
    manifest: ProjectManifest, code: str, message: str, path: str
) -> GenerationResult:
    return GenerationResult(
        status="failed",
        project_name=manifest.name,
        diagnostics=(
            {
                "code": code,
                "severity": "error",
                "path": path,
                "message": message,
            },
        ),
    )
