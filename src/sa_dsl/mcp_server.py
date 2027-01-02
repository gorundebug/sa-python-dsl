from __future__ import annotations

import json
import argparse
import difflib
from urllib.parse import quote, unquote

from .project_resources import ProjectResources
import os
import time
from pathlib import Path
from typing import Annotated, Any, Literal

import anyio
import yaml
from mcp.server import MCPServer
from mcp.server.mcpserver import Context
from mcp.types import CallToolResult, TextContent, ToolAnnotations

from .auth import load_env
from .review_queue import ReviewCitation, ReviewVerdict, add_open_questions, compact_review_summary, inspect_next_task, run_review_command, with_answer_format
from .canonical_examples import find_examples, select_examples
from .task_context import build_task_context, generated_task_graph
from .business_tasks import BusinessTaskError, compact_task, task_path, inspect_business_tasks as inspect_tasks, tasks_by_owner, tasks_for_file, run_verification as execute_verification
from .activity_diagram import build_activity_diagram
from .designer import DEFAULT_ASSET_BASE, SNAPSHOT_META_KEY, DesignerSnapshot, DesignerSnapshotServer, designer_document, make_snapshot, validate_asset_base
from .doctor import diagnose_project
from .execution import execute_project, write_canonical_yaml
from .generation import generate_project_archive
from .generation_access import BrowserSignIn, SignInError, sign_in_api_url, verify_access
from .code_generation import credential_source, credential_values
from .generation_transaction import PREVIEWS_RELATIVE_PATH, apply_generation_transaction, preview_generation_transaction
from .graph_view import CanonicalGraph, GraphViewError, view_graph
from .generation_report import compact_merge, implementation_steps
from .generation_workspace import generation_directory
from .verification_report import compact_verification, store_verification
from .manifest import ManifestError, ProjectManifest, load_manifest
from .migration import import_yaml_project as import_yaml_project_application
from .mcp_workspace import WorkspaceBoundary, WorkspaceBoundaryError, project_hint
from .mcp_resources import catalog_resource, json_resource, rule_resource
from .architecture_guidance import GUIDANCE_RESOURCES, SERVER_INSTRUCTIONS
from .architecture_objects import architecture_object_index, describe_architecture_object as describe_object
from .project_init import initialize_project
from .operation_audit import read_audit, record_operation_safely as record_operation
from .semantic_diff import SemanticDiffError, preview_architecture_diff as build_architecture_diff
from .servicegen_capabilities import (
    CACHE_RELATIVE_PATH,
    CapabilityError,
    fetch_capabilities,
    language_capability,
    load_cached_capabilities,
    save_capabilities,
)
from .servicegen_validation import (
    ValidationContractError,
    attach_remediation,
    diagnostic_descriptor,
    fetch_validation_contract,
    load_validation_contract,
    save_validation_contract,
)


mcp = MCPServer("Service Architect", instructions=SERVER_INSTRUCTIONS)

from .mcp_authoring import register_authoring_tools

register_authoring_tools(mcp, lambda: _workspace.root)
UI_RESOURCE_URI = "ui://service-architect/designer"
_workspace = WorkspaceBoundary(Path.cwd())
_snapshot_server: DesignerSnapshotServer | None = None


def configure_workspace(path: str | Path) -> None:
    global _workspace
    _workspace = WorkspaceBoundary(path)


def _project_path(path: str) -> Path:
    return _workspace.resolve_project(path)


def _metadata_base_url(workspace: Path, base_url: str | None, env_file: str) -> str | None:
    """Select the generation backend without giving public metadata its secrets."""
    if base_url is not None:
        return base_url
    if "SERVICE_ARCHITECT_API_URL" in os.environ:
        return os.environ["SERVICE_ARCHITECT_API_URL"] or None
    relative = Path(env_file)
    if relative.is_absolute() or ".." in relative.parts or "\\" in env_file or "\x00" in env_file:
        raise WorkspaceBoundaryError("metadata environment file must be relative to the Python project")
    root = workspace.resolve()
    path = (root / relative).resolve()
    if not path.is_relative_to(root):
        raise WorkspaceBoundaryError("metadata environment file escapes the Python project")
    return load_env(path).get("SERVICE_ARCHITECT_API_URL") or None


@mcp.tool(
    title="Explain a Service Architect object",
    annotations=ToolAnnotations(read_only_hint=True, open_world_hint=False),
)
def describe_architecture_object(kind: str = "index", language: str | None = None) -> dict[str, Any]:
    """Explain when to use an object, alternatives, exact Python factories and patterns.

    Use index to discover object kinds, then request e.g. map, connection,
    substream, http-endpoint or grpc-endpoint. For joins, delays, HTTP and gRPC it
    also returns runtimeContract: when the generated function is called and what its
    result means. Before implementing one, pass language (go, python, typescript,
    rust, cpp-userver or cpp-coro) to add the differences of that runtime and a
    tested example, instead of searching the SDK sources. Never executes project Python.
    """
    if kind == "index":
        return {"operation": "describe-architecture-object", "status": "success", **architecture_object_index()}
    return {"operation": "describe-architecture-object", **describe_object(kind, language)}


def _asset_base() -> str:
    return validate_asset_base(
        os.getenv("SERVICE_ARCHITECT_DESIGNER_ASSET_BASE", DEFAULT_ASSET_BASE)
    )


def _asset_origin() -> str:
    from urllib.parse import urlparse

    parsed = urlparse(_asset_base())
    return f"{parsed.scheme}://{parsed.netloc}"


def _designer_server() -> DesignerSnapshotServer:
    global _snapshot_server
    if _snapshot_server is None:
        _snapshot_server = DesignerSnapshotServer(asset_base=_asset_base())
    return _snapshot_server


@mcp.resource(
    UI_RESOURCE_URI,
    name="Service Architect Designer",
    description="Read-only visual Service Architect graph for an exact canonical revision.",
    mime_type="text/html;profile=mcp-app",
    meta={
        "ui": {
            "prefersBorder": False,
            "csp": {
                "resourceDomains": [_asset_origin(), "blob:"],
                "connectDomains": [],
            },
        },
        "openai/widgetDescription": "Read-only Service Architect graph and object inspector.",
        "openai/widgetCSP": {
            "resource_domains": [_asset_origin(), "blob:"],
            "connect_domains": [],
        },
    },
)
def designer_ui() -> str:
    return designer_document(_asset_base())


@mcp.resource("servicegen://semantics/{topic}")
def semantics_resource(topic: str) -> str:
    return catalog_resource("semantics", topic)


@mcp.resource("servicegen://authoring/{topic}")
def authoring_resource(topic: str) -> str:
    return catalog_resource("authoring", topic)


@mcp.resource("servicegen://rules/{rule_id}")
def architecture_rule_resource(rule_id: str) -> str:
    return rule_resource(rule_id)


@mcp.resource("servicegen://schema/{topic}")
def schema_resource(topic: str) -> str:
    return catalog_resource("schema", topic)


@mcp.resource("servicegen://examples/{topic}")
def examples_resource(topic: str) -> str:
    return catalog_resource("examples", topic)


@mcp.resource("servicegen://patterns/{topic}")
def patterns_resource(topic: str) -> str:
    return catalog_resource("patterns", topic)


_project_resources = ProjectResources(lambda: _workspace, lambda operation, error: _manifest_failure(operation, error))


def _attach_project_remediation(payload: dict[str, Any], manifest: Any, project: str) -> dict[str, Any]:
    payload = attach_remediation(payload, manifest.workspace)
    template = _project_resources.references(project)["validationRule"]
    for diagnostic in payload.get("diagnostics", []):
        if isinstance(diagnostic, dict) and isinstance(diagnostic.get("validationRuleUri"), str):
            diagnostic["validationRuleUri"] = template.replace("{code}", quote(diagnostic["code"], safe=""))
    return payload


@mcp.resource("servicegen://project/{project}/capabilities/{language}")
def project_language_resource(project: str, language: str) -> str:
    return _project_resources.language(unquote(project), unquote(language))


@mcp.resource("servicegen://project/{project}/validation/rules/{code}")
def project_validation_rule_resource(project: str, code: str) -> str:
    return _project_resources.rule(unquote(project), unquote(code))


@mcp.resource("servicegen://project/{project}/{kind}")
def project_resource(project: str, kind: str) -> str:
    return _project_resources.read(unquote(project), kind)


@mcp.resource("servicegen://workspace/current/capabilities")
def workspace_capabilities_resource() -> str:
    try:
        return json_resource(load_cached_capabilities(_workspace.root))
    except CapabilityError as error:
        return json_resource({
            "schemaVersion": "1.0",
            "status": "unavailable",
            "message": str(error),
            "refreshTool": "refresh_capabilities",
        })


@mcp.resource("servicegen://capabilities/{language}")
def language_capabilities_resource(language: str) -> str:
    try:
        return json_resource(
            language_capability(load_cached_capabilities(_workspace.root), language)
        )
    except CapabilityError as error:
        return json_resource({
            "schemaVersion": "1.0",
            "status": "unavailable",
            "message": str(error),
            "refreshTool": "refresh_capabilities",
            "workspaceResource": "servicegen://workspace/current/capabilities",
        })


@mcp.resource("servicegen://workspace/current/validation-contract")
def workspace_validation_contract_resource() -> str:
    try:
        return json_resource(load_validation_contract(_workspace.root))
    except ValidationContractError as error:
        return json_resource({
            "schemaVersion": "1.0",
            "status": "unavailable",
            "message": str(error),
            "refreshTool": "refresh_validation_contract",
        })


@mcp.resource("servicegen://validation/rules/{code}")
def validation_rule_resource(code: str) -> str:
    return _project_resources.rule(".", code)


@mcp.resource("servicegen://workspace/current/source")
def workspace_source_resource() -> str:
    return _project_resources.read(".", "source")


@mcp.resource("servicegen://workspace/current/dsl")
def workspace_dsl_resource() -> str:
    return _project_resources.read(".", "dsl")


@mcp.resource("servicegen://workspace/current/graph")
def workspace_graph_resource() -> str:
    return _project_resources.read(".", "graph")


@mcp.resource("servicegen://workspace/current/tasks")
def workspace_tasks_resource() -> str:
    return _project_resources.read(".", "tasks")


@mcp.resource("servicegen://workspace/current/dsl-full")
def workspace_full_dsl_resource() -> str:
    return _project_resources.read(".", "dsl-full")


@mcp.resource("servicegen://workspace/current/graph-full")
def workspace_full_graph_resource() -> str:
    return _project_resources.read(".", "graph-full")


@mcp.resource("servicegen://workspace/current/tasks-full")
def workspace_full_tasks_resource() -> str:
    return _project_resources.read(".", "tasks-full")


@mcp.resource("servicegen://workspace/current/audit")
def workspace_audit_resource() -> str:
    return _project_resources.read(".", "audit")


@mcp.tool(
    title="Inspect Service Architect project",
    annotations=ToolAnnotations(read_only_hint=True, open_world_hint=False),
)
def inspect_project(project_path: str = ".") -> dict[str, Any]:
    """Read project mode, entrypoint, canonical output, and generation targets.

    This operation reads only .service-architect/project.yaml. It never imports
    or executes the project's Python authoring code.
    """

    try:
        manifest = load_manifest(_project_path(project_path))
        return {**manifest.inspect_payload(), "resources": _project_resources.references(project_path),
                "guidance": GUIDANCE_RESOURCES}
    except (ManifestError, WorkspaceBoundaryError) as error:
        return _manifest_failure("inspect", error)


@mcp.tool(
    title="Check Service Architect project integration",
    annotations=ToolAnnotations(read_only_hint=True, open_world_hint=False),
)
def doctor(project_path: str = ".", env_file: str = ".env") -> dict[str, Any]:
    """Check package, manifest, credentials and merge compatibility without executing Python."""

    try:
        project = _project_path(project_path)
    except WorkspaceBoundaryError as error:
        return _manifest_failure("doctor", error)
    return {"operation": "doctor", **diagnose_project(project, env_file=env_file, boundary_root=_workspace.root)}


@mcp.tool(
    title="Refresh ServiceGen capabilities",
    annotations=ToolAnnotations(
        open_world_hint=True,
        destructive_hint=False,
        idempotent_hint=True,
    ),
)
def refresh_capabilities(
    project_path: str = ".",
    base_url: str | None = None,
    env_file: str = ".env",
) -> dict[str, Any]:
    """Cache public capabilities from the selected generation backend.

    An explicit base_url overrides SERVICE_ARCHITECT_API_URL from the environment
    or project env_file. Credentials are never sent to this public endpoint.
    """

    try:
        manifest = load_manifest(_project_path(project_path))
        document = fetch_capabilities(_metadata_base_url(manifest.workspace, base_url, env_file))
        output = save_capabilities(manifest.workspace, document)
    except (ManifestError, WorkspaceBoundaryError) as error:
        return _manifest_failure("refresh-capabilities", error)
    except (CapabilityError, OSError, UnicodeError) as error:
        return _failure(
            "refresh-capabilities",
            "SA_CAPABILITY_REFRESH_FAILED",
            str(error),
            "$.servicegen.capabilities",
        )
    return {
        "schemaVersion": "1.0",
        "operation": "refresh-capabilities",
        "status": "success",
        "output": output.relative_to(manifest.workspace).as_posix(),
        "capabilities": {
            "schemaVersion": document["schemaVersion"],
            "servicegenVersion": document["servicegenVersion"],
            "apiRevision": document["apiRevision"],
            "revision": document["revision"],
            "languages": [item["name"] for item in document["languages"]],
        },
        "diagnostics": [],
    }


@mcp.tool(
    title="Refresh ServiceGen validation contract",
    annotations=ToolAnnotations(
        open_world_hint=True,
        destructive_hint=False,
        idempotent_hint=True,
    ),
)
def refresh_validation_contract(
    project_path: str = ".",
    base_url: str | None = None,
    env_file: str = ".env",
) -> dict[str, Any]:
    """Cache public validation metadata from the selected generation backend.

    Uses the same URL precedence and project-local env_file as capabilities;
    credentials are never sent to this public endpoint.
    """

    try:
        manifest = load_manifest(_project_path(project_path))
        document = fetch_validation_contract(_metadata_base_url(manifest.workspace, base_url, env_file))
        output = save_validation_contract(manifest.workspace, document)
    except (ManifestError, WorkspaceBoundaryError) as error:
        return _manifest_failure("refresh-validation-contract", error)
    except (ValidationContractError, OSError, UnicodeError) as error:
        return _failure(
            "refresh-validation-contract",
            "SA_VALIDATION_CONTRACT_REFRESH_FAILED",
            str(error),
            "$.servicegen.validationContract",
        )
    return {
        "schemaVersion": "1.0",
        "operation": "refresh-validation-contract",
        "status": "success",
        "output": output.relative_to(manifest.workspace).as_posix(),
        "contract": {
            "schemaVersion": document["schemaVersion"],
            "servicegenVersion": document["servicegenVersion"],
            "diagnosticSchemaVersion": document["diagnosticSchemaVersion"],
            "capabilityRevision": document["capabilityRevision"],
            "revision": document["revision"],
            "diagnostics": len(document["diagnostics"]),
        },
        "diagnostics": [],
    }


@mcp.tool(
    title="Validate Service Architect project",
    annotations=ToolAnnotations(open_world_hint=False, destructive_hint=False),
)
def validate_project(project_path: str = ".") -> dict[str, Any]:
    """Execute the declared typed Python model and return validation diagnostics."""

    try:
        manifest = load_manifest(_project_path(project_path))
    except (ManifestError, WorkspaceBoundaryError) as error:
        return _manifest_failure("validate", error)
    return _attach_project_remediation(
        execute_project(manifest, "validate").to_payload(), manifest, project_path
    )


@mcp.tool(
    title="Export canonical Service Architect YAML",
    annotations=ToolAnnotations(
        open_world_hint=False,
        destructive_hint=False,
        idempotent_hint=True,
    ),
)
def export_project(
    project_path: str = ".", output: str | None = None
) -> dict[str, Any]:
    """Validate typed Python and atomically write its canonical YAML artifact."""

    try:
        manifest = load_manifest(_project_path(project_path))
    except (ManifestError, WorkspaceBoundaryError) as error:
        return _manifest_failure("export", error)
    result = execute_project(manifest, "export")
    if not result.succeeded:
        return result.to_payload()
    if result.rendered_yaml is None:
        return _failure(
            "export",
            "SA_EXECUTION_PROTOCOL_ERROR",
            "Python authoring succeeded without returning canonical YAML",
            "$.authoring.entrypoint",
        )
    try:
        artifact_path = write_canonical_yaml(manifest, result.rendered_yaml, output)
    except (OSError, ValueError) as error:
        return _failure(
            "export",
            "SA_CANONICAL_WRITE_FAILED",
            str(error),
            "$.canonical.output",
        )
    return result.to_payload(output=artifact_path)


@mcp.tool(
    title="Create a Service Architect project",
    annotations=ToolAnnotations(read_only_hint=False, open_world_hint=False, destructive_hint=False, idempotent_hint=False),
)
def init_project(name: str | None = None) -> dict[str, Any]:
    """Create an empty architecture project in this workspace, for a new system.

    Adds one folder, <workspace>-architecture, with project.py, the manifest and
    an empty .env, and refuses when it exists. Generated services are placed
    beside it. name is the readable project name, by default the workspace folder
    name; the manifest and project.py must keep the same one. For an existing
    canonical YAML use import_yaml_project instead.
    """
    result = initialize_project(_workspace.root, name=name)
    if result["status"] != "success":
        return _failure("init-project", "SA_PROJECT_INIT_FAILED", result["message"], "$.workspace")
    project_path = Path(result["directory"]).relative_to(_workspace.root).as_posix()
    return {
        "schemaVersion": "1.0", "operation": "init-project", "status": "success",
        "project": {"name": result["name"]},
        "projectPath": project_path,
        "sourceFile": f"{project_path}/{result['source']}",
        "generationDirectory": ".",
        "nextSteps": [
            f'Pass project_path="{project_path}" to every other tool.',
            f"Describe types, connectors, services and pipelines in sourceFile. Keep Project(name={result['name']!r}): it "
            "must match the manifest. describe_architecture_object gives the "
            "exact factories; servicegen://patterns/index lists complete examples.",
            "Then validate_project, designer_view, preview_generation and apply_generation.",
        ],
        "diagnostics": [],
    }


_browser_sign_in = BrowserSignIn()


@mcp.tool(
    title="Start browser sign-in for generation",
    annotations=ToolAnnotations(open_world_hint=True, destructive_hint=False, idempotent_hint=False),
)
def begin_sign_in(project_path: str = ".", env_file: str = ".env") -> dict[str, Any]:
    """Start sign-in when generation reports SA_AUTH_REQUIRED.

    Reply with the returned link and code, ask the person to approve only if the
    page shows the same code, and end your turn. Call complete_sign_in after they
    answer. Never ask for a password or an API key.
    """
    try:
        path = _credentials_file(project_path, env_file)
    except (ManifestError, WorkspaceBoundaryError) as error:
        return _manifest_failure("begin-sign-in", error)
    source = credential_source(path)
    if source in {"environment", "file"}:
        place = env_file if source == "file" else "the process environment"
        return _failure(
            "begin-sign-in", "SA_CREDENTIAL_OVERRIDES_SIGN_IN",
            f"{place} already configures Service Architect credentials, which take precedence over browser sign-in. "
            "Call verify_generation_access; if they are rejected, ask the person to remove them first.",
            "$.generation.credentials")
    selected = credential_values(path).get("SERVICE_ARCHITECT_API_URL")
    if selected and selected.rstrip("/") != sign_in_api_url():
        return _failure(
            "begin-sign-in", "SA_SIGN_IN_OTHER_SERVICE",
            f"{env_file} selects another API URL, and a browser sign-in key is never sent there. "
            "Ask the person to configure SERVICE_ARCHITECT_API_KEY for that service.",
            "$.generation.credentials")
    try:
        started = _browser_sign_in.begin()
    except SignInError as error:
        return _failure("begin-sign-in", error.code, str(error), "$.generation.credentials")
    return {
        "schemaVersion": "1.0", "operation": "begin-sign-in", "status": "success", "diagnostics": [], **started,
        "nextSteps": [
            "Reply to the person now: show verificationUrl and userCode exactly as returned, and tell them to approve "
            "only if the page shows the same code and to answer here when they have.",
            "End your turn with that reply. The person cannot see the link until you do, so do not call "
            "complete_sign_in in this turn.",
            "When they answer, call complete_sign_in and repeat the generation.",
        ],
    }


@mcp.tool(
    title="Finish browser sign-in for generation",
    annotations=ToolAnnotations(open_world_hint=True, destructive_hint=False, idempotent_hint=False),
)
async def complete_sign_in(wait_seconds: int = 45) -> dict[str, Any]:
    """Store the key outside the project once the person has approved.

    Call it after the person answers that they approved, not right after
    begin_sign_in: they have not seen the link yet. signIn is signed_in, pending
    (ask whether they approved, do not poll), denied or expired (start again only
    if the person wants to). The key itself is never returned.
    """
    try:
        result = await anyio.to_thread.run_sync(lambda: _browser_sign_in.complete(wait_seconds))
    except SignInError as error:
        return _failure("complete-sign-in", error.code, str(error), "$.generation.credentials")
    return {"schemaVersion": "1.0", "operation": "complete-sign-in",
            "status": "failed" if result["signIn"] in {"denied", "expired"} else "success",
            "diagnostics": [], **result}


@mcp.tool(
    title="Check generation access",
    annotations=ToolAnnotations(read_only_hint=True, open_world_hint=True),
)
async def verify_generation_access(project_path: str = ".", env_file: str = ".env") -> dict[str, Any]:
    """Ask the service whether the configured key works, without generating anything.

    access is ok, missing, rejected or unknown (the service could not be asked).
    """
    try:
        path = _credentials_file(project_path, env_file)
    except (ManifestError, WorkspaceBoundaryError) as error:
        return _manifest_failure("verify-generation-access", error)
    result = await anyio.to_thread.run_sync(lambda: verify_access(path, label=env_file, timeout=20))
    return {"schemaVersion": "1.0", "operation": "verify-generation-access",
            "status": "success" if result["access"] == "ok" else "failed", **result}


def _credentials_file(project_path: str, env_file: str) -> Path:
    return WorkspaceBoundary(load_manifest(_project_path(project_path)).workspace).resolve(env_file)


@mcp.tool(
    title="Generate Service Architect project code",
    annotations=ToolAnnotations(
        open_world_hint=True,
        destructive_hint=False,
        idempotent_hint=False,
    ),
)
def generate_project(
    project_path: str = ".",
    output: str | None = None,
    env_file: str = ".env",
    cpp_graph: Literal["typed", "dynamic"] | None = None,
    cpp_io_backend: Literal["epoll", "uring"] | None = None,
) -> dict[str, Any]:
    """Validate the Python model and download the generated project ZIP.

    Needs a Service Architect API key: generation is the one operation that is
    not local. Without it this reports SA_AUTH_REQUIRED and the page to create a
    key on, before the model is evaluated. The credentials file and output must
    be relative to the project workspace. The default output is
    dist/<filename supplied by the generation backend>.
    """

    try:
        manifest = load_manifest(_project_path(project_path))
    except (ManifestError, WorkspaceBoundaryError) as error:
        return _manifest_failure("generate", error)
    result = generate_project_archive(
        manifest, output=output, env_file=env_file,
        cpp_graph=cpp_graph, cpp_io_backend=cpp_io_backend
    ).to_payload()
    return _attach_project_remediation(result, manifest, project_path)


@mcp.tool(
    title="Preview ServiceGen project generation",
    annotations=ToolAnnotations(
        read_only_hint=False,
        destructive_hint=False,
        open_world_hint=True,
    ),
)
async def preview_generation(
    ctx: Context,
    project_path: str = ".",
    env_file: str = ".env",
    remove_stale: bool = False,
    cpp_graph: Literal["typed", "dynamic"] | None = None,
    cpp_io_backend: Literal["epoll", "uring"] | None = None,
    detail: Literal["summary", "full"] = "summary",
) -> dict[str, Any]:
    """Generate an immutable archive and preview the exact ServiceGen merge.

    merge lists overwritten and stale files by path and counts routine ones; its
    fullReport file holds every path, and detail="full" returns them here.
    configurationValues names the settings your preserved overrides.yaml
    lacks or has with another value than the model.
    Needs the same Service Architect API key as generate_project and reports
    SA_AUTH_REQUIRED when it is missing.
    """

    try:
        manifest = load_manifest(_project_path(project_path))
    except (ManifestError, WorkspaceBoundaryError) as error:
        return _manifest_failure("preview-generation", error)
    started = time.monotonic()
    await ctx.report_progress(0, 3, "Exporting and validating architecture")
    result = await anyio.to_thread.run_sync(
        lambda: preview_generation_transaction(
            manifest, env_file=env_file, remove_stale=remove_stale,
            cpp_graph=cpp_graph, cpp_io_backend=cpp_io_backend,
            boundary_root=_workspace.root,
        )
    )
    await ctx.report_progress(3, 3, "Generation preview ready")
    record_operation(manifest.workspace, "preview-generation", result, started)
    if detail == "summary":
        _summarize_merge(result, manifest, "preview", "report.json")
    return _attach_project_remediation(result, manifest, project_path)


@mcp.tool(
    title="Apply an immutable ServiceGen generation preview",
    annotations=ToolAnnotations(
        open_world_hint=False,
        destructive_hint=True,
        idempotent_hint=False,
    ),
)
async def apply_generation(
    ctx: Context,
    preview_id: str,
    preview_revision: str,
    project_path: str = ".",
    detail: Literal["summary", "full"] = "summary",
) -> dict[str, Any]:
    """Apply only an unexpired preview whose workspace revision is unchanged.

    The merge is reported as in preview_generation. Before starting
    the services add the missing values named in configurationValues to the listed
    files, and update the different ones you changed in the model.
    """

    try:
        manifest = load_manifest(_project_path(project_path))
    except (ManifestError, WorkspaceBoundaryError) as error:
        return _manifest_failure("apply-generation", error)
    started = time.monotonic()
    await ctx.report_progress(0, 2, "Checking immutable preview and workspace revision")
    result = await anyio.to_thread.run_sync(
        lambda: apply_generation_transaction(
            manifest, preview_id=preview_id, preview_revision=preview_revision
            , boundary_root=_workspace.root
        )
    )
    await ctx.report_progress(2, 2, "Generation apply finished")
    record_operation(manifest.workspace, "apply-generation", result, started)
    if result.get("status") == "success":
        steps = implementation_steps(result["application"]["merge"])
        if steps:
            result["nextSteps"] = steps
    if detail == "summary":
        _summarize_merge(result, manifest, "application", "applied.json")
    return result


def _summarize_merge(result: dict[str, Any], manifest: ProjectManifest, section: str, filename: str) -> None:
    if result.get("status") != "success":
        return
    outcome = result[section]
    report = manifest.workspace / PREVIEWS_RELATIVE_PATH / outcome["previewId"] / filename
    try:
        location = report.resolve().relative_to(_workspace.root).as_posix()
    except ValueError:
        location = str(report)
    outcome["merge"] = compact_merge(outcome["merge"], full_report=location)


@mcp.tool(
    title="Inspect the exported architecture graph",
    annotations=ToolAnnotations(read_only_hint=True, open_world_hint=False),
)
def inspect_graph(project_path: str = ".", service: str | None = None, pipeline: str | None = None,
                  node: str | None = None, connector: str | None = None,
                  detail: Literal["full", "flow"] = "full") -> dict[str, Any]:
    """Read the architecture without loading the whole graph.

    Without a selector: every service, pipeline, connector and endpoint, and which
    service calls which. Use it for project-wide questions, such as who uses a
    storage or whether connectors repeat. Then select service for its pipelines,
    pipeline for complete nodes and links, node for one node with its neighbours,
    endpoint and types, or connector for its endpoints and every user. For a
    pipeline, detail="flow" returns its execution stages, declared business
    behavior, branch and return edges, calls and endpoint contracts in one call. Names and
    keys both work; add service when a name repeats. Nothing is cut silently: the
    result lists what it omits. Reads the last exported YAML, so call
    export_project first after editing Python. Never executes project code.
    """

    try:
        manifest = load_manifest(_project_path(project_path))
        path = _canonical_path(manifest.workspace, manifest.canonical.output)
        if not path.is_file():
            return _failure("inspect-graph", "SA_CANONICAL_READ_FAILED",
                            "the model has not been exported yet; call export_project first", "$.canonical.output")
        document = yaml.safe_load(path.read_text(encoding="utf-8"))
        if not isinstance(document, dict):
            raise ValueError("canonical YAML must contain an object")
        if detail == "flow":
            if pipeline is None or node is not None or connector is not None:
                raise GraphViewError("flow detail requires a pipeline and optional service", path="$.pipeline")
            view = CanonicalGraph(document).pipeline_flow(pipeline, service)
        else:
            view = view_graph(document, service=service, pipeline=pipeline, node=node, connector=connector)
    except (ManifestError, WorkspaceBoundaryError) as error:
        return _manifest_failure("inspect-graph", error)
    except GraphViewError as error:
        failure = _failure("inspect-graph", "SA_GRAPH_SELECTION_INVALID", str(error), error.path)
        failure["diagnostics"][0]["closest"] = error.choices
        return failure
    except (OSError, ValueError, yaml.YAMLError) as error:
        return _failure("inspect-graph", "SA_CANONICAL_INVALID", str(error), "$.canonical.output")
    return {
        "schemaVersion": "1.0", "operation": "inspect-graph", "status": "success",
        "project": {"name": manifest.name}, "canonicalFile": manifest.canonical.output,
        "fullResource": _project_resources.references(project_path)["graph"] + "-full",
        **view, "diagnostics": [],
    }


@mcp.tool(title="Describe a pipeline's declared execution flow",
          annotations=ToolAnnotations(read_only_hint=True, open_world_hint=False))
def inspect_pipeline(pipeline: str, project_path: str = ".", service: str | None = None) -> dict[str, Any]:
    """Explain what a pipeline does from its model, without reading implementation code.

    Returns typed stages in dataflow order, business descriptions, conditions,
    error paths, SubStream calls, external endpoints and return references.
    Export the model first after editing Python. Specify service when names repeat.
    """
    return inspect_graph(project_path, service=service, pipeline=pipeline, detail="flow")


@mcp.tool(
    title="Inspect generated business implementation tasks",
    annotations=ToolAnnotations(read_only_hint=True, open_world_hint=False),
)
def inspect_business_tasks(project_path: str = ".", owner: str | None = None, limit: int = 100, offset: int = 0,
                           task: str | None = None, detail: Literal["compact", "full"] = "compact",
                           file: str | None = None) -> dict[str, Any]:
    """List generated function tasks and recorded progress, optionally for an owner.

    Listed tasks are compact: identity, status, pipeline and file. Pass task (its
    id, taskId or function name) for one task with types, uses and descriptions,
    or detail="full" to list all of them that way. Before editing a file pass
    file (its path in the generated project) for the task it implements, the review
    record and the number of open review questions. byOwner always counts the whole
    project. Page using offset and limit. Run architecture-check to verify
    completion evidence.
    """

    try:
        manifest = load_manifest(_project_path(project_path))
        destination = generation_directory(manifest, boundary_root=_workspace.root)
        result = inspect_tasks(destination)
        in_file = result["tasks"]
        if file is not None:
            file, in_file = tasks_for_file(destination, in_file, file)
    except (ManifestError, WorkspaceBoundaryError) as error:
        return _manifest_failure("inspect-business-tasks", error)
    except BusinessTaskError as error:
        return _failure("inspect-business-tasks", error.code, str(error), error.path)
    except OSError as error:
        return _failure(
            "inspect-business-tasks", "SA_TASK_INSPECTION_FAILED", str(error), "$.spec"
        )
    if not 1 <= limit <= 500 or offset < 0:
        return _failure("inspect-business-tasks", "SA_TASK_INSPECTION_FAILED", "limit must be 1..500 and offset must be non-negative", "$.limit")
    owned = [item for item in in_file if owner is None or item["owner"] == owner]
    matched = [item for item in owned if task is None or task in (item["id"], item.get("taskId"), item["name"])]
    if task is not None and not matched:
        near = difflib.get_close_matches(task, sorted({item["name"] for item in owned}), n=5, cutoff=0.5)
        failure = _failure("inspect-business-tasks", "SA_TASK_INSPECTION_FAILED", f"no task matches {task!r}", "$.task")
        failure["diagnostics"][0]["closest"] = near
        return failure
    full = detail == "full" or task is not None
    page = matched[offset:offset + limit]
    if file is not None and page:
        add_open_questions(destination, file, page)
    return {
        "schemaVersion": "1.0",
        "operation": "inspect-business-tasks",
        "status": "success",
        "project": {"name": manifest.name},
        "summary": result["summary"],
        "byOwner": tasks_by_owner(result["tasks"]),
        "detail": "full" if full else "compact",
        **({"file": file} if file is not None else {}),
        "tasks": page if full else [compact_task(item) for item in page],
        "implementationOrderFiles": result["implementationOrderFiles"],
        "page": {"offset": offset, "limit": limit, "total": len(matched), "nextOffset": offset + limit if offset + limit < len(matched) else None},
        "migrations": result["migrations"],
        "verifications": result["verifications"],
        "diagnostics": [],
    }


@mcp.tool(title="Find canonical implementation examples", annotations=ToolAnnotations(read_only_hint=True, open_world_hint=False))
def find_canonical_examples(language: str, operator: str | None = None, connector: str | None = None,
                            feature: str | None = None, limit: int = 2, operation: str | None = None,
                            example: str | None = None, detail: Literal["summary", "full"] = "summary") -> dict[str, Any]:
    """Find exact SDK examples by language and optional operator, connector, feature or query operation.

    The answer holds the best match in full and names the other matches; read one
    of them with example=<its id>. Always start with this short answer; use
    detail="full", which returns up to limit examples, only when it was not enough.

    Call with just language to discover coverage. Examples contain the declared
    model, actual implementation, test excerpts and source references. Missing
    matches are explicit. The packaged catalogue is refreshed from canonical
    examples at release; it never runs project code or searches the network.
    """
    try:
        result = select_examples(language, operator, connector, feature, limit, operation, example=example, detail=detail)
    except (OSError, ValueError) as error:
        return _failure("find-canonical-examples", "SA_EXAMPLE_SELECTION_INVALID", str(error), "$.language")
    return {"schemaVersion": "1.0", "operation": "find-canonical-examples", "status": "success", **result, "diagnostics": []}


@mcp.tool(title="Read complete implementation task context", annotations=ToolAnnotations(read_only_hint=True, open_world_hint=False))
def task_context(task: str, project_path: str = ".", owner: str | None = None) -> dict[str, Any]:
    """Read one task by its exact path, stable ID, function name or implementation/test file.

    Returns the actual checklist, generated maker contract, all graph bindings,
    pipeline flows, source/test files, rules, verification obligations and matching
    canonical examples in one request. Use before implementing a task; explicitly
    select the owner when a function name is ambiguous. Reads only current files
    and the generated graph plus its authoring correspondence; call export_project and regenerate when needed.
    """
    try:
        manifest = load_manifest(_project_path(project_path))
        destination = generation_directory(manifest, boundary_root=_workspace.root)
        path = _canonical_path(manifest.workspace, manifest.canonical.output)
        authored = None
        if path.is_file():
            document = yaml.safe_load(path.read_text(encoding="utf-8"))
            if not isinstance(document, dict):
                raise ValueError("canonical YAML must contain an object")
            authored = CanonicalGraph(document)
        graph, generated_graph_file = generated_task_graph(destination, authored)
        result = build_task_context(destination, manifest.workspace, graph, task, owner, authored)
    except (ManifestError, WorkspaceBoundaryError) as error:
        return _manifest_failure("task-context", error)
    except BusinessTaskError as error:
        return _failure("task-context", error.code, str(error), error.path)
    except (OSError, ValueError, KeyError, yaml.YAMLError) as error:
        return _failure("task-context", "SA_TASK_CONTEXT_INVALID", str(error), "$.task")
    return {"schemaVersion": "1.0", "operation": "task-context", "status": "success", "project": {"name": manifest.name},
            "canonicalFile": manifest.canonical.output, "generatedGraphFile": generated_graph_file,
            "graphOrigin": "generated" if generated_graph_file else "exported-authoring", "authoringDirectory": str(manifest.workspace.relative_to(_workspace.root)),
            "generatedDirectory": str(destination.relative_to(_workspace.root)),
            **result, "diagnostics": []}


@mcp.tool(title="Get the next task to implement", annotations=ToolAnnotations(read_only_hint=True, open_world_hint=False))
async def next_task(project_path: str = ".", owner: str | None = None) -> dict[str, Any]:
    """Get the one task to work on now, in the implementation order, with its description and checklist.

    Begun work comes first: a function that is written or changed but whose task
    is not completed. Implement the function and its tests, tick the checklist
    items you did, answer next_review_item for the task and record it with
    run_verification("architecture-check", tasks=[path]). Then call this again.
    owner limits it to one service directory.
    """
    def run() -> dict[str, Any]:
        try:
            manifest = load_manifest(_project_path(project_path))
            result = inspect_next_task(generation_directory(manifest, boundary_root=_workspace.root), owner)
        except (ManifestError, WorkspaceBoundaryError) as error:
            return _manifest_failure("next-task", error)
        except BusinessTaskError as error:
            return _failure("next-task", error.code, str(error), error.path)
        except OSError as error:
            return _failure("next-task", "SA_TASK_INSPECTION_FAILED", str(error), "$.spec")
        payload = {"schemaVersion": "1.0", "operation": "next-task", "status": "success", **result, "diagnostics": []}
        if result["task"]:
            path = result["task"]["path"]
            payload["nextSteps"] = [
                f'Read task_context(task="{path}") before implementing the function and its tests.',
                "Implement this function and its tests, and tick the checklist items you completed.",
                f'Answer the review questions: next_review_item(task="{path}") until none remain.',
                f'Complete the task: run_verification("architecture-check", tasks=["{path}"]). Then call next_task again.',
            ]
        return payload
    return await anyio.to_thread.run_sync(run)


def _review_command(project_path: str, action: str, payload: dict[str, Any]) -> dict[str, Any]:
    try:
        manifest = load_manifest(_project_path(project_path))
        destination = generation_directory(manifest, boundary_root=_workspace.root)
        response = run_review_command(destination, action, payload)
        return with_answer_format(destination, response) if action == "next" else response
    except (ManifestError, WorkspaceBoundaryError) as error:
        return _manifest_failure("review-queue", error)
    except BusinessTaskError as error:
        return _failure("review-queue", error.code, str(error), error.path)
    except OSError as error:
        return _failure("review-queue", "SA_REVIEW_FAILED", str(error), "$.spec")


@mcp.tool(title="Get one current review item", annotations=ToolAnnotations(read_only_hint=False, destructive_hint=False, idempotent_hint=True, open_world_hint=False))
async def next_review_item(project_path: str = ".", owner: str | None = None, rule: str | None = None, task: str | None = None, subject: str | None = None) -> dict[str, Any]:
    """Get one unanswered or stale review unit with source locations and both fingerprints. Valid moved citation anchors are refreshed in the review ledger. answerFormat shows the accepted verdicts and a citation of the subject. Use task for task-local review, or subject to revisit a specific finding or blocked item."""
    return await anyio.to_thread.run_sync(lambda: _review_command(project_path, "next", {"owner": owner, "rule": rule, "task": task_path(task), "subject": subject}))


@mcp.tool(title="Record review evidence", annotations=ToolAnnotations(open_world_hint=False, destructive_hint=False))
async def answer_review_item(subject: str, rule: str, verdict: ReviewVerdict, cite: list[ReviewCitation],
                             subject_fingerprint: str, rule_fingerprint: str, note: str | None = None,
                             project_path: str = ".") -> dict[str, Any]:
    """Return the issued fingerprints and exact citations (file, line, fragment). fragment is text from that line. At least one citation must be inside the sources of the issued item; cite the code you judged as well. The checker validates and records the answer. A finding returns its guidance URI."""
    payload = {"subject": subject, "rule": rule, "verdict": verdict, "cite": cite,
               "subject_fingerprint": subject_fingerprint, "rule_fingerprint": rule_fingerprint, "note": note or ""}
    return await anyio.to_thread.run_sync(lambda: _review_command(project_path, "answer", payload))


@mcp.tool(title="Inspect review queue counts", annotations=ToolAnnotations(read_only_hint=False, destructive_hint=False, idempotent_hint=True, open_world_hint=False))
async def inspect_review_queue(project_path: str = ".", rule: str | None = None) -> dict[str, Any]:
    """Return per-rule counts and statuses; valid moved citation anchors are refreshed in the review ledger."""
    return compact_review_summary(await anyio.to_thread.run_sync(lambda: _review_command(project_path, "summary", {"rule": rule})))


@mcp.tool(
    title="Run an allow-listed generated verification",
    annotations=ToolAnnotations(
        open_world_hint=False,
        destructive_hint=False,
        idempotent_hint=False,
    ),
)
async def run_verification(
    ctx: Context,
    verification: str,
    project_path: str = ".",
    tasks: list[str] | None = None,
    detail: Literal["summary", "full"] = "summary",
) -> dict[str, Any]:
    """Run an allow-listed generated verification. For architecture-check, optional generated spec task paths run and record their required checks.

    The answer holds the diagnostics, the rules that are not settled and the end of
    the output. Always start with this short answer. If it does not explain the
    failure, search fullReport, a file relative to the Python project with the
    complete output and every rule; do not run the verification again for it.
    detail="full" returns everything here and can be very long.

    status is review_pending when the code passed and only review questions are
    unanswered: nothing is broken, and the tasks are not complete either.
    """

    try:
        manifest = load_manifest(_project_path(project_path))
        started = time.monotonic()
        destination = generation_directory(manifest, boundary_root=_workspace.root)
        tasks = [task_path(task) for task in tasks or ()]
        await ctx.report_progress(0, 1, f"Running {verification}")
        result = await anyio.to_thread.run_sync(
            lambda: execute_verification(destination, verification, tasks=tasks) if tasks else execute_verification(destination, verification)
        )
    except (ManifestError, WorkspaceBoundaryError) as error:
        return _manifest_failure("run-verification", error)
    except BusinessTaskError as error:
        return _failure("run-verification", error.code, str(error), error.path)
    except OSError as error:
        return _failure(
            "run-verification", "SA_VERIFICATION_FAILED", str(error), "$.verification"
        )
    payload = {
        "schemaVersion": "1.0",
        "operation": "run-verification",
        "status": result["status"],
        "project": {"name": manifest.name},
        "result": result,
        "diagnostics": [] if result["status"] == "success" else [
            {
                "code": "SA_VERIFICATION_FAILED",
                "severity": "error",
                "path": "$.verification",
                "message": result.get("message", f"verification exited with code {result['exitCode']}"),
            }
        ],
    }
    if verification == "architecture-check" and "architectureReport" in result:
        payload["diagnostics"] = result["architectureReport"].get("diagnostics", [])
    if detail == "summary" and (full_report := store_verification(manifest.workspace, verification, result)):
        payload["result"] = compact_verification(result, full_report)
    if result["status"] == "review_pending":
        payload["nextSteps"] = [
            "The code checks passed. Only review questions are open, so the tasks are not complete yet.",
            "Call next_review_item for an affected task, read the cited code, record it with answer_review_item and "
            "continue until none remain. Then repeat this verification.",
        ]
    await ctx.report_progress(1, 1, f"{verification} finished")
    record_operation(manifest.workspace, "run-verification", payload, started)
    return payload


@mcp.tool(
    title="Import Service Architect YAML as typed Python",
    annotations=ToolAnnotations(
        open_world_hint=False,
        destructive_hint=False,
        idempotent_hint=False,
    ),
)
def import_yaml_project(
    workspace_path: str,
    source: str,
    output: str,
) -> dict[str, Any]:
    """Create a manifest-driven typed Python project from canonical YAML.

    Source and output are relative to workspace_path. The importer refuses to
    populate a non-empty output directory.
    """

    try:
        workspace = _workspace.resolve(workspace_path)
    except WorkspaceBoundaryError as error:
        return _manifest_failure("import", error)
    return import_yaml_project_application(workspace, source, output).to_payload()


@mcp.tool(
    title="Preview semantic Service Architect changes",
    annotations=ToolAnnotations(read_only_hint=True, open_world_hint=False),
)
def preview_architecture_diff(
    project_path: str = ".",
    expected_baseline_revision: str | None = None,
) -> dict[str, Any]:
    """Compare current typed Python with the last exported canonical revision.

    The operation executes validation/export in an isolated child process but
    does not write canonical YAML or modify the workspace.
    """

    try:
        manifest = load_manifest(_project_path(project_path))
        baseline_path = _canonical_path(manifest.workspace, manifest.canonical.output)
        baseline_yaml = baseline_path.read_text(encoding="utf-8") if baseline_path.is_file() else None
    except (ManifestError, WorkspaceBoundaryError) as error:
        return _manifest_failure("preview-architecture-diff", error)
    except (OSError, ValueError) as error:
        return _failure(
            "preview-architecture-diff",
            "SA_CANONICAL_READ_FAILED",
            str(error),
            "$.canonical.output",
        )

    result = execute_project(manifest, "export")
    if not result.succeeded:
        payload = result.to_payload()
        payload["operation"] = "preview-architecture-diff"
        return payload
    if result.rendered_yaml is None:
        return _failure(
            "preview-architecture-diff",
            "SA_EXECUTION_PROTOCOL_ERROR",
            "Python authoring succeeded without returning canonical YAML",
            "$.authoring.entrypoint",
        )
    try:
        preview = build_architecture_diff(baseline_yaml, result.rendered_yaml)
    except SemanticDiffError as error:
        return _failure(
            "preview-architecture-diff",
            "SA_CANONICAL_INVALID",
            str(error),
            "$.canonical.output",
        )
    if (
        expected_baseline_revision is not None
        and preview["baselineRevision"] != expected_baseline_revision
    ):
        return _failure(
            "preview-architecture-diff",
            "SA_STALE_BASELINE_REVISION",
            "canonical baseline changed; request a new architecture preview",
            "$.expected_baseline_revision",
        )
    return {
        "schemaVersion": "1.0",
        "operation": "preview-architecture-diff",
        "status": "success",
        "project": {"name": manifest.name},
        "preview": preview,
        "diagnostics": [],
    }


@mcp.tool(
    title="Open Service Architect Designer",
    annotations=ToolAnnotations(
        read_only_hint=True,
        open_world_hint=False,
    ),
    meta={
        "ui": {"resourceUri": UI_RESOURCE_URI},
        "openai/outputTemplate": UI_RESOURCE_URI,
    },
)
def designer_view(project_path: str = ".", service: str | None = None, pipeline: str | None = None,
                  hide_error_paths: bool = False, hide_declared_calls: bool = False,
                  when_on_edges: bool = False, errors_on_edges: bool = False,
                  svg_viewer: bool = False) -> Annotated[CallToolResult, dict[str, Any]]:
    """Open a read-only graph or one pipeline, with the supplied display options.

    Set svg_viewer to open the existing SVG viewer after laying out the selected graph.
    The local fallback URL keeps the architecture snapshot on the user's computer.
    """

    return _open_designer_view(project_path, service, pipeline, hide_error_paths, hide_declared_calls,
                               when_on_edges, errors_on_edges, svg_viewer)


@mcp.tool(title="Open an activity diagram for a pipeline",
          annotations=ToolAnnotations(read_only_hint=True, open_world_hint=False),
          meta={"ui": {"resourceUri": UI_RESOURCE_URI}, "openai/outputTemplate": UI_RESOURCE_URI})
def activity_diagram(pipeline: str, project_path: str = ".", service: str | None = None,
                     hide_error_paths: bool = False, hide_declared_calls: bool = False) -> Annotated[CallToolResult, dict[str, Any]]:
    """Open a UML-style activity diagram of the declared pipeline in SVG Viewer.

    Activities, guards, decisions, merge/split/join and explicit returns describe the
    model. Service lanes include referenced endpoint handlers; declared calls are
    dashed associations, with no inferred code execution order. Open ui.fallbackUrl.
    """
    return _open_designer_view(project_path, service, pipeline, hide_error_paths, hide_declared_calls,
                               True, True, True, activity=True)


def _view_result(payload: dict[str, Any], snapshot: DesignerSnapshot | None = None) -> CallToolResult:
    """Give the agent the payload and the embedded UI the snapshot with the whole model.

    Hosts pass _meta to the UI and keep it out of the model context.
    """
    meta = {} if snapshot is None else {"_meta": {SNAPSHOT_META_KEY: snapshot}}
    return CallToolResult(content=[TextContent(type="text", text=json.dumps(payload, ensure_ascii=False))],
                          structured_content=payload, **meta)


def _open_designer_view(project_path: str, service: str | None, pipeline: str | None,
                        hide_error_paths: bool, hide_declared_calls: bool, when_on_edges: bool,
                        errors_on_edges: bool, svg_viewer: bool, *, activity: bool = False) -> CallToolResult:
    operation = "activity-diagram" if activity else "designer-view"
    try:
        manifest = load_manifest(_project_path(project_path))
    except (ManifestError, WorkspaceBoundaryError) as error:
        return _view_result(_manifest_failure(operation, error))
    result = execute_project(manifest, "export")
    if not result.succeeded:
        payload = result.to_payload()
        payload["operation"] = operation
        return _view_result(payload)
    if result.rendered_yaml is None:
        return _view_result(_failure(
            operation,
            "SA_EXECUTION_PROTOCOL_ERROR",
            "Python authoring succeeded without returning canonical YAML",
            "$.authoring.entrypoint",
        ))
    snapshot = make_snapshot(manifest.name, result.rendered_yaml)
    if service is not None or pipeline is not None or any((hide_error_paths, hide_declared_calls, when_on_edges, errors_on_edges, svg_viewer)):
        selection: dict[str, str] = {}
        if pipeline is not None or service is not None:
            try:
                graph = CanonicalGraph(yaml.safe_load(result.rendered_yaml))
                view = graph.pipeline(pipeline, service) if pipeline is not None else graph.service(service)
                if activity and pipeline is not None:
                    snapshot["activityDiagram"] = build_activity_diagram(graph, pipeline, service,
                        hide_error_paths=hide_error_paths, hide_declared_calls=hide_declared_calls)
                selection = {"service": view["service"]}
                if pipeline is not None:
                    selection["pipeline"] = view["pipeline"]
            except GraphViewError as error:
                failure = _failure(operation, "SA_GRAPH_SELECTION_INVALID", str(error), error.path)
                failure["diagnostics"][0]["closest"] = error.choices
                return _view_result(failure)
        snapshot["view"] = {**selection, "hideErrorPaths": hide_error_paths,
                            "hideDeclaredCalls": hide_declared_calls, "whenOnEdges": when_on_edges,
                            "errorsOnEdges": errors_on_edges, "svgViewer": svg_viewer}
    try:
        fallback_url = _designer_server().publish(snapshot)
    except (OSError, ValueError) as error:
        return _view_result(_failure(
            operation, "SA_DESIGNER_VIEW_FAILED", str(error), "$.designer"
        ))
    return _view_result({
        "schemaVersion": "1.0",
        "operation": operation,
        "status": "success",
        "project": {"name": manifest.name},
        # The model itself is for the viewer: inspect_pipeline and inspect_graph read it in parts.
        "snapshot": {key: value for key, value in snapshot.items() if key != "canonicalYaml"},
        "ui": {
            "resourceUri": UI_RESOURCE_URI,
            "fallbackUrl": fallback_url,
            "mode": "read-only",
        },
        "diagnostics": [],
    }, snapshot)


def _manifest_failure(operation: str, error: Exception) -> dict[str, Any]:
    diagnostic = error.to_diagnostic() if isinstance(error, ManifestError) else {
        "code": "SA_WORKSPACE_BOUNDARY_VIOLATION",
        "severity": "error",
        "path": "$",
        "message": str(error),
    }
    diagnostic = {**diagnostic, **project_hint(error, _workspace.root)}
    return {
        "schemaVersion": "1.0",
        "operation": operation,
        "status": "failed",
        "diagnostics": [diagnostic],
    }


def _failure(
    operation: str, code: str, message: str, path: str
) -> dict[str, Any]:
    return {
        "schemaVersion": "1.0",
        "operation": operation,
        "status": "failed",
        "diagnostics": [
            {
                "code": code,
                "severity": "error",
                "path": path,
                "message": message,
            }
        ],
    }


def _canonical_path(workspace: Path, relative_path: str) -> Path:
    root = workspace.resolve()
    candidate = (root / relative_path).resolve(strict=False)
    if candidate != root and root not in candidate.parents:
        raise ValueError("canonical output resolves outside the project workspace")
    return candidate


def main() -> None:
    parser = argparse.ArgumentParser(description="Service Architect MCP server")
    parser.add_argument(
        "--workspace",
        required=True,
        help="Only workspace root that MCP tools may access",
    )
    args = parser.parse_args()
    try:
        configure_workspace(args.workspace)
    except WorkspaceBoundaryError as error:
        parser.error(f"{error}. Pass an existing folder, for example --workspace . from the project folder.")
    try:
        mcp.run()
    finally:
        if _snapshot_server is not None:
            _snapshot_server.close()


if __name__ == "__main__":
    main()
