"""Project a declared pipeline into an activity diagram without inferring code flow."""
from __future__ import annotations

from typing import Any

from .graph_view import CanonicalGraph


def _reachable(roots: list[str], edges: list[dict[str, Any]]) -> set[str]:
    outgoing: dict[str, list[str]] = {}
    for edge in edges:
        outgoing.setdefault(edge["from"], []).append(edge["to"])
    visited: set[str] = set()
    pending = list(roots)
    while pending:
        node = pending.pop()
        if node not in visited:
            visited.add(node)
            pending.extend(outgoing.get(node, ()))
    return visited


def build_activity_diagram(graph: CanonicalGraph, pipeline: str, service: str | None = None,
                           *, hide_error_paths: bool = False, hide_declared_calls: bool = False) -> dict[str, Any]:
    flow = graph.pipeline_flow(pipeline, service)
    owner, pipeline = flow["service"], flow["pipeline"]
    stages = {stage["node"]: stage for stage in flow["stages"]}
    edges = [dict(edge) for edge in flow["edges"]]
    forward = [edge for edge in edges if edge["kind"] not in {"return", "response", "feedback"}]
    errors = [key for key, stage in stages.items() if stage["operator"] == "Error"]
    normal = _reachable([key for key in flow["entryNodes"] if key not in errors],
                        [e for e in forward if e["kind"] != "error"])
    error_path = (_reachable(errors, forward) - normal) | set(errors)
    if hide_error_paths:
        stages = {key: stage for key, stage in stages.items() if key not in error_path}
        edges = [edge for edge in edges if edge["kind"] != "error" and not {edge["from"], edge["to"]} & error_path]

    # WHEN and ERROR branches are guards on activity transitions. Preserve the
    # explicit node when its topology cannot be represented by one transition.
    for key, stage in list(stages.items()):
        if stage["operator"] not in {"When", "Error"}:
            continue
        incoming = [e for e in edges if e["to"] == key]
        outgoing = [e for e in edges if e["from"] == key]
        if len(incoming) != 1 or len(outgoing) != 1 or outgoing[0]["kind"] in {"return", "response", "feedback"}:
            continue
        before, after = incoming[0], outgoing[0]
        label = stage["name"]
        if stage.get("valueType"):
            label += f" ({stage['valueType']})"
        edges = [e for e in edges if e is not before and e is not after]
        edges.append({"from": before["from"], "to": after["to"],
                      "kind": "error" if stage["operator"] == "Error" else "condition", "label": label})
        del stages[key]

    lanes: dict[str, str] = {}
    nodes: dict[str, dict[str, Any]] = {}
    transitions: list[dict[str, str]] = []
    symbols = {"Case": "decision", "Merge": "merge", "Split": "split", "Join": "join", "MultiJoin": "join"}

    def add_node(key: str, lane: str, label: str, kind: str = "action", **detail: Any) -> str:
        lanes.setdefault(lane, graph.services.get(lane, {}).get("name") or lane)
        nodes[key] = {"id": key, "lane": lane, "label": label, "kind": kind, **detail}
        return key

    def connect(source: str, target: str, kind: str = "flow", label: str = "") -> None:
        transitions.append({"source": source, "target": target, "kind": kind, "label": label})

    def local(key: str) -> str:
        return f"stream:{key}"

    def boundary(key: str) -> str:
        identity = local(key)
        if identity not in nodes:
            other_pipeline, node = graph.nodes.get((owner, key), ("", {}))
            add_node(identity, owner, node.get("name") or key, "reference", detail=other_pipeline)
        return identity

    for key, stage in stages.items():
        operator = stage["operator"]
        endpoint = flow["endpoints"].get(stage.get("endpoint"), {})
        endpoint_name = endpoint.get("name") or stage.get("endpoint")
        detail = operator
        if endpoint_name:
            detail += f" · {endpoint_name}"
        add_node(local(key), owner, stage["name"], symbols.get(operator, "action"),
                 detail=detail, description=stage.get("functionDescription", ""))

    for edge in edges:
        source, target, kind = edge["from"], edge["to"], edge["kind"]
        source_id = boundary(source)
        if kind in {"response", "return"}:
            target_stage = stages.get(target, {})
            result = add_node(f"return:{target}", owner, "Return result", "final",
                              detail=target_stage.get("name") or target)
            connect(source_id, result, "error" if source in error_path else "flow")
        else:
            transition = "error" if source in error_path or kind == "error" else kind if kind in {"condition", "feedback"} else "flow"
            connect(source_id, boundary(target), transition, edge.get("label", ""))

    incoming = {edge["target"] for edge in transitions if edge["kind"] != "feedback"}
    outgoing = {edge["source"] for edge in transitions}
    for root in flow["entryNodes"]:
        if root in stages and local(root) not in incoming:
            connect(add_node(f"start:{root}", owner, "Start", "initial"), local(root))
    for key in stages:
        if local(key) not in outgoing:
            connect(local(key), add_node(f"end:{key}", owner, "End", "final"), "error" if key in error_path else "flow")

    # Endpoint receivers and declared calls are references, not extra execution
    # steps. Dashed associations keep their service visible without asserting a
    # particular business-code call order or expanding the remote pipeline.
    for key, stage in stages.items():
        endpoint = flow["endpoints"].get(stage.get("endpoint"), {})
        if stage["operator"] != "Input" and endpoint:
            for receiver in endpoint.get("usedBy", ()):
                if receiver.get("type") != "Input":
                    continue
                remote = receiver["service"]
                _, node = graph.nodes[remote, receiver["node"]]
                ref = add_node(f"endpoint:{key}:{remote}:{receiver['node']}", remote,
                               node.get("name") or receiver["node"], "reference", detail=receiver["pipeline"])
                connect(local(key), ref, "association", endpoint.get("name") or stage["endpoint"])
        if not hide_declared_calls:
            for call in stage.get("calls", ()):
                ref = add_node(f"call:{key}:{call['node']}", owner, call["name"], "reference",
                               detail=call.get("pipeline") or "SubStream")
                connect(local(key), ref, "call", "Declared call")

    return {"title": f"{lanes.get(owner, owner)} · {pipeline}", "lanes": [{"id": key, "name": name} for key, name in lanes.items()],
            "nodes": list(nodes.values()), "edges": transitions}
