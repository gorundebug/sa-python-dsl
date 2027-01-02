"""Read the generated task, declared graph and its current implementation context."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

import yaml

from .architecture_guidance import ARCHITECTURE_RULES, GUIDANCE_RESOURCES
from .business_tasks import BusinessTaskError, inspect_business_tasks, tasks_for_file
from .canonical_examples import find_examples, normalized
from .graph_view import CanonicalGraph
from .runtime_contracts import contract_language
from .source_locations import lookup_source_location

MAX_SOURCE_BYTES = 64 * 1024


def _project_file(root: Path, relative: str) -> Path:
    path = (root / relative).resolve()
    if not path.is_relative_to(root.resolve()) or Path(relative).is_absolute():
        raise BusinessTaskError("SA_TASK_CONTEXT_INVALID", f"Task file escapes generated project: {relative}", "$.task")
    return path


def _source(root: Path, relative: str) -> dict[str, Any]:
    path = _project_file(root, relative)
    if not path.is_file():
        return {"path": relative, "exists": False}
    data = path.read_bytes()
    result = {"path": relative, "exists": True, "sha256": hashlib.sha256(data).hexdigest(), "bytes": len(data)}
    if len(data) <= MAX_SOURCE_BYTES:
        result["content"] = data.decode("utf-8", errors="replace")
    else:
        result["contentOmitted"] = "Source exceeds 64 KiB; read the referenced file directly."
    return result


def _rule_summary(rule: dict) -> dict:
    return {field: rule[field] for field in ("id", "title", "verificationMode", "guidance") if field in rule}


def _rules(nodes: list[dict], language: str | None, catalog: dict, source: str) -> dict:
    """Use catalog selectors where decidable; keep all other obligations visible."""
    applicable = []
    conditional = []
    for rule in catalog["rules"]:
        if rule["id"] == "SA-GO-STYLE-001" and language != "go":
            continue
        candidate = rule.get("candidates") or {}
        if not isinstance(candidate, dict):
            conditional.append(rule["id"])
            continue
        model = candidate.get("model") or {}
        if rule.get("subject") == "model.node" and model.get("types"):
            if not any(node.get("type") in model["types"] for node in nodes):
                conditional.append(rule["id"])
                continue
        if rule.get("subject") == "model.node" and model.get("fields"):
            if not any(any(field in node for field in model["fields"]) for node in nodes):
                # A changed implementation/model can create this obligation.
                conditional.append(rule["id"])
                continue
        if rule.get("subject") == "model.node" and model.get("connector"):
            if not any(node.get("connectorType") in model["connector"] for node in nodes):
                conditional.append(rule["id"])
                continue
        code = candidate.get("code") or {}
        if code or candidate.get("changed") or model.get("selector") or rule.get("gate"):
            conditional.append(rule["id"])
            continue
        applicable.append(_rule_summary(rule))
    return {"catalogVersion": catalog["version"], "catalog": source, "mcpCatalogVersion": ARCHITECTURE_RULES["version"],
            "applicable": applicable,
            "conditional": {rule["id"]: rule["title"] for rule in catalog["rules"] if rule["id"] in conditional},
            "fullText": "servicegen://rules/{rule_id}",
            "notice": "Titles only. Read the full requirement of a rule you are unsure about from fullText, or from the catalog when its version differs from mcpCatalogVersion. Context guidance only. Run architecture-check and answer the review queue; no rule is considered verified by this selection."}


def generated_task_graph(root: Path, authored: CanonicalGraph | None) -> tuple[CanonicalGraph, str | None]:
    """Use the generated graph whose identities the task index references."""
    index_path = _project_file(root, "spec/tasks.generated.json")
    if index_path.is_file():
        project = json.loads(index_path.read_text(encoding="utf-8")).get("project")
        relative = f"graph/{project}.generated.yaml" if isinstance(project, str) and project and Path(project).name == project else None
        if not relative or not _project_file(root, relative).is_file():
            available = sorted(_project_file(root, "graph").glob("*.generated.yaml"))
            if len(available) == 1:
                relative = available[0].relative_to(root.resolve()).as_posix()
            elif available:
                raise BusinessTaskError("SA_TASK_CONTEXT_INVALID", "Multiple generated project graphs match the task index location.", "$.spec")
        if relative and _project_file(root, relative).is_file():
            document = yaml.safe_load(_project_file(root, relative).read_text(encoding="utf-8"))
            if not isinstance(document, dict):
                raise ValueError(f"Generated graph {relative} must contain an object")
            return CanonicalGraph(document), relative
    if authored is None:
        raise BusinessTaskError("SA_TASK_CONTEXT_INDEX_MISSING", "The generated and exported model graphs are unavailable. Export and generate the project first.", "$.spec")
    return authored, None


def _authoring_binding(authoring: Path, authored: CanonicalGraph | None, service: str, pipeline: str, key: str, node: dict) -> dict:
    if authored is None:
        return {"status": "unavailable"}
    # Older generators produced their own keys from display names. For those
    # projects, a unique exact name in the corresponding pipeline is sufficient
    # to navigate to the authored identity without guessing from key spelling.
    exact = authored.nodes.get((service, key))
    if exact and exact[0] == pipeline:
        matches = [(service, key, exact[1])]
    else:
        matches = [(owner, candidate, value) for (owner, candidate), (parent, value) in authored.nodes.items()
                   if normalized(owner) == normalized(service) and normalized(parent) == normalized(pipeline)
                   and node.get("name") and value.get("name") == node["name"]]
    if len(matches) != 1:
        return {"status": "unmapped", "message": "No unique corresponding exported authoring node."}
    actual_service, candidate, actual = matches[0]
    contract_fields = ("name", "type", "functionName", "functionPackage", "functionDescription", "valueType", "keyType", "queryOperation")
    changed = [field for field in contract_fields if (actual.get(field) or "") != (node.get(field) or "")]
    if normalized(actual.get("endpoint") or "") != normalized(node.get("endpoint") or ""):
        changed.append("endpoint")
    result = {"status": "changed" if changed else "matched", "service": actual_service, "node": candidate}
    if changed:
        result["changedFields"] = changed
    if location := lookup_source_location(authoring, "node", actual_service, candidate, "", ""):
        result["sourceLocation"] = location
    return result


def build_task_context(root: Path, authoring: Path, graph: CanonicalGraph, selector: str, owner: str | None = None,
                       authored: CanonicalGraph | None = None) -> dict:
    _project_file(root, "spec")
    for path in (root / "spec").rglob("task*.md"):
        _project_file(root, path.relative_to(root).as_posix())
    inspected = inspect_business_tasks(root)
    candidates = [item for item in inspected["tasks"] if owner is None or item["owner"] == owner]
    selected = [task for task in candidates if selector in {task["id"], task.get("taskId"), task["name"], task.get("file"), task.get("testFile")}]
    if not selected and (root / selector).is_file():
        _, selected = tasks_for_file(root, candidates, selector)
    if len(selected) != 1:
        choices = [item["id"] for item in selected]
        raise BusinessTaskError("SA_TASK_CONTEXT_SELECTION", f"Expected one task for {selector!r}; matched {choices}", "$.task")
    task = selected[0]
    index_path = _project_file(root, "spec/tasks.generated.json")
    if not index_path.is_file():
        raise BusinessTaskError("SA_TASK_CONTEXT_INDEX_MISSING", "Regenerate the project to obtain spec/tasks.generated.json with graph bindings.", "$.spec")
    index = json.loads(index_path.read_text(encoding="utf-8"))
    receipt = next((item for item in index["tasks"] if item["path"] == task["id"]), None)
    if receipt is None:
        raise BusinessTaskError("SA_TASK_CONTEXT_STALE", "The task is not present in the generated index. Regenerate and merge first.", "$.task")
    bindings = []
    related_nodes = set()
    pipelines = {}
    nodes = []
    for use in receipt.get("uses", []):
        service, pipeline, key = use["service"], use["pipeline"], use["stream"]
        if (service, key) not in graph.nodes or graph.nodes[service, key][0] != pipeline:
            raise BusinessTaskError("SA_TASK_CONTEXT_STALE", f"Generated task binding {service}/{pipeline}/{key} is absent from the exported model. Export and regenerate first.", "$.task")
        view = graph.node(key, service, pipeline)
        node = graph.nodes[service, key][1]
        if use.get("endpoint") and node.get("endpoint") != use["endpoint"]:
            raise BusinessTaskError("SA_TASK_CONTEXT_STALE", f"Endpoint has changed for {service}/{pipeline}/{key}. Regenerate first.", "$.task")
        related_nodes.add((service, key))
        connector = view.get("endpoint", {}).get("connector")
        connector_type = graph.connectors.get(connector, {}).get("type")
        nodes.append({**node, "connectorType": connector_type,
                      "queryOperation": view.get("endpoint", {}).get("queryOperation") or node.get("queryOperation")})
        binding = {"use": use, "node": view, "connectorType": connector_type}
        binding["authoringBinding"] = _authoring_binding(authoring, authored, service, pipeline, key, node)
        bindings.append(binding)
        related_nodes.update((service, neighbour) for neighbour in (*view["producers"], *view["consumers"], *(node.get("calls") or [])))
        if (service, pipeline) not in pipelines:
            pipelines[service, pipeline] = graph.pipeline_flow(pipeline, service)
        described = pipelines[service, pipeline].get("types") or {}
        if repeated := [key for key, value in (view.get("types") or {}).items() if described.get(key) == value]:
            # The pipeline below already defines these types.
            binding["node"] = {**view, "types": {key: value for key, value in view["types"].items() if key not in repeated},
                               "typesInPipeline": repeated}
    if not bindings:
        raise BusinessTaskError("SA_TASK_CONTEXT_STALE", "The task has no generated graph bindings; regenerate and merge first.", "$.task")
    language = contract_language(receipt.get("target") or task.get("language") or "")
    examples = []
    queried = set()
    for node in nodes:
        selector_key = (node.get("type"), node.get("connectorType"), node.get("queryOperation"))
        if language and selector_key not in queried:
            queried.add(selector_key)
            found = find_examples(language, selector_key[0], selector_key[1], limit=1, operation=selector_key[2])
            # find_canonical_examples(language) lists the coverage; it does not depend on the task.
            found.pop("coverage", None)
            examples.append({"operator": selector_key[0], "connector": selector_key[1], **found})
    related_tasks = [{field: item[field] for field in ("id", "name", "file", "status") if field in item}
                     for item in inspected["tasks"] if item["id"] != task["id"]
                     and any((use.get("service"), use.get("stream")) in related_nodes for use in item.get("uses", []))]
    document = _source(root, task["id"])
    files = [task.get("file") or receipt.get("implementation"), task.get("testFile") or receipt.get("test")]
    files.extend(value.get("file") for value in task["types"].values())
    rules_path = "scripts/architecture-rules.generated.json"
    project_rules_path = _project_file(root, rules_path)
    if project_rules_path.is_file():
        rule_catalog = json.loads(project_rules_path.read_text(encoding="utf-8"))
        rules = _rules(nodes, language, rule_catalog, rules_path)
    else:
        rules = _rules(nodes, language, ARCHITECTURE_RULES, GUIDANCE_RESOURCES["rules"])
    # These rules are the same for every task, so name the file instead of repeating its text.
    rules["projectRules"] = {key: value for key, value in _source(root, "spec/rules.md").items() if key not in ("content", "contentOmitted")}
    if rules["projectRules"]["exists"]:
        rules["projectRules"]["read"] = "Read this file once; it applies to every task. Read it again when sha256 changes."
    # The current on-disk task is authoritative for the checklist and acceptance notes.
    return {"task": task, "taskDocument": document, "generatedTask": {key: value for key, value in receipt.items() if key != "document"},
            "generatorVersion": index.get("generatorVersion"), "bindings": bindings, "pipelines": list(pipelines.values()),
            "files": [_source(root, path) for path in dict.fromkeys(path for path in files if path)],
            "rules": rules, "examples": examples, "relatedTasks": related_tasks,
            "verification": {"commands": receipt.get("commands", []), "verificationIds": task["verificationIds"],
                             "record": task.get("verificationState"), "next": ["Complete the task checklist and tests.",
                                 "Answer all next_review_item questions for the task.",
                                 f"run_verification(verification='architecture-check', tasks=['{task['id']}'])"]},
            "notice": "Reads generated task bindings and current task/source files. Authoring bindings describe the last export. Verification records are not a fresh check. Re-export and regenerate after changes to the authored architecture."}
