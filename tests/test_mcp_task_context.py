import asyncio
import json
import sys
from pathlib import Path

import pytest
import yaml
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from sa_dsl import mcp_server
from sa_dsl.canonical_examples import catalogue, find_examples
from sa_dsl.runtime_contracts import CONTRACT_LANGUAGES, CONTRACT_VERSION
from tests.test_generation_transaction import project_workspace


@pytest.mark.parametrize("language", CONTRACT_LANGUAGES)
def test_examples_use_exact_language_and_native_connector(language):
    examples = find_examples(language, "Query", "PostgreSQL", operation="Rows")
    assert examples["version"] == CONTRACT_VERSION
    assert examples["total"] == 2
    for example in examples["examples"]:
        assert example["language"] == language
        assert example["connector"].startswith("PostgreSQL")
        assert example["queryOperation"] == "Rows"
        assert example["model"]["endpoint"]
        assert example["implementation"]["code"]
        assert example["tests"]
        assert "build_project" in example["pythonModel"]["code"]
    properties = find_examples(language, feature="properties")
    assert any(item.get("implementation") and item.get("tests") and item.get("pythonModel")
               for item in properties["examples"])
    listeners = find_examples(language, feature="config-listener")
    assert listeners["total"] > 0
    assert find_examples(language, operator="CallGroup")["total"] > 0


def test_catalogue_no_fuzzy_cross_language_results():
    assert find_examples("rust", "Input", "RabbitMQ")["total"] == 0
    assert find_examples("typescript", "Input", "RabbitMQ")["total"] == 0
    examples = find_examples("typescript", "Sink", "RabbitMQ")["examples"]
    assert len(examples) == 1 and examples[0]["project"] == "rabbitmq-publisher"
    assert examples[0]["pythonModel"] and examples[0]["tests"]
    assert find_examples("go", "Input", "NATS Core")["total"] > 0
    assert find_examples("typescript", "Input", "NATS JetStream")["total"] > 0
    assert find_examples("go", "Query", "PostgreSQLKysely")["total"] == 0
    result = find_examples("go")
    assert "Query" in result["coverage"]["operators"]
    assert "properties" in result["coverage"]["features"]
    assert result["examples"] == []
    ids = [entry["id"] for entry in catalogue()["entries"]]
    assert len(set(ids)) == len(ids)
    assert mcp_server.find_canonical_examples("unknown")["status"] == "failed"


def _workspace(tmp_path: Path, monkeypatch):
    authoring = tmp_path / "authoring"
    authoring.mkdir()
    manifest = project_workspace(authoring)
    data = yaml.safe_load(manifest.manifest_path.read_text())
    data["generation"]["outputDirectory"] = "../generated"
    manifest.manifest_path.write_text(yaml.safe_dump(data))
    canonical = authoring / manifest.canonical.output
    canonical.parent.mkdir(parents=True)
    canonical.write_text(yaml.safe_dump({
        "services": {"worker": {"programmingLanguage": "GoLang", "pipelines": {"flow": {
            "input": {"type": "SubStream", "name": "Start", "valueType": "text", "source": "work"},
            "work": {"type": "Map", "name": "Work", "functionName": "Work", "source": "input", "valueType": "text"},
        }}}}, "types": {"text": {"type": "String", "name": "Text"}},
    }))
    generated = tmp_path / "generated"
    task_path = "spec/worker/flow/task-work.Work.md"
    document = generated / task_path
    document.parent.mkdir(parents=True)
    document.write_text('''# Task: `Work`

| Field | Value |
|-------|-------|
| Language | `Go` |
| Kind | `Map` |
| File | `worker/work.go` |
| Test | `worker/work_test.go` |

## Behaviour
Transform text.

## Stream types
- Input: `Text` — `worker/text.go`
- Output: `Text` — `worker/text.go`

## Checklist
- [x] Read the rules
- [ ] Run `make test`
''')
    receipt = {"id": "worker/golang/work/Work/operator", "path": task_path, "name": "Work", "owner": "worker",
               "pipeline": "flow", "target": "golang", "operator": "map", "role": "operator",
               "implementation": "worker/work.go", "test": "worker/work_test.go", "maker": "MakeWork",
               "document": "historical generated copy", "commands": ["make test"],
               "uses": [{"service": "worker", "pipeline": "flow", "stream": "work"}]}
    index = generated / "spec/tasks.generated.json"
    index.write_text(json.dumps({"generatorVersion": "0.2.221", "tasks": [receipt]}))
    (generated / "worker").mkdir()
    (generated / "worker/work.go").write_text("package worker\n// current implementation\n")
    (generated / "worker/work_test.go").write_text("package worker\n// current test\n")
    (generated / "worker/text.go").write_text("package worker\ntype Text string\n")
    (generated / "Makefile").write_text("test:\n\ttrue\n")
    (authoring / "architecture.py").write_text("raise RuntimeError('must not execute authoring')\n")
    monkeypatch.setattr(mcp_server, "_workspace", type(mcp_server._workspace)(tmp_path))
    return task_path, canonical, index


def test_task_context_names_rules_without_repeating_their_text(tmp_path, monkeypatch):
    task, _, _ = _workspace(tmp_path, monkeypatch)
    (tmp_path / "generated/spec/rules.md").write_text("# Implementation Rules\n" + "Follow the model.\n" * 50)
    rules = mcp_server.task_context(task, project_path="authoring")["rules"]
    assert all(rule["title"] and "requirement" not in rule for rule in rules["applicable"])
    assert all(isinstance(title, str) and title for title in rules["conditional"].values())
    listed = [*(rule["id"] for rule in rules["applicable"]), *rules["conditional"]]
    assert len(set(listed)) == len(listed) > 40
    assert rules["projectRules"]["path"] == "spec/rules.md" and rules["projectRules"]["sha256"]
    assert "content" not in rules["projectRules"]
    for rule in listed:
        assert json.loads(mcp_server.architecture_rule_resource(rule))["rule"]["requirement"], rule


def test_task_context_defines_every_type_once(tmp_path, monkeypatch):
    task, _, _ = _workspace(tmp_path, monkeypatch)
    result = mcp_server.task_context(task, project_path="authoring")
    node = result["bindings"][0]["node"]
    assert node["typesInPipeline"] == ["text"] and node["types"] == {}
    assert result["pipelines"][0]["types"]["text"]["name"] == "Text"
    assert all("coverage" not in example for example in result["examples"])


def test_task_context_reads_actual_task_and_generated_output(tmp_path, monkeypatch):
    task, _, _ = _workspace(tmp_path, monkeypatch)
    result = mcp_server.task_context(task, project_path="authoring")
    assert result["status"] == "success", result
    assert result["generatedDirectory"] == "generated"
    assert "[x] Read the rules" in result["taskDocument"]["content"]
    assert result["generatedTask"]["maker"] == "MakeWork"
    assert result["bindings"][0]["node"]["node"]["work"]["functionName"] == "Work"
    assert result["pipelines"][0]["pipeline"] == "flow"
    assert {source["path"] for source in result["files"]} == {"worker/work.go", "worker/work_test.go", "worker/text.go"}
    assert result["rules"]["applicable"]
    assert result["examples"][0]["total"] > 0
    assert "architecture-check" in result["verification"]["verificationIds"]
    assert mcp_server.task_context("worker/work.go", project_path="authoring")["task"]["id"] == task
    assert mcp_server.task_context("worker/golang/work/Work/operator", project_path="authoring")["task"]["id"] == task


def test_task_context_rejects_stale_binding_and_outside_source(tmp_path, monkeypatch):
    task, canonical, index = _workspace(tmp_path, monkeypatch)
    document = yaml.safe_load(canonical.read_text())
    document["services"]["worker"]["pipelines"]["flow"].pop("work")
    canonical.write_text(yaml.safe_dump(document))
    result = mcp_server.task_context(task, project_path="authoring")
    assert result["diagnostics"][0]["code"] == "SA_TASK_CONTEXT_STALE"
    document["services"]["worker"]["pipelines"]["flow"]["work"] = {"type": "Map", "source": "input"}
    canonical.write_text(yaml.safe_dump(document))
    task_file = index.parent.parent / task
    task_file.write_text(task_file.read_text().replace("worker/work.go", "../../outside.go"))
    result = mcp_server.task_context(task, project_path="authoring")
    assert result["diagnostics"][0]["code"] == "SA_TASK_CONTEXT_INVALID"


def test_new_tools_through_stdio(tmp_path, monkeypatch):
    task, _, _ = _workspace(tmp_path, monkeypatch)
    parameters = StdioServerParameters(command=sys.executable,
        args=["-m", "sa_dsl.mcp_server", "--workspace", str(tmp_path)])

    async def verify():
        async with asyncio.timeout(30):
            async with stdio_client(parameters) as (reader, writer):
                async with ClientSession(reader, writer) as session:
                    await session.initialize()
                    result = await session.call_tool("task_context", {"task": task, "project_path": "authoring"})
                    assert not result.is_error
                    value = result.structured_content or json.loads(result.content[0].text)
                    assert value["status"] == "success", value
                    assert value["task"]["id"] == task
                    result = await session.call_tool("find_canonical_examples", {"language": "go", "operator": "Query", "connector": "PostgreSQL", "operation": "Rows"})
                    assert not result.is_error
                    value = result.structured_content or json.loads(result.content[0].text)
                    assert value["status"] == "success" and value["total"] == 2
    asyncio.run(verify())


def test_task_context_uses_generated_key_and_matches_old_authoring_name(tmp_path, monkeypatch):
    task, canonical, index = _workspace(tmp_path, monkeypatch)
    generated = index.parent.parent
    receipt = json.loads(index.read_text())
    receipt["project"] = "example"
    receipt["tasks"][0]["uses"][0]["stream"] = "legacy:work"
    index.write_text(json.dumps(receipt))
    graph = yaml.safe_load(canonical.read_text())
    flow = graph["services"]["worker"]["pipelines"]["flow"]
    flow["legacy:work"] = flow.pop("work")
    flow["input"]["source"] = "legacy:work"
    path = generated / "graph/example.generated.yaml"
    path.parent.mkdir()
    path.write_text(yaml.safe_dump(graph))
    result = mcp_server.task_context(task, project_path="authoring")
    assert result["status"] == "success", result
    assert result["graphOrigin"] == "generated"
    assert result["generatedGraphFile"] == "graph/example.generated.yaml"
    assert result["bindings"][0]["authoringBinding"] == {"status": "matched", "service": "worker", "node": "work"}
    assert "legacy:work" in result["bindings"][0]["node"]["node"]
