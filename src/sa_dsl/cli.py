from __future__ import annotations

import argparse
import json
import runpy
import sys
from pathlib import Path
from typing import Any

from .execution import execute_project, write_canonical_yaml
from .doctor import diagnose_project
from .generation import generate_project_archive
from .ide import graph_snapshot, locate_source
from .ide_materialize import materialize_project
from .ide_generation import generate_and_merge
from .ide_calls import substream_calls
from .generation_progress import write_progress
from .project_init import initialize_project
from .manifest import ManifestError, load_manifest
from .migration import import_yaml_project
from .model import Project


def _load_project(path: Path) -> Project:
    namespace: dict[str, Any] = runpy.run_path(str(path))
    candidate = namespace.get("project")
    if candidate is None and callable(namespace.get("build")):
        candidate = namespace["build"]()
    if not isinstance(candidate, Project):
        raise TypeError(
            f"{path} must expose a Project as `project` or return one from `build()`"
        )
    return candidate


def _diagnostic_text(diagnostic: dict[str, Any]) -> str:
    lines = [f"{diagnostic.get('code', 'SA_ERROR')}: {diagnostic.get('message', 'unknown error')}"]
    location = diagnostic.get("location")
    if location:
        lines.append(f"  at {location['file']}:{location['line']}: {location['code']}")
    lines += [f"  {key}: {diagnostic[key]}" for key in ("suggestion", "signature") if diagnostic.get(key)]
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(
        prog="sa-dsl",
        description="Build Service Architect YAML from a typed Python graph.",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    initialize = subparsers.add_parser("init", help="Create <workspace-name>-architecture in the current workspace")
    initialize.add_argument("--project", type=Path, default=Path("."), help="Existing workspace directory")
    initialize.add_argument("--name", help="Project name; defaults to the workspace folder name")
    initialize.add_argument("--yaml", type=Path, help="Import architecture YAML instead of creating an empty model")

    inspect = subparsers.add_parser(
        "inspect", help="Read project metadata without executing authoring code"
    )
    inspect.add_argument(
        "--project",
        type=Path,
        default=Path("."),
        help="Project directory or project.yaml path",
    )

    doctor = subparsers.add_parser(
        "doctor", help="Check local installation and project integration without executing Python"
    )
    doctor.add_argument("--project", type=Path, default=Path("."))
    doctor.add_argument("--env-file", default=".env")
    doctor.add_argument("--format", choices=("human", "json"), default="human")
    inspect.add_argument(
        "--format",
        choices=("human", "json"),
        default="human",
        help="Output format",
    )

    validate = subparsers.add_parser(
        "validate", help="Execute and validate the manifest Python entrypoint"
    )
    validate.add_argument("--project", type=Path, default=Path("."))
    validate.add_argument(
        "--format", choices=("human", "json"), default="human"
    )

    export = subparsers.add_parser(
        "export", help="Validate Python authoring and write canonical YAML"
    )
    export.add_argument("--project", type=Path, default=Path("."))
    export.add_argument(
        "--output",
        "-o",
        help="Workspace-relative output path; defaults to canonical.output",
    )
    export.add_argument("--format", choices=("human", "json"), default="human")

    generate = subparsers.add_parser(
        "generate", help="Request and save a generated project ZIP"
    )
    generate.add_argument("--project", type=Path, default=Path("."))
    generate.add_argument(
        "--output",
        "-o",
        help="Workspace-relative ZIP path; defaults to dist/<server filename>",
    )
    generate.add_argument(
        "--env-file",
        default=".env",
        help="Workspace-relative credentials file",
    )
    generate.add_argument("--cpp-graph", choices=("typed", "dynamic"), help="C++ graph typing (default: typed)")
    generate.add_argument("--cpp-io-backend", choices=("epoll", "uring"), help="Coro build backend (default: epoll)")
    generate.add_argument("--format", choices=("human", "json"), default="human")

    build = subparsers.add_parser("build", help="Validate a Python graph and emit YAML")
    build.add_argument("source", type=Path, help="Python graph file")
    build.add_argument(
        "--output", "-o", default="-", help="Output YAML path, or - for stdout"
    )

    check = subparsers.add_parser(
        "check", help="Validate a Python graph without writing YAML"
    )
    check.add_argument("source", type=Path, help="Python graph file")
    check.add_argument("--json", action="store_true", help="Print diagnostics as JSON")

    ide_snapshot = subparsers.add_parser(
        "ide-snapshot", help="Emit the shared read-only Designer snapshot without writing YAML"
    )
    ide_snapshot.add_argument("--project", type=Path, default=Path("."))

    ide_calls = subparsers.add_parser("ide-substream-calls", help="Analyze possible Go SubStream calls without changing the model")
    ide_calls.add_argument("--project", type=Path, default=Path("."))
    ide_calls.add_argument("--service", help="Selected service; omit to analyze all Go services with SubStreams")
    ide_calls.add_argument("--revision", required=True)
    ide_calls.add_argument("--output-dir")

    ide_locate = subparsers.add_parser(
        "ide-locate", help="Find a Python declaration or link by its graph key"
    )
    ide_locate.add_argument("--project", type=Path, default=Path("."))
    ide_locate.add_argument("--kind", choices=("node", "link"), required=True)
    ide_locate.add_argument("--service", required=True)
    ide_locate.add_argument("--key", required=True)
    ide_locate.add_argument("--source", default="")
    ide_locate.add_argument("--target", default="")

    ide_materialize = subparsers.add_parser(
        "ide-materialize", help="Export and re-import the effective graph as reviewable Python DSL"
    )
    ide_materialize.add_argument("--project", type=Path, default=Path("."))
    ide_materialize.add_argument("--output-dir", default="python-dsl")

    ide_generate = subparsers.add_parser(
        "ide-generate", help="Generate code into an output directory using ServiceGen merge"
    )
    ide_generate.add_argument("--project", type=Path, default=Path("."))
    ide_generate.add_argument("--output-dir", help="Destination; defaults to generation.outputDirectory from the project manifest")
    ide_generate.add_argument("--progress-json", action="store_true", help="Stream generation progress as JSON lines on stderr")
    ide_generate.add_argument("--env-file", default=".env")
    ide_generate.add_argument("--cpp-graph", choices=("typed", "dynamic"))
    ide_generate.add_argument("--cpp-io-backend", choices=("epoll", "uring"))

    import_yaml = subparsers.add_parser(
        "import", help="Convert Service Architect YAML into a typed Python project"
    )
    import_yaml.add_argument("source", type=Path, help="Service Architect YAML file")
    import_yaml.add_argument(
        "--output",
        "-o",
        type=Path,
        required=True,
        help="Output Python package directory",
    )
    import_yaml.add_argument(
        "--format", choices=("human", "json"), default="human"
    )

    args = parser.parse_args()
    if args.command == "init":
        payload = initialize_project(args.project, name=args.name, source_yaml=args.yaml)
        print(json.dumps(payload, ensure_ascii=False))
        if payload["status"] != "success":
            raise SystemExit(1)
        return
    if args.command in {"ide-snapshot", "ide-locate", "ide-materialize", "ide-generate", "ide-substream-calls"}:
        try:
            manifest = load_manifest(args.project)
            if manifest.authoring.mode != "python":
                raise ManifestError("IDE graph requires Python authoring", path="$.authoring.mode")
            payload = (graph_snapshot(manifest) if args.command == "ide-snapshot"
                       else substream_calls(manifest, service=args.service, revision=args.revision,
                                            output_dir=args.output_dir) if args.command == "ide-substream-calls"
                       else materialize_project(manifest, args.output_dir) if args.command == "ide-materialize"
                       else generate_and_merge(manifest, output_dir=args.output_dir,
                                               env_file=args.env_file, cpp_graph=args.cpp_graph,
                                               cpp_io_backend=args.cpp_io_backend,
                                               on_progress=write_progress if args.progress_json else None) if args.command == "ide-generate"
                       else locate_source(manifest.workspace, kind=args.kind,
                                          service=args.service, key=args.key,
                                          source=args.source, target=args.target))
        except ManifestError as error:
            payload = {"status": "failed", "message": str(error)}
        print(json.dumps(payload, ensure_ascii=False))
        if payload.get("status") != "success":
            raise SystemExit(1)
        return
    if args.command == "doctor":
        result = diagnose_project(args.project, env_file=args.env_file)
        if args.format == "json":
            print(json.dumps({"operation": "doctor", **result}, indent=2))
        else:
            for check in result["checks"]:
                print(f"{check['status'].upper():7} {check['id']}: {check['message']}")
        if result["status"] != "success":
            raise SystemExit(1)
        return

    if args.command == "inspect":
        try:
            manifest = load_manifest(args.project)
        except ManifestError as error:
            if args.format == "json":
                print(
                    json.dumps(
                        {
                            "schemaVersion": "1.0",
                            "operation": "inspect",
                            "status": "failed",
                            "diagnostics": [error.to_diagnostic()],
                        },
                        indent=2,
                    )
                )
            else:
                print(f"Invalid Service Architect project: {error}", file=sys.stderr)
                print(f"Location: {error.path}", file=sys.stderr)
            raise SystemExit(2)

        if args.format == "json":
            print(json.dumps(manifest.inspect_payload(), indent=2))
        else:
            print(f"Service Architect project: {manifest.name}")
            print(f"Authoring mode: {manifest.authoring.mode}")
            if manifest.authoring.entrypoint is not None:
                print(f"Entrypoint: {manifest.authoring.entrypoint}")
            if manifest.authoring.source is not None:
                print(f"YAML source: {manifest.authoring.source}")
            print(f"Canonical YAML: {manifest.canonical.output}")
            print(f"Generation targets: {', '.join(manifest.generation.targets)}")
        return

    if args.command in {"validate", "export"}:
        try:
            manifest = load_manifest(args.project)
        except ManifestError as error:
            _print_operation_failure(args.command, error, args.format)
            raise SystemExit(2)

        result = execute_project(manifest, args.command)
        output_path = None
        if result.succeeded and args.command == "export":
            if result.rendered_yaml is None:
                _print_protocol_failure(args.command, args.format)
                raise SystemExit(2)
            try:
                output_path = write_canonical_yaml(
                    manifest, result.rendered_yaml, args.output
                )
            except (OSError, ValueError) as error:
                _print_write_failure(args.command, str(error), args.format)
                raise SystemExit(2)

        if args.format == "json":
            print(json.dumps(result.to_payload(output=output_path), indent=2))
        elif result.succeeded:
            if args.command == "validate":
                print(f"Valid Service Architect project: {manifest.name}")
            else:
                print(f"Canonical YAML written to {output_path}")
        else:
            for diagnostic in result.diagnostics:
                print(_diagnostic_text(diagnostic), file=sys.stderr)
        if not result.succeeded:
            raise SystemExit(1)
        return

    if args.command == "generate":
        try:
            manifest = load_manifest(args.project)
        except ManifestError as error:
            _print_operation_failure("generate", error, args.format)
            raise SystemExit(2)
        result = generate_project_archive(
            manifest, output=args.output, env_file=args.env_file,
            cpp_graph=args.cpp_graph, cpp_io_backend=args.cpp_io_backend
        )
        if args.format == "json":
            print(json.dumps(result.to_payload(), indent=2))
        elif result.succeeded:
            print(f"Generated project archive written to {result.artifact}")
        else:
            for diagnostic in result.diagnostics:
                print(_diagnostic_text(diagnostic), file=sys.stderr)
        if not result.succeeded:
            raise SystemExit(1)
        return

    if args.command == "import":
        result = import_yaml_project(
            Path.cwd(), str(args.source), str(args.output)
        )
        if args.format == "json":
            print(json.dumps(result.to_payload(), indent=2))
        elif result.succeeded:
            print(f"Imported Service Architect project: {result.project_path}")
            print(f"Entrypoint: {result.entrypoint}")
        else:
            for diagnostic in result.diagnostics:
                print(_diagnostic_text(diagnostic), file=sys.stderr)
        if not result.succeeded:
            raise SystemExit(1)
        return
    project = _load_project(args.source)
    diagnostics = project.validate()
    if diagnostics:
        if getattr(args, "json", False):
            print(json.dumps([value.to_dict() for value in diagnostics], indent=2))
        else:
            for diagnostic in diagnostics:
                print(diagnostic, file=sys.stderr)
        raise SystemExit(1)
    if args.command == "check":
        print(f"Valid Service Architect project: {project.name}")
        return
    rendered = project.to_yaml()
    if args.output == "-":
        sys.stdout.write(rendered)
    else:
        output = Path(args.output)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(rendered, encoding="utf-8")


def _print_operation_failure(
    operation: str, error: ManifestError, output_format: str
) -> None:
    if output_format == "json":
        print(
            json.dumps(
                {
                    "schemaVersion": "1.0",
                    "operation": operation,
                    "status": "failed",
                    "diagnostics": [error.to_diagnostic()],
                },
                indent=2,
            )
        )
    else:
        print(f"Invalid Service Architect project: {error}", file=sys.stderr)
        print(f"Location: {error.path}", file=sys.stderr)


def _print_protocol_failure(operation: str, output_format: str) -> None:
    _print_simple_failure(
        operation,
        "SA_EXECUTION_PROTOCOL_ERROR",
        "Python authoring succeeded without returning canonical YAML",
        output_format,
    )


def _print_write_failure(operation: str, message: str, output_format: str) -> None:
    _print_simple_failure(
        operation, "SA_CANONICAL_WRITE_FAILED", message, output_format
    )


def _print_simple_failure(
    operation: str, code: str, message: str, output_format: str
) -> None:
    diagnostic = {
        "code": code,
        "severity": "error",
        "path": "$.canonical.output",
        "message": message,
    }
    if output_format == "json":
        print(
            json.dumps(
                {
                    "schemaVersion": "1.0",
                    "operation": operation,
                    "status": "failed",
                    "diagnostics": [diagnostic],
                },
                indent=2,
            )
        )
    else:
        print(f"{code}: {message}", file=sys.stderr)


if __name__ == "__main__":
    main()
