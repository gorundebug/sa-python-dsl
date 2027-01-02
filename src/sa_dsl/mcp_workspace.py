from __future__ import annotations

from pathlib import Path
from typing import Any

from .manifest import MANIFEST_RELATIVE_PATH, ManifestNotFoundError, find_projects


class WorkspaceBoundaryError(ValueError):
    pass


class WorkspaceBoundary:
    def __init__(self, root: str | Path) -> None:
        candidate = Path(root).expanduser()
        if not candidate.is_dir():
            raise WorkspaceBoundaryError(f"workspace root is not a directory: {candidate}")
        self.root = candidate.resolve(strict=True)

    def resolve(self, relative: str | Path = ".") -> Path:
        if "\\" in str(relative):
            raise WorkspaceBoundaryError(
                "path must use forward slashes relative to the registered MCP workspace"
            )
        candidate = Path(relative)
        if candidate.is_absolute() or ".." in candidate.parts:
            raise WorkspaceBoundaryError(
                "path must be relative to the registered MCP workspace"
            )
        resolved = (self.root / candidate).resolve(strict=False)
        if resolved != self.root and self.root not in resolved.parents:
            raise WorkspaceBoundaryError(
                "path resolves outside the registered MCP workspace"
            )
        return resolved

    def resolve_project(self, relative: str | Path = ".") -> Path:
        """The named directory, or the only project when the call named none."""
        path = self.resolve(relative)
        if path == self.root and not (path / MANIFEST_RELATIVE_PATH).is_file():
            projects = find_projects(self.root)
            if len(projects) == 1:
                return self.resolve(projects[0])
        return path


def project_hint(error: Exception, root: Path, parameter: str = "project_path") -> dict[str, Any]:
    """Name the projects this workspace does hold when a call pointed elsewhere.

    The caller chooses between several projects, and a wrong path is never replaced.
    """
    if not isinstance(error, ManifestNotFoundError):
        return {}
    projects = find_projects(root)
    limit = " Only the first 20 are listed." if len(projects) >= 20 else ""
    if len(projects) == 1:
        return {"projects": projects, "suggestion": f'Repeat the call with {parameter}="{projects[0]}".'}
    if projects:
        return {"projects": projects, "suggestion": f"Choose the project this task concerns and pass it as {parameter}.{limit}"}
    return {"projects": [], "suggestion": (
        "No Service Architect project was found within three directory levels of the MCP workspace. If one should "
        "exist, ask where it is. To start one, call init_project, or import_yaml_project for an existing "
        "canonical YAML.")}
