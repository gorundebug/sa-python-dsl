import json
import sys
import tempfile
import unittest
from pathlib import Path

import yaml
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from sa_dsl.designer import DEFAULT_ASSET_BASE


def tool_payload(result) -> dict:
    structured = getattr(result, "structuredContent", None)
    if structured:
        return structured
    for item in result.content:
        text = getattr(item, "text", None)
        if text:
            return json.loads(text)
    raise AssertionError("MCP tool returned no structured or JSON text content")


class McpProtocolTest(unittest.IsolatedAsyncioTestCase):
    async def test_stdio_discovery_workspace_boundary_and_designer_view(self) -> None:
        with tempfile.TemporaryDirectory(prefix="sa-dsl-mcp-") as temporary:
            workspace = Path(temporary)
            (workspace / "architecture.py").write_text(
                "from sa_dsl import Project\nproject = Project('Protocol Test')\n",
                encoding="utf-8",
            )
            manifest = workspace / ".service-architect" / "project.yaml"
            manifest.parent.mkdir()
            manifest.write_text(
                yaml.safe_dump(
                    {
                        "version": 1,
                        "project": {"name": "Protocol Test"},
                        "authoring": {"mode": "python", "entrypoint": "architecture:project"},
                        "canonical": {"output": ".service-architect/build/architecture.yaml"},
                        "generation": {"targets": ["go"]},
                    },
                    sort_keys=False,
                ),
                encoding="utf-8",
            )
            (workspace / "Makefile").write_text("test:\n\t@true\n", encoding="utf-8")
            server = StdioServerParameters(
                command=sys.executable,
                args=["-m", "sa_dsl.mcp_server", "--workspace", str(workspace)],
                cwd=workspace,
                env={"PYTHONPATH": str(Path(__file__).resolve().parents[1] / "src")},
            )

            async with stdio_client(server) as (reader, writer):
                async with ClientSession(reader, writer) as session:
                    await session.initialize()
                    tools = await session.list_tools()
                    self.assertEqual(
                        {
                            "inspect_project",
                            "describe_architecture_object",
                            "inspect_python_authoring",
                            "add_node",
                            "add_endpoint",
                            "connect_ports",
                            "preview_python_changes",
                            "apply_python_changes",
                            "doctor",
                            "refresh_capabilities",
                            "refresh_validation_contract",
                            "validate_project",
                            "export_project",
                            "begin_sign_in",
                            "complete_sign_in",
                            "verify_generation_access",
                            "generate_project",
                            "preview_generation",
                            "apply_generation",
                            "inspect_business_tasks",
                            "task_context",
                            "find_canonical_examples",
                            "inspect_graph",
                            "inspect_pipeline",
                            "activity_diagram",
                            "next_task",
                            "next_review_item",
                            "answer_review_item",
                            "inspect_review_queue",
                            "run_verification",
                            "import_yaml_project",
                            "init_project",
                            "preview_architecture_diff",
                            "designer_view",
                        },
                        {tool.name for tool in tools.tools},
                    )
                    designer_tool = next(
                        tool for tool in tools.tools if tool.name == "designer_view"
                    )
                    guide = tool_payload(await session.call_tool("describe_architecture_object", {"kind": "map"}))
                    self.assertEqual("success", guide["status"])
                    self.assertEqual("Pipeline", guide["factories"][0]["owner"])
                    self.assertIn("function", guide["factories"][0]["signature"])
                    authoring = tool_payload(await session.call_tool(
                        "inspect_python_authoring", {"source_file": "architecture.py"}))
                    self.assertEqual("success", authoring["status"])
                    self.assertIn("sourceRevision", authoring)
                    self.assertTrue(authoring["insertionSites"])
                    stale = tool_payload(await session.call_tool("add_node", {
                        "source_file": "architecture.py", "source_revision": "obsolete",
                        "before_line": 3, "receiver": "pipeline", "factory": "map",
                        "symbol": "quote", "name": "Calculate Quote",
                    }))
                    self.assertEqual("failed", stale["status"])
                    self.assertEqual("SA_STALE_WORKSPACE", stale["diagnostics"][0]["code"])
                    outside = tool_payload(await session.call_tool(
                        "inspect_python_authoring", {"source_file": "../outside.py"}))
                    self.assertEqual("SA_WORKSPACE_BOUNDARY_VIOLATION", outside["diagnostics"][0]["code"])
                    invalid_preview = tool_payload(await session.call_tool(
                        "apply_python_changes", {"preview_id": "../outside", "preview_revision": "unused"}))
                    self.assertEqual("SA_AUTHORING_PREVIEW_INVALID", invalid_preview["diagnostics"][0]["code"])
                    authoring_tools = {tool.name: tool for tool in tools.tools}
                    self.assertTrue(authoring_tools["inspect_python_authoring"].annotations.read_only_hint)
                    self.assertFalse(authoring_tools["add_node"].annotations.read_only_hint)
                    self.assertEqual(
                        "ui://service-architect/designer",
                        designer_tool.meta["ui"]["resourceUri"],
                    )

                    resources = await session.list_resources()
                    designer_resource = next(
                        resource
                        for resource in resources.resources
                        if str(resource.uri) == "ui://service-architect/designer"
                    )
                    self.assertEqual("text/html;profile=mcp-app", designer_resource.mime_type)
                    self.assertIn("resourceDomains", designer_resource.meta["ui"]["csp"])
                    ui = await session.read_resource("ui://service-architect/designer")
                    self.assertIn(f"{DEFAULT_ASSET_BASE}/designer.js", ui.contents[0].text)

                    templates = await session.list_resource_templates()
                    template_uris = {str(item.uri_template) for item in templates.resource_templates}
                    self.assertIn("servicegen://semantics/{topic}", template_uris)
                    self.assertIn("servicegen://capabilities/{language}", template_uris)
                    self.assertIn("servicegen://validation/rules/{code}", template_uris)
                    semantics = await session.read_resource("servicegen://semantics/operators")
                    self.assertIn("MultiJoin", semantics.contents[0].text)
                    for uri in (
                        "servicegen://semantics/index",
                        "servicegen://semantics/http-grpc",
                        "servicegen://examples/http-grpc",
                        "servicegen://authoring/typed-api",
                        "servicegen://authoring/typed-api-Project-grpc_connector",
                    ):
                        response = await session.read_resource(uri)
                        document = json.loads(response.contents[0].text)
                        self.assertNotIn("status", document, uri)
                    self.assertIn("servicegen://rules/{rule_id}", template_uris)
                    rule = json.loads((await session.read_resource("servicegen://rules/SA-GRAPH-002")).contents[0].text)
                    self.assertTrue(rule["rule"]["requirement"])
                    unknown = await session.read_resource("servicegen://rules/SA-UNKNOWN-001")
                    self.assertEqual("not_found", json.loads(unknown.contents[0].text)["status"])
                    missing = await session.read_resource("servicegen://semantics/missing")
                    self.assertEqual("not_found", json.loads(missing.contents[0].text)["status"])
                    language = await session.read_resource("servicegen://capabilities/go")
                    self.assertEqual("unavailable", json.loads(language.contents[0].text)["status"])
                    capabilities = await session.read_resource(
                        "servicegen://workspace/current/capabilities"
                    )
                    self.assertIn("refresh_capabilities", capabilities.contents[0].text)
                    validation_contract = await session.read_resource(
                        "servicegen://workspace/current/validation-contract"
                    )
                    self.assertIn(
                        "refresh_validation_contract",
                        validation_contract.contents[0].text,
                    )

                    inspected = tool_payload(await session.call_tool("inspect_project", {"project_path": "."}))
                    self.assertEqual("Protocol Test", inspected["project"]["name"])

                    preview = tool_payload(
                        await session.call_tool(
                            "preview_architecture_diff", {"project_path": "."}
                        )
                    )
                    self.assertEqual("success", preview["status"])
                    self.assertFalse(preview["preview"]["hasBaseline"])
                    self.assertTrue(
                        preview["preview"]["candidateRevision"].startswith("sha256:")
                    )
                    self.assertFalse(
                        (workspace / ".service-architect/build/architecture.yaml").exists()
                    )

                    rejected = tool_payload(await session.call_tool("inspect_project", {"project_path": "../outside"}))
                    self.assertEqual("failed", rejected["status"])
                    self.assertEqual(
                        "SA_WORKSPACE_BOUNDARY_VIOLATION",
                        rejected["diagnostics"][0]["code"],
                    )

                    opened = await session.call_tool("designer_view", {"project_path": "."})
                    view = tool_payload(opened)
                    self.assertEqual("success", view["status"])
                    self.assertEqual("read-only", view["snapshot"]["mode"])
                    self.assertNotIn("canonicalYaml", view["snapshot"])
                    self.assertEqual(view["snapshot"]["revision"], opened.meta["service-architect/snapshot"]["revision"])
                    self.assertTrue(opened.meta["service-architect/snapshot"]["canonicalYaml"])
                    self.assertTrue(view["snapshot"]["revision"].startswith("sha256:"))
                    self.assertTrue(view["ui"]["fallbackUrl"].startswith("http://127.0.0.1:"))

                    progress = []
                    async def capture_progress(value, total, message):
                        progress.append((value, total, message))

                    verified = tool_payload(
                        await session.call_tool(
                            "run_verification",
                            {"project_path": ".", "verification": "test"},
                            progress_callback=capture_progress,
                        )
                    )
                    self.assertEqual("success", verified["status"])
                    self.assertGreaterEqual(len(progress), 2)
                    audit = await session.read_resource("servicegen://workspace/current/audit")
                    self.assertIn("run-verification", audit.contents[0].text)


if __name__ == "__main__":
    unittest.main()
