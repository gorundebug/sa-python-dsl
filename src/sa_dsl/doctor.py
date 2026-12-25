from __future__ import annotations

import importlib.metadata
import sys
from pathlib import Path
from typing import Any

from .code_generation import ACCOUNT_URL, credential_values, has_credentials
from .manifest import ManifestError, load_manifest
from .generation_workspace import generation_directory
from .mcp_workspace import WorkspaceBoundary, WorkspaceBoundaryError
from .servicegen_capabilities import (
    CapabilityError,
    compatibility_diagnostics,
    load_cached_capabilities,
)
from .servicegen_validation import (
    ValidationContractError,
    load_validation_contract,
)


def diagnose_project(project: Path, *, env_file: str = ".env", boundary_root: Path | None = None) -> dict[str, Any]:
    checks: list[dict[str, str]] = []
    _check(
        checks,
        "python",
        "pass" if sys.version_info >= (3, 11) else "error",
        f"Python {sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}",
    )
    try:
        version = importlib.metadata.version("sa-python-dsl")
        _check(checks, "package", "pass", f"sa-python-dsl {version}")
    except importlib.metadata.PackageNotFoundError:
        _check(checks, "package", "error", "sa-python-dsl distribution is not installed")

    try:
        manifest = load_manifest(project)
    except ManifestError as error:
        _check(checks, "manifest", "error", f"{error.path}: {error}")
        return _payload(checks)
    _check(checks, "manifest", "pass", f"manifest v{manifest.version}: {manifest.name}")

    capability_revision: str | None = None
    try:
        capabilities = load_cached_capabilities(manifest.workspace)
        capability_revision = capabilities["revision"]
        compatibility = compatibility_diagnostics(
            capabilities, manifest.generation.targets
        )
        if compatibility:
            for diagnostic in compatibility:
                _check(checks, "capabilities", "error", diagnostic["message"])
        else:
            _check(
                checks,
                "capabilities",
                "pass",
                (
                    f"schema {capabilities['schemaVersion']}; ServiceGen "
                    f"{capabilities['servicegenVersion']}; API {capabilities['apiRevision']}; "
                    f"revision {capabilities['revision']}"
                ),
            )
    except CapabilityError as error:
        status = "warning" if "cache is missing" in str(error) else "error"
        _check(checks, "capabilities", status, str(error))

    try:
        validation_contract = load_validation_contract(manifest.workspace)
        if (
            capability_revision is not None
            and validation_contract["capabilityRevision"] != capability_revision
        ):
            _check(
                checks,
                "validationContract",
                "error",
                "validation contract and capability cache describe different ServiceGen revisions",
            )
        else:
            _check(
                checks,
                "validationContract",
                "pass",
                (
                    f"schema {validation_contract['schemaVersion']}; ServiceGen "
                    f"{validation_contract['servicegenVersion']}; revision "
                    f"{validation_contract['revision']}"
                ),
            )
    except ValidationContractError as error:
        status = "warning" if "cache is missing" in str(error) else "error"
        _check(checks, "validationContract", status, str(error))

    canonical = manifest.workspace / manifest.canonical.output
    _check(
        checks,
        "canonical",
        "pass" if canonical.is_file() else "warning",
        manifest.canonical.output if canonical.is_file() else "canonical export is not present yet",
    )

    try:
        credentials_path = WorkspaceBoundary(manifest.workspace).resolve(env_file)
        configured = has_credentials(credential_values(credentials_path))
        _check(
            checks,
            "credentials",
            "pass" if configured else "warning",
            "generation credentials configured"
            if configured
            else f"generation credentials are not configured; sign in with begin_sign_in, or create an API key at {ACCOUNT_URL} and set SERVICE_ARCHITECT_API_KEY in {env_file}",
        )
    except (OSError, ValueError) as error:
        _check(checks, "credentials", "error", f"cannot read credential configuration: {error}")

    try:
        destination = generation_directory(manifest, boundary_root=boundary_root)
    except (OSError, WorkspaceBoundaryError) as error:
        _check(checks, "generationOutput", "error", str(error))
        return _payload(checks)
    _check(checks, "generationOutput", "pass", str(destination))
    merge_script = destination / "scripts/merge.generated.sh"
    if merge_script.is_file():
        content = merge_script.read_text(encoding="utf-8", errors="replace")
        compatible = "--report-json" in content and "SERVICEGEN_PROJECT_DIR_OVERRIDE" in content
        _check(
            checks,
            "mergeContract",
            "pass" if compatible else "warning",
            "transactional merge contract available" if compatible else "regenerate project to update merge contract",
        )
    else:
        _check(checks, "mergeContract", "warning", "generated merge script is not present yet")
    return _payload(checks)


def _check(checks: list[dict[str, str]], identifier: str, status: str, message: str) -> None:
    checks.append({"id": identifier, "status": status, "message": message})


def _payload(checks: list[dict[str, str]]) -> dict[str, Any]:
    errors = sum(check["status"] == "error" for check in checks)
    warnings = sum(check["status"] == "warning" for check in checks)
    return {
        "schemaVersion": "1.0",
        "status": "failed" if errors else "success",
        "summary": {"errors": errors, "warnings": warnings, "checks": len(checks)},
        "checks": checks,
    }
