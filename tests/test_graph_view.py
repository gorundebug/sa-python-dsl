import json

import pytest
import yaml

from sa_dsl import mcp_server
from sa_dsl.graph_view import CanonicalGraph, GraphViewError, view_graph
from sa_dsl.activity_diagram import build_activity_diagram

DOCUMENT = {
    "settings": {"name": "Shop"},
    "types": {"order": {"name": "Order"}, "reply": {"name": "Reply"}},
    "dataConnectors": {
        "ordersApi": {"name": "Orders API", "type": "HTTP", "host": "orders",
                      "endpoints": {"placeOrder": {"name": "Place Order", "path": "/orders"}}},
        "unused": {"name": "Unused", "type": "Kafka"},
    },
    "services": {
        "web": {"name": "Web", "programmingLanguage": "GoLang", "pipelines": {"checkout": {
            "begin": {"name": "Begin", "type": "SubStream", "source": "send", "valueType": "order"},
            "send": {"name": "Send Order", "type": "Sink", "source": "begin", "endpoint": "placeOrder", "valueType": "reply"},
        }}},
        "orders": {"name": "Orders", "programmingLanguage": "Python", "links": {
            "receive_price": {"from": "receive", "to": "price", "callSemantics": "TaskPool"}},
            "pipelines": {
                "intake": {"receive": {"name": "Receive", "type": "Input", "source": "answer", "endpoint": "placeOrder",
                                       "valueType": "order"},
                           "price": {"name": "Price Order", "type": "Map", "source": "receive", "valueType": "reply",
                                     "functionDescription": "Whole description."}},
                "replies": {"answer": {"name": "Answer", "type": "Map", "source": "price", "valueType": "reply"}},
            }},
    },
}


def test_overview_names_everything_project_wide_and_says_what_it_omits():
    view = view_graph(DOCUMENT)
    assert view["counts"] == {"services": 2, "pipelines": 3, "nodes": 5, "connectors": 2, "endpoints": 1, "types": 2}
    assert view["services"]["orders"]["pipelines"] == {"intake": 2, "replies": 1}
    assert view["connectors"]["ordersApi"]["endpoints"] == {"placeOrder": {"receivedBy": ["orders"], "calledBy": ["web"]}}
    assert view["connectors"]["ordersApi"]["host"] == "orders"
    assert view["connectors"]["unused"]["endpoints"] == {}
    assert view["serviceConnections"] == [{"from": "web", "to": "orders", "connector": "ordersApi", "endpoints": 1}]
    assert view["omitted"]


def test_service_lists_every_node_and_the_pipelines_it_touches():
    view = view_graph(DOCUMENT, service="Orders")
    assert view["pipelines"]["intake"]["nodes"] == {"receive": "Input", "price": "Map"}
    assert view["pipelines"]["intake"]["inputs"] == {"receive": "placeOrder"}
    assert view["pipelines"]["intake"]["otherPipelines"] == ["replies"]


def test_pipeline_returns_nodes_whole_with_edges_leaving_it():
    view = view_graph(DOCUMENT, pipeline="intake")
    assert view["nodes"] == DOCUMENT["services"]["orders"]["pipelines"]["intake"]
    assert view["links"] == DOCUMENT["services"]["orders"]["links"]
    assert {"node": "price", "direction": "to", "pipeline": "replies", "other": "answer"} in view["otherPipelines"]
    assert {item["service"] for item in view["endpoints"]["placeOrder"]["usedBy"]} == {"web", "orders"}


def test_pipeline_flow_keeps_response_reference_and_cross_pipeline_dataflow_separate():
    view = mcp_server.CanonicalGraph(DOCUMENT).pipeline_flow("intake")
    assert view["entryNodes"] == ["receive"]
    assert [stage["node"] for stage in view["stages"]] == ["receive", "price"]
    assert view["stages"][0]["resultFrom"] == "answer"
    assert view["stages"][1]["functionDescription"] == "Whole description."
    assert view["stages"][1]["to"] == ["answer"]
    assert {edge["kind"] for edge in view["edges"]} == {"response", "data"}
    assert set(view["types"]) == {"order", "reply"}


def test_pipeline_flow_preserves_branches_feedback_and_declared_calls():
    doc = {"services": {"worker": {"pipelines": {"run": {
        "answer": {"type": "Map", "source": "branch", "calls": ["lookup"]},
        "branch": {"type": "When", "source": "route"},
        "error": {"type": "Error", "source": "route"},
        "route": {"type": "Case", "source": "input", "functionDescription": "Route by outcome."},
        "input": {"type": "SubStream", "source": "answer"},
        "loop": {"type": "CycleLink", "source": "answer"},
    }, "lookup": {"lookup": {"type": "SubStream", "source": "result"},
                    "result": {"type": "Map", "source": "lookup"}}}}}}
    view = mcp_server.CanonicalGraph(doc).pipeline_flow("run")
    stages = {stage["node"]: stage for stage in view["stages"]}
    assert stages["answer"]["calls"][0]["pipeline"] == "lookup"
    assert stages["input"]["resultFrom"] == "answer"
    assert stages["loop"]["feedbackFrom"] == "answer"
    assert {edge["kind"] for edge in view["edges"]} == {"data", "when", "error", "feedback", "return"}
    assert "unresolvedOrder" not in view


def test_node_returns_neighbours_endpoint_and_types():
    view = view_graph(DOCUMENT, node="Price Order")
    assert view["node"] == {"price": DOCUMENT["services"]["orders"]["pipelines"]["intake"]["price"]}
    assert list(view["producers"]) == ["receive"] and list(view["consumers"]) == ["answer"]
    assert view["consumers"]["answer"]["pipeline"] == "replies"
    assert set(view["types"]) == {"order", "reply"}
    assert view_graph(DOCUMENT, node="send")["endpoint"]["path"] == "/orders"


def test_unknown_and_ambiguous_names_offer_choices():
    with pytest.raises(GraphViewError) as unknown:
        view_graph(DOCUMENT, node="recieve")
    assert unknown.value.choices[0] == "orders/receive"
    repeated = {**DOCUMENT, "services": {**DOCUMENT["services"], "copy": DOCUMENT["services"]["orders"]}}
    with pytest.raises(GraphViewError) as ambiguous:
        view_graph(repeated, pipeline="intake")
    assert ambiguous.value.choices == ["orders/intake", "copy/intake"]
    assert view_graph(repeated, pipeline="intake", service="copy")["service"] == "copy"
    with pytest.raises(GraphViewError):
        view_graph(DOCUMENT, connector="ordersApi", service="web")


@pytest.fixture
def project(tmp_path):
    metadata = tmp_path / ".service-architect"
    (metadata / "build").mkdir(parents=True)
    (metadata / "project.yaml").write_text(
        "version: 1\nproject: {name: Shop}\nauthoring: {mode: python, entrypoint: 'architecture:project'}\n"
        "canonical: {output: .service-architect/build/shop.yaml}\ngeneration: {targets: [go]}\n")
    (tmp_path / "architecture.py").write_text("raise RuntimeError('a passive read executed Python')\n")
    previous = mcp_server._workspace.root
    mcp_server.configure_workspace(tmp_path)
    yield tmp_path
    mcp_server.configure_workspace(previous)


def _export(project, document):
    (project / ".service-architect/build/shop.yaml").write_text(yaml.safe_dump(document))


def test_tool_reads_the_export_and_asks_for_one_when_missing(project):
    missing = mcp_server.inspect_graph()
    assert "export_project" in missing["diagnostics"][0]["message"]
    _export(project, DOCUMENT)
    assert mcp_server.inspect_graph()["view"] == "overview"
    assert mcp_server.inspect_pipeline("intake")["view"] == "pipeline-flow"
    failed = mcp_server.inspect_graph(service="ordrs")
    assert failed["status"] == "failed" and failed["diagnostics"][0]["closest"] == ["orders"]


def _viewer_snapshot(result):
    """The whole model is for the viewer only; the agent must not receive it."""
    snapshot = result.meta["service-architect/snapshot"]
    assert snapshot["canonicalYaml"] == yaml.safe_dump(DOCUMENT)
    assert "canonicalYaml" not in result.structured_content["snapshot"]
    assert "canonicalYaml" not in result.content[0].text
    assert json.loads(result.content[0].text) == result.structured_content
    return snapshot


def test_designer_snapshot_carries_the_resolved_pipeline_and_display_options(project, monkeypatch):
    from sa_dsl.execution import ExecutionResult

    class Server:
        def publish(self, snapshot):
            return "http://127.0.0.1:12345/designer/example"

    monkeypatch.setattr(mcp_server, "execute_project", lambda *_: ExecutionResult(
        operation="export", status="success", project_name="Shop", rendered_yaml=yaml.safe_dump(DOCUMENT)))
    monkeypatch.setattr(mcp_server, "_designer_server", lambda: Server())
    result = mcp_server.designer_view(service="Orders", pipeline="intake", hide_error_paths=True,
                                      when_on_edges=True, svg_viewer=True)
    full = _viewer_snapshot(result)
    result = result.structured_content
    assert result["status"] == "success"
    assert full["view"] == result["snapshot"]["view"]
    assert result["snapshot"]["view"] == {
        "service": "orders", "pipeline": "intake", "hideErrorPaths": True,
        "hideDeclaredCalls": False, "whenOnEdges": True, "errorsOnEdges": False, "svgViewer": True,
    }
    assert mcp_server.designer_view(pipeline="unknown").structured_content["status"] == "failed"


def test_activity_diagram_preserves_return_and_endpoint_receiver():
    graph = CanonicalGraph(DOCUMENT)
    activity = build_activity_diagram(graph, "checkout", "web")
    assert activity["lanes"] == [{"id": "web", "name": "Web"}, {"id": "orders", "name": "Orders"}]
    nodes = {node["id"]: node for node in activity["nodes"]}
    assert nodes["start:begin"]["kind"] == "initial"
    assert nodes["return:begin"]["kind"] == "final"
    assert nodes["endpoint:send:orders:receive"]["kind"] == "reference"
    assert {"source": "stream:send", "target": "return:begin", "kind": "flow", "label": ""} in activity["edges"]
    assert all(edge["source"] in nodes and edge["target"] in nodes for edge in activity["edges"])
    assert activity == build_activity_diagram(graph, "checkout", "web")


def test_activity_diagram_filters_errors_and_declared_calls_without_removing_shared_merge():
    document = {"services": {"svc": {"name": "Service", "pipelines": {"main": {
        "entry": {"type": "SubStream", "source": "merge", "name": "Entry"},
        "choice": {"type": "Case", "source": "entry", "name": "Choose"},
        "when": {"type": "When", "source": "choice", "name": "Allowed"},
        "action": {"type": "Process", "source": "when", "name": "Work", "calls": ["entry"]},
        "err": {"type": "Error", "source": "action", "name": "Failure"},
        "reject": {"type": "Map", "source": "err", "name": "Reject"},
        "merge": {"type": "Merge", "sources": ["action", "reject"], "name": "Result"},
    }}}}}
    graph = CanonicalGraph(document)
    full = build_activity_diagram(graph, "main")
    assert any(edge["kind"] == "condition" and edge["label"] == "Allowed" for edge in full["edges"])
    assert any(edge["kind"] == "error" for edge in full["edges"])
    assert {"source": "stream:reject", "target": "stream:merge", "kind": "error", "label": ""} in full["edges"]
    assert {"source": "stream:merge", "target": "return:entry", "kind": "flow", "label": ""} in full["edges"]
    assert any(edge["kind"] == "call" for edge in full["edges"])
    compact = build_activity_diagram(graph, "main", hide_error_paths=True, hide_declared_calls=True)
    keys = {node["id"] for node in compact["nodes"]}
    assert "stream:merge" in keys and "stream:reject" not in keys
    assert not any(edge["kind"] in {"error", "call"} for edge in compact["edges"])


def test_activity_diagram_mcp_selects_pipeline_and_uses_svg_viewer(project, monkeypatch):
    from sa_dsl.execution import ExecutionResult

    class Server:
        def publish(self, snapshot):
            return "http://127.0.0.1:12345/designer/example"

    monkeypatch.setattr(mcp_server, "execute_project", lambda *_: ExecutionResult(
        operation="export", status="success", project_name="Shop", rendered_yaml=yaml.safe_dump(DOCUMENT)))
    monkeypatch.setattr(mcp_server, "_designer_server", lambda: Server())
    response = mcp_server.activity_diagram("checkout", service="web", hide_error_paths=True)
    full = _viewer_snapshot(response)
    response = response.structured_content
    assert full["activityDiagram"] == response["snapshot"]["activityDiagram"]
    assert response["status"] == "success" and response["operation"] == "activity-diagram"
    assert response["snapshot"]["view"]["svgViewer"] is True
    assert response["snapshot"]["activityDiagram"]["title"] == "Web · checkout"
    assert mcp_server.activity_diagram("unknown").structured_content["status"] == "failed"


def test_small_documents_are_returned_whole_and_large_ones_point_to_the_full_resource(project):
    _export(project, DOCUMENT)
    assert json.loads(mcp_server.workspace_graph_resource()) == DOCUMENT
    assert yaml.safe_load(mcp_server.workspace_dsl_resource()) == DOCUMENT
    large = {**DOCUMENT, "types": {f"type{index}": {"name": "T", "description": "x" * 1000} for index in range(150)}}
    _export(project, large)
    for resource, full in ((mcp_server.workspace_graph_resource, mcp_server.workspace_full_graph_resource),
                           (mcp_server.workspace_dsl_resource, mcp_server.workspace_full_dsl_resource)):
        view = json.loads(resource())
        assert view["view"] == "overview" and "not the whole document" in view["notice"]
        assert view["fullResource"].endswith(view["requested"] + "-full")
        assert yaml.safe_load(full()) == large


def _tasks(project, count):
    directory = project / "spec/orders"
    directory.mkdir(parents=True)
    for index in range(1, count + 1):
        (directory / f"task{index}.md").write_text(
            f"# Task {index}/{count}: `Stage{index}`\n\n| Language | `Go` |\n| Kind | `Map` |\n"
            f"| File | `orders/stage{index}.go` |\n\n- Input: `Order`\n")


def test_tasks_are_compact_until_one_is_requested(project):
    _tasks(project, 3)
    listed = mcp_server.inspect_business_tasks(limit=2)
    assert listed["detail"] == "compact" and listed["page"]["nextOffset"] == 2
    assert listed["byOwner"] == {"orders": {"total": 3, "pending": 3}}
    assert "types" not in listed["tasks"][0] and listed["tasks"][0]["file"] == "orders/stage1.go"
    selected = mcp_server.inspect_business_tasks(task="Stage2")
    assert [item["name"] for item in selected["tasks"]] == ["Stage2"] and selected["tasks"][0]["types"]
    assert all("types" in item for item in mcp_server.inspect_business_tasks(detail="full")["tasks"])
    unknown = mcp_server.inspect_business_tasks(task="Stge2")["diagnostics"][0]
    assert "Stage2" in unknown["closest"]


def test_large_task_resource_keeps_totals_and_the_full_list(project):
    _tasks(project, 400)
    view = json.loads(mcp_server.workspace_tasks_resource())
    assert view["byOwner"]["orders"]["total"] == 400 and "tasks" not in view
    assert len(json.loads(mcp_server.workspace_full_tasks_resource())["tasks"]) == 400
