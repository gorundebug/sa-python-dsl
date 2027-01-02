"""Build the MCP example catalogue from published examples and checked-in fixtures."""
from __future__ import annotations

import hashlib
from functools import lru_cache
import importlib.util
import json
import re
import subprocess
import sys
from pathlib import Path

import yaml

from sa_dsl.canonical_examples import normalized
from sa_dsl.connector_directions import direction_capabilities, unavailable_connector, unsupported_direction
from sa_dsl.graph_view import CanonicalGraph
from sa_dsl.runtime_contracts import contract_language

DSL = Path(__file__).resolve().parents[1]
TARGET = DSL / "src/sa_dsl/canonical_examples.generated.json"
SUFFIXES = {".go", ".py", ".ts", ".rs", ".hpp", ".cpp", ".mjs"}
PROPERTIES_TESTS = {
    "go": ("servicelib", "runtime/config/properties_test.go"),
    "python": ("pyservicelib", "tests/test_typed_properties.py"),
    "typescript": ("tsservicelib", "test/typed-properties.test.ts"),
    "rust": ("rustservicelib", "tests/typed_properties.rs"),
    "cpp-userver": ("cppservicelib", "tests/query_config_test.cpp"),
    "cpp-coro": ("cppcoroservicelib", "tests/query_config_test.cpp"),
}
CALL_GROUP_TESTS = {
    "go": "operators/callgroup_test.go",
    "python": "tests/test_callgroup.py",
    "typescript": "test/call-group.test.ts",
    "rust": "tests/call_group.rs",
    "cpp-userver": "tests/substream_test.hpp",
    "cpp-coro": "tests/substream_test.cpp",
}
FIXTURES = ("call-group", "confirmation-joins", "account-snapshots", "http-requests", "grpc-streaming", "rabbitmq-publisher", "storage-query", "transactions", "nats-events", "pulsar-events", "redis-streams-events", "rabbitmq-events")


@lru_cache(maxsize=256)
def git_text(repo: Path, version: str, path: str) -> str:
    return subprocess.run(["git", "-C", str(repo), "show", f"{version}:{path}"],
                          check=True, capture_output=True, text=True).stdout


def excerpt(path: str, source: str, text: str) -> dict:
    # Full small source files are more useful than incomplete methods. Large
    # integration suites are linked and explicitly identified as excerpts.
    limit = 16000
    return {"path": path, "source": source, "code": text[:limit], "truncated": len(text) > limit,
            "sha256": hashlib.sha256(text.encode("utf-8")).hexdigest()}


def features(node: dict, code: str) -> list[str]:
    patterns = {
        "dependency-injection": r"\b(?:deps|dependencies)(?:\s*->|\s*\.|\s*\?)\s*\w+",
        "config-listener": r"\b(?:register_config_listener|registerConfigListener|RegisterConfigListener)\b",
        "properties": r"\b(?:Properties|properties)\s*(?:\(|\.)",
        "context": r"\b(?:context\.Context|StreamContext|stream_context|streamContext|runtime::Context|runtime::context)\b",
        "errors": r"\b(?:EndRequest|end_request|endRequest|DelayError|delay_error|delayError)\b",
    }
    tags = [tag for tag, pattern in patterns.items() if re.search(pattern, code)]
    if node.get("calls"):
        tags.append("substream-call")
    if node.get("type") == "Error":
        tags.append("errors")
    if node.get("type") == "CallGroup":
        if mode := node.get("callMode"):
            tags.append("call-group-" + mode.lower())
        if node.get("stopEarly"):
            tags.append("call-group-stop-early")
        if node.get("requests"):
            tags.append("call-group-request")
    if storage := node.get("joinStorage"):
        tags.append("join-storage-" + storage.lower())
    if mode := node.get("joinType"):
        tags.append("join-" + mode.lower())
    return sorted(set(tags))


def model_use(graph: CanonicalGraph, service: str, pipeline: str, key: str) -> dict:
    view = graph.node(key, service, pipeline)
    return {field: view[field] for field in ("service", "pipeline", "node", "producers", "consumers", "links", "endpoint", "types") if field in view}


def entry(graph: CanonicalGraph, service: str, pipeline: str, key: str, language: str,
          project: str, source: str, implementation: dict | None, tests: list[dict], task: str | None = None) -> dict:
    node = graph.nodes[service, key][1]
    endpoint_key = node.get("endpoint")
    connector, endpoint = graph.endpoints.get(endpoint_key, (None, {}))
    code = implementation["code"] if implementation else ""
    result = {"id": f"{project}/{language}/{service}/{pipeline}/{key}", "language": language,
              "project": project, "name": node.get("name", key), "operator": node["type"],
              "modelSource": source, "model": model_use(graph, service, pipeline, key),
              "features": features(node, code), "tests": tests}
    if connector:
        result["connector"] = graph.connectors[connector]["type"]
    for field, prefix in (("grpcMethodType", "grpc"), ("httpMethodType", "http"),
                          ("temporalExecutionType", "temporal"), ("isolationLevel", "transaction")):
        if mode := endpoint.get(field):
            mode_tag = re.sub(r"(?<=[a-z])(?=[A-Z])", "-", mode).lower()
            result["features"].append(f"{prefix}-{mode_tag}")
    if "readOnly" in endpoint:
        result["features"].append("transaction-read-only" if endpoint["readOnly"] else "transaction-read-write")
    result["features"] = sorted(set(result["features"]))
    if operation := endpoint.get("queryOperation") or node.get("queryOperation"):
        result["queryOperation"] = operation
    if implementation:
        result["implementation"] = implementation
    if task:
        result["taskSource"] = task
    return result


def authored_pipeline(service: str, pipeline: str) -> Path | None:
    services = DSL / "examples/processorder/services"
    for folder in sorted(services.iterdir()):
        if normalized(folder.name) != normalized(service):
            continue
        for path in sorted((folder / "pipelines").glob("*.py")):
            if normalized(path.stem) == normalized(pipeline):
                return path
    return None


def validate_authored_model(graph: CanonicalGraph) -> None:
    # The published Go example and the editable Python example describe the same
    # process. Do not pair source and targets across architectures that drifted.
    sys.path.insert(0, str(DSL / "examples"))
    try:
        from processorder import project
        authored = CanonicalGraph(project.to_document())
    finally:
        sys.path.pop(0)
    if authored.nodes.keys() != graph.nodes.keys():
        raise ValueError("The published canonical graph and Python example have different node identities")
    for key, (pipeline, node) in authored.nodes.items():
        other_pipeline, other = graph.nodes[key]
        if pipeline != other_pipeline or {k: v for k, v in node.items() if k != "appearance"} != {k: v for k, v in other.items() if k != "appearance"}:
            raise ValueError(f"Canonical Python model differs from the published process at {key}")


@lru_cache(maxsize=128)
def go_test_paths(repo: Path, version: str, directory: str) -> tuple[str, ...]:
    if version:
        command = ["ls-tree", "-r", "--name-only", version, directory]
    else:
        command = ["ls-files", "--", directory]
    paths = subprocess.run(["git", "-C", str(repo), *command],
                           check=True, capture_output=True, text=True).stdout.splitlines()
    return tuple(path for path in paths if path.endswith("_test.go"))


def implementation_tests(repo: Path, version: str, language: str, task: dict, implementation: str, base: str) -> list[dict]:
    """Find tests co-located with the handler or shared by its Go package."""
    path = task["implementation"]
    if language == "rust" and re.search(r"#\[(?:tokio::)?test\]", implementation):
        return [excerpt(path, base + path, implementation)]
    if language == "go" and (maker := task.get("maker")):
        handler = maker.removeprefix("Make")
        reference = re.compile(r"\b(?:" + re.escape(maker) + "|" + re.escape(handler) + r")\b")
        tests = []
        for candidate in go_test_paths(repo, version, str(Path(path).parent)):
            code = git_text(repo, version, candidate)
            if reference.search(code):
                tests.append(excerpt(candidate, base + candidate, code))
        # Newly authored tests may be indexed before the next aligned release.
        # Only pair them with an unchanged handler, and preserve their source.
        if not tests and git_text(repo, "", path) == implementation:
            published = set(go_test_paths(repo, version, str(Path(path).parent)))
            for candidate in go_test_paths(repo, "", str(Path(path).parent)):
                if candidate in published:
                    continue
                code = git_text(repo, "", candidate)
                if reference.search(code):
                    source = f"https://github.com/gorundebug/{repo.name}/blob/main/{candidate}"
                    tests.append(excerpt(candidate, source, code))
        return tests
    return []


def released_entries(root: Path, version: str, repositories: dict[str, str]) -> list[dict]:
    items = []
    for language, repository in repositories.items():
        repo = root / repository
        graph_path = "graph/example.generated.yaml"
        graph = CanonicalGraph(yaml.safe_load(git_text(repo, version, graph_path)))
        if language == "go":
            validate_authored_model(graph)
        index = json.loads(git_text(repo, version, "spec/tasks.generated.json"))
        base = f"https://github.com/gorundebug/{repository}/blob/{version}/"
        task_by_node = {}
        for task in index["tasks"]:
            if task.get("target") and contract_language(task["target"]) != language:
                continue
            for use in task.get("uses", []):
                task_by_node[use["service"], use["stream"]] = task
        for (service, key), (pipeline, node) in sorted(graph.nodes.items()):
            if contract_language(graph.services[service].get("programmingLanguage", "")) != language:
                continue
            task = task_by_node.get((service, key))
            implementation = None
            tests = []
            if task:
                path = task["implementation"]
                code = git_text(repo, version, path)
                implementation = excerpt(path, base + path, code)
                if test_path := task.get("test"):
                    tests.append(excerpt(test_path, base + test_path, git_text(repo, version, test_path)))
                else:
                    tests = implementation_tests(repo, version, language, task, code, base)
            item = entry(graph, service, pipeline, key, language, repository, base + graph_path,
                         implementation, tests, base + task["path"] if task else None)
            if task:
                if tests and not task.get("test"):
                    item["testScope"] = "embedded" if language == "rust" else "package"
                behaviour = re.search(r"^## Behaviour\n(.*?)(?=^## |\Z)", task.get("document", ""), re.MULTILINE | re.DOTALL)
                if behaviour:
                    item["behaviour"] = behaviour.group(1).strip()
                item["maker"] = task.get("maker")
            if authored := authored_pipeline(service, pipeline):
                item["pythonModelPath"] = authored.relative_to(DSL).as_posix()
            items.append(item)
    return items


def fixture_project(path: Path):
    spec = importlib.util.spec_from_file_location("sa_catalog_fixture", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def compatibility(graph: CanonicalGraph, language: str) -> dict[tuple[str, str], str]:
    target = next(item["name"] for item in direction_capabilities()["languages"]
                  if contract_language(item["name"]) == language)
    failures = {}
    directions = {"Input": "source", "Sink": "sink", "Query": "query", "Transaction": "transaction"}
    for (service, key), (_, node) in graph.nodes.items():
        connector, _ = graph.endpoints.get(node.get("endpoint"), (None, {}))
        if connector and node["type"] in directions:
            protocol = graph.connectors[connector]["type"]
            mismatch = unavailable_connector(target, protocol) or unsupported_direction(target, protocol, directions[node["type"]])
            if mismatch:
                failures[service, key] = mismatch
    return failures


def fixture_entries(repositories: dict[str, str]) -> list[dict]:
    items = []
    for name in FIXTURES:
        folder = DSL / "examples" / name
        module = fixture_project(folder / "project.py")
        for language in repositories:
            native = folder / language
            if not native.is_dir():
                continue
            project = module.build_project(language) if hasattr(module, "TARGETS") else module.build_project()
            graph = CanonicalGraph(project.to_document())
            # A complete fixture must be valid for its target. Historical
            # unsupported source/sink graphs remain archival examples only.
            if compatibility(graph, language):
                continue
            files = sorted(path for path in native.rglob("*") if path.is_file() and path.suffix in SUFFIXES)
            sources = [path for path in files if "functions" in path.parts and "test" not in path.stem]
            tests = [path for path in files if "test" in path.stem or "tests" in path.parts or
                     "live" in path.parts or "acceptance" in path.stem or path.stem == "probe"]
            project_tests = [path for path in tests if "functions" not in path.parts]
            project_tests.extend(path for path in folder.glob("acceptance.*") if path.suffix in SUFFIXES)
            project_tests.sort(key=lambda path: ("image_acceptance" in path.stem, path.stem == "probe", path.as_posix()))
            external_test = None
            if name == "nats-events" and language == "rust":
                # This established interoperability runner explicitly accepts a Rust project.
                path = "scripts/check_nats_generated_interop.py"
                repo = DSL.parent / "servicegen"
                external_test = excerpt(path, "https://github.com/gorundebug/servicegen/blob/main/" + path,
                                        (repo / path).read_text(encoding="utf-8"))
            base = "https://github.com/gorundebug/sa-python-dsl/blob/main/"
            def file_excerpt(path: Path) -> dict:
                relative = path.relative_to(DSL).as_posix()
                return excerpt(relative, base + relative, path.read_text(encoding="utf-8"))
            for (service, key), (pipeline, node) in sorted(graph.nodes.items()):
                _, endpoint = graph.endpoints.get(node.get("endpoint"), (None, {}))
                function = endpoint.get("functionName") or node.get("functionName")
                implementation = None
                if function:
                    stem = normalized(function)
                    candidates = [path for path in sources if normalized(path.stem) in {stem, stem + "query", stem + "source", stem + "sink", stem + "transaction"}]
                    suffix = {"Input": "source", "Sink": "sink", "Query": "query", "Transaction": "transaction"}.get(node["type"])
                    if suffix and len(candidates) > 1:
                        candidates = [path for path in candidates if normalized(path.stem) == stem + suffix] or candidates
                    if len(candidates) != 1:
                        continue
                    implementation = file_excerpt(candidates[0])
                elif node["type"] not in {"Convert", "CycleLink", "Error", "FlatMapIterable", "Merge", "Split", "SubStream", "When"}:
                    continue
                # These fixtures have project-level tests; retain their real scope.
                function_tests = [path for path in tests if "functions" in path.parts and function and
                                  normalized(path.stem).removeprefix("test").removesuffix("test") == normalized(function)]
                related_tests = [file_excerpt(path) for path in project_tests[:1] + function_tests[:1]]
                if external_test:
                    related_tests.append(external_test)
                item = entry(graph, service, pipeline, key, language, name,
                             base + (folder / "project.py").relative_to(DSL).as_posix(), implementation, related_tests)
                item["modelLanguage"] = graph.services[service].get("programmingLanguage")
                item["pythonModelPath"] = (folder / "project.py").relative_to(DSL).as_posix()
                item["testScope"] = "project"
                items.append(item)
    return items


def sdk_test_entries(root: Path, version: str) -> list[dict]:
    items = []
    for language, (repo, path) in PROPERTIES_TESTS.items():
        content = git_text(root / repo, version, path)
        source = f"https://github.com/gorundebug/{repo}/blob/{version}/{path}"
        items.append({"id": f"{repo}/properties", "language": language, "project": repo,
                      "name": "Typed configuration properties", "operator": "", "features": ["properties"],
                      "kind": "sdk-test", "tests": [excerpt(path, source, content)], "testScope": "SDK unit test"})
        path = CALL_GROUP_TESTS[language]
        content = git_text(root / repo, version, path)
        source = f"https://github.com/gorundebug/{repo}/blob/{version}/{path}"
        test = excerpt(path, source, content)
        if language.startswith("cpp-") and test["truncated"]:
            location = content.find("CallGroup")
            if location >= 0:
                start = content.rfind("\n", 0, max(0, location - 1500)) + 1
                test["code"] = content[start:start + 16000]
                test["startLine"] = content.count("\n", 0, start) + 1
        items.append({"id": f"{repo}/call-group", "language": language, "project": repo,
                      "name": "CallGroup operator contract", "operator": "CallGroup", "features": ["substream-call"],
                      "kind": "sdk-test", "tests": [test], "testScope": "SDK unit test"})
    return items


def sync(root: Path, version: str, repositories: dict[str, str], check: bool) -> None:
    entries = released_entries(root, version, repositories) + fixture_entries(repositories) + sdk_test_entries(root, version)
    models = {}
    for path in sorted({item["pythonModelPath"] for item in entries if item.get("pythonModelPath")}):
        models[path] = excerpt(path, "https://github.com/gorundebug/sa-python-dsl/blob/main/" + path,
                               (DSL / path).read_text(encoding="utf-8"))
    result = json.dumps({"version": version, "entries": entries, "pythonModels": models}, indent=2, ensure_ascii=False) + "\n"
    if check:
        if not TARGET.is_file() or TARGET.read_text(encoding="utf-8") != result:
            raise SystemExit(f"Stale canonical examples: {TARGET}")
    else:
        TARGET.write_text(result, encoding="utf-8")
