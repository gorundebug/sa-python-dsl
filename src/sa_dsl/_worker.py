from __future__ import annotations

import argparse
import importlib
import json
import sys
from contextlib import nullcontext
from pathlib import Path
from typing import Any

from .authoring_errors import describe_exception, enrich_diagnostics
from .model import Project
from .source_locations import capture_source_locations
from .validation import project_warnings


_DENIED_AUDIT_EVENTS = frozenset(
    {
        "ctypes.dlopen",
        "os.posix_spawn",
        "os.spawn",
        "os.system",
        "socket.bind",
        "socket.connect",
        "subprocess.Popen",
    }
)


def _install_authoring_policy() -> None:
    def reject(event: str, _arguments: tuple[object, ...]) -> None:
        if event in _DENIED_AUDIT_EVENTS:
            raise PermissionError(
                f"operation {event!r} is disabled while evaluating architecture source"
            )

    sys.addaudithook(reject)


def main() -> None:
    parser = argparse.ArgumentParser(add_help=False)
    parser.add_argument("--operation", choices=("validate", "export"), required=True)
    parser.add_argument("--workspace", type=Path, required=True)
    parser.add_argument("--entrypoint", required=True)
    parser.add_argument("--project-name", required=True)
    parser.add_argument("--result", type=Path, required=True)
    parser.add_argument("--source-locations", action="store_true")
    args = parser.parse_args()
    _install_authoring_policy()

    payload: dict[str, Any]
    exit_code = 0
    try:
        with (capture_source_locations(args.workspace) if args.source_locations else nullcontext()) as locations:
            project = _load_entrypoint(args.workspace, args.entrypoint)
        if project.name != args.project_name:
            raise ValueError(
                "manifest project name does not match the Python Project name: "
                f"{args.project_name!r} != {project.name!r}"
            )
        diagnostics = [diagnostic.to_dict() for diagnostic in project.validate()]
        enrich_diagnostics(diagnostics, project, locations)
        warnings = [] if diagnostics else project_warnings(project)
        enrich_diagnostics(warnings, project, locations)
        payload = {
            "status": "failed" if diagnostics else "success",
            "diagnostics": [*diagnostics, *warnings],
            "model": {
                "services": len(project.services),
                "pipelines": sum(len(service.pipelines) for service in project.services.values()),
                "nodes": sum(len(pipeline.streams) for service in project.services.values()
                             for pipeline in service.pipelines.values()),
            },
        }
        if not diagnostics and args.operation == "export":
            payload["yaml"] = project.to_yaml()
            workspace = args.workspace.resolve()
            source_files = set()
            for module in tuple(sys.modules.values()):
                filename = getattr(module, "__file__", None)
                if not isinstance(filename, str) or not filename.endswith(".py"):
                    continue
                source = Path(filename).resolve()
                if source.is_relative_to(workspace):
                    source_files.add(source.relative_to(workspace).as_posix())
            payload["sourceFiles"] = sorted(source_files)
            if locations is not None:
                payload["sourceLocations"] = locations.document(project)
        if diagnostics:
            exit_code = 1
    except Exception as error:
        payload = {
            "status": "failed",
            "diagnostics": [
                {
                    "code": "SA_AUTHORING_EXCEPTION",
                    "severity": "error",
                    "path": "$.authoring.entrypoint",
                    "message": f"{type(error).__name__}: {error}",
                    **describe_exception(error, args.workspace),
                }
            ],
        }
        exit_code = 1

    args.result.parent.mkdir(parents=True, exist_ok=True)
    args.result.write_text(json.dumps(payload), encoding="utf-8")
    raise SystemExit(exit_code)


def _load_entrypoint(workspace: Path, entrypoint: str) -> Project:
    module_name, attribute_name = entrypoint.split(":", 1)
    sys.path.insert(0, str(workspace.resolve()))
    module = importlib.import_module(module_name)
    candidate = getattr(module, attribute_name)
    if callable(candidate) and not isinstance(candidate, Project):
        candidate = candidate()
    if not isinstance(candidate, Project):
        raise TypeError(
            f"{entrypoint} must reference a Project or a callable returning Project"
        )
    return candidate


if __name__ == "__main__":
    main()
