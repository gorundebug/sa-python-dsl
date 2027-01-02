"""Behavior added after watching an agent build a project from an empty folder."""
from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

from sa_dsl import (
    Appearance, DataType, Function, Golang, LOCAL_MODULE, Project, ServiceModule,
)
from sa_dsl import mcp_server
from sa_dsl.architecture_objects import describe_architecture_object
from sa_dsl.authoring_errors import _model_suggestion
from sa_dsl.auto_layout import COLUMN_WIDTH, automatic_positions
from sa_dsl.business_tasks import run_verification
from sa_dsl.generation_report import (
    compact_merge, compare_configuration_values, configuration_diagnostics,
)
from sa_dsl.pattern_recipes import PATTERN_RECIPES
from sa_dsl.runtime_contracts import CONTRACT_LANGUAGES, contract_language
from sa_dsl.validation import validate_project


@pytest.fixture
def workspace(tmp_path, monkeypatch):
    root = tmp_path / "shop"
    root.mkdir()
    monkeypatch.setattr(mcp_server, "_workspace", mcp_server.WorkspaceBoundary(root))
    return root


# --- creating a project -------------------------------------------------------

def test_init_project_creates_a_project_the_other_tools_accept(workspace):
    created = mcp_server.init_project()
    assert (created["status"], created["projectPath"]) == ("success", "shop-architecture")
    assert (workspace / created["sourceFile"]).is_file()
    assert mcp_server.inspect_project(created["projectPath"])["status"] == "success"


def test_init_project_never_replaces_an_existing_project(workspace):
    source = workspace / mcp_server.init_project()["sourceFile"]
    source.write_text("mine", encoding="utf-8")
    again = mcp_server.init_project()
    assert (again["status"], again["diagnostics"][0]["code"]) == ("failed", "SA_PROJECT_INIT_FAILED")
    assert source.read_text(encoding="utf-8") == "mine"


def test_missing_workspace_folder_is_explained_without_a_traceback():
    result = subprocess.run(
        [sys.executable, "-m", "sa_dsl.mcp_server", "--workspace", "/path/to/project"],
        capture_output=True, text=True, timeout=60)
    assert result.returncode == 2
    assert "Pass an existing folder" in result.stderr and "Traceback" not in result.stderr


# --- sign-in ------------------------------------------------------------------

def test_sign_in_hands_the_turn_back_before_completing(workspace, monkeypatch):
    mcp_server.init_project()
    monkeypatch.delenv("SERVICE_ARCHITECT_API_KEY", raising=False)
    monkeypatch.setattr(mcp_server, "credential_source", lambda _: None)
    monkeypatch.setattr(mcp_server._browser_sign_in, "begin", lambda: {
        "verificationUrl": "https://gorundebug.com/x", "userCode": "ABCD", "expiresInSeconds": 600})
    steps = mcp_server.begin_sign_in("shop-architecture")["nextSteps"]
    assert "End your turn" in steps[1] and "complete_sign_in" in steps[2]


# --- generation report --------------------------------------------------------

def _write(root: Path, name: str, document) -> None:
    path = root / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(yaml.safe_dump(document), encoding="utf-8")


CONFIG = {"services": {"a": {"httpPort": "$aHttpPort"}}, "streams": {"wait": {"duration": "$waitDuration"}}}
VALUES = {"services": {"a": {"httpPort": 8080}}, "streams": {"wait": {"duration": 300}}}


def _report(config_action="OVR"):
    return {"files": [{"action": config_action, "path": "a/config/config.yaml"},
                      {"action": "SKP", "path": "a/config/overrides.yaml"}]}


def test_values_missing_from_the_preserved_file_are_named_with_the_model_value(tmp_path):
    incoming, destination = tmp_path / "in", tmp_path / "out"
    _write(incoming, "a/config/config.yaml", CONFIG)
    _write(incoming, "a/config/overrides.yaml", VALUES)
    _write(destination, "a/config/overrides.yaml", {"services": {"a": {"httpPort": 8080}}})
    gaps = compare_configuration_values(incoming, destination, _report())
    assert gaps == [{"valuesFile": "a/config/overrides.yaml", "configFile": "a/config/config.yaml", "missing": [
        {"path": "streams.wait.duration", "placeholder": "$waitDuration", "modelValue": 300}], "different": []}]
    diagnostic = configuration_diagnostics(gaps)[0]
    assert (diagnostic["severity"], diagnostic["file"]) == ("warning", "a/config/overrides.yaml")


def test_value_changed_in_the_model_but_not_in_the_preserved_file_is_named(tmp_path):
    incoming, destination = tmp_path / "in", tmp_path / "out"
    _write(incoming, "a/config/config.yaml", CONFIG)
    _write(incoming, "a/config/overrides.yaml", VALUES)
    _write(destination, "a/config/overrides.yaml", {**VALUES, "streams": {"wait": {"duration": 1000}}})
    gaps = compare_configuration_values(incoming, destination, _report())
    assert gaps == [{"valuesFile": "a/config/overrides.yaml", "configFile": "a/config/config.yaml", "missing": [],
                     "different": [{"path": "streams.wait.duration", "placeholder": "$waitDuration", "modelValue": 300}]}]
    diagnostics = configuration_diagnostics(gaps)
    assert [item["code"] for item in diagnostics] == ["SA_CONFIG_VALUES_DIFFER"]
    assert "1000" not in str(diagnostics)  # a preserved value can be a secret


def test_new_service_has_no_gap_and_an_empty_value_is_not_missing(tmp_path):
    incoming, destination = tmp_path / "in", tmp_path / "out"
    _write(incoming, "a/config/config.yaml", CONFIG)
    _write(incoming, "a/config/overrides.yaml", VALUES)
    destination.mkdir()
    assert compare_configuration_values(incoming, destination, _report("ADD")) == []
    _write(destination, "a/config/overrides.yaml", {**VALUES, "streams": {"wait": {"duration": None}}})
    assert compare_configuration_values(incoming, destination, _report())[0]["missing"] == []


def test_preserved_config_is_compared_instead_of_the_generated_one(tmp_path):
    incoming, destination = tmp_path / "in", tmp_path / "out"
    _write(incoming, "a/config/config.yaml", CONFIG)
    _write(incoming, "a/config/overrides.yaml", VALUES)
    _write(destination, "a/config/config.yaml", {"services": {"a": {"httpPort": 1}}})
    _write(destination, "a/config/overrides.yaml", {})
    assert compare_configuration_values(incoming, destination, _report("SKP")) == []


def test_unreadable_values_do_not_break_the_merge_result(tmp_path):
    incoming, destination = tmp_path / "in", tmp_path / "out"
    _write(incoming, "a/config/config.yaml", CONFIG)
    (destination / "a/config").mkdir(parents=True)
    (destination / "a/config/overrides.yaml").write_text("a: [", encoding="utf-8")
    assert compare_configuration_values(incoming, destination, _report()) == []


def test_compact_merge_accounts_for_every_path():
    files = ([{"action": "ADD", "path": f"api/f{index}"} for index in range(20)]
             + [{"action": "ADD", "path": "Makefile"}]
             + [{"action": "OVR", "path": f"svc/o{index}"} for index in range(30)]
             + [{"action": "STALE", "path": "old.go"}, {"action": "SKP", "path": "mine.go"}])
    compact = compact_merge({"summary": {"added": 21}, "files": files}, full_report="r.json")
    assert compact["countsByDirectory"] == {"ADD": {"./": 1, "api/": 20}}
    assert len(compact["paths"]["OVR"]) == 30
    assert compact["paths"]["STALE"] == ["old.go"] and compact["paths"]["SKP"] == ["mine.go"]
    assert compact["omittedPaths"] + sum(map(len, compact["paths"].values())) == len(files)
    assert compact["fullReport"] == "r.json" and "files" not in compact


# --- architecture-check status --------------------------------------------------

PENDING = {"code": "SA-TASK-002", "severity": "error",
           "message": "Verification passed; current review queue items remain unanswered, stale or blocked"}


@pytest.mark.parametrize(("diagnostics", "extra", "status"), [
    ([PENDING], {}, "review_pending"),
    ([PENDING, {"code": "SA-X", "severity": "warning", "message": "note"}], {}, "review_pending"),
    ([PENDING, {"code": "SA-MAKER-002", "severity": "error", "message": "broken"}], {}, "failed"),
    ([{**PENDING, "message": "Affected task has no completion in spec/progress.md"}], {}, "failed"),
    ([PENDING], {"diagnosticsTruncated": True}, "failed"),
    ([], {}, "failed"),
])
def test_only_open_review_questions_are_reported_as_pending(tmp_path, diagnostics, extra, status):
    (tmp_path / "Makefile").write_text("architecture-check:\n\t@true\n", encoding="utf-8")
    report = {"ruleCatalogVersion": "1.3.0", "diagnostics": diagnostics, **extra}
    result = run_verification(
        tmp_path, "architecture-check",
        runner=lambda command, **_: subprocess.CompletedProcess(command, 2, json.dumps(report), ""))
    assert result["status"] == status


# --- runtime contracts ----------------------------------------------------------

@pytest.mark.parametrize("kind", ["join", "multi-join", "delay", "http-endpoint", "grpc-endpoint"])
@pytest.mark.parametrize("language", CONTRACT_LANGUAGES)
def test_runtime_contract_answers_for_every_language(kind, language):
    contract = describe_architecture_object(kind, language)["runtimeContract"]
    assert contract["language"] == language and contract["behavior"]
    assert contract["sdkVersion"] in contract["exampleSource"] and contract["example"]


def test_runtime_contract_without_a_language_gives_only_the_common_rules():
    contract = describe_architecture_object("delay")["runtimeContract"]
    assert contract["behavior"] and contract["languages"] == list(CONTRACT_LANGUAGES)
    assert "example" not in contract and "language" in contract["nextStep"]


def test_runtime_contract_reports_what_differs_in_one_runtime():
    def notes(kind, language):
        return " ".join(describe_architecture_object(kind, language)["runtimeContract"]["languageNotes"])
    assert "optional delayError" in notes("delay", "cpp-userver")
    assert "request_deadline or cancellation event" in notes("http-endpoint", "python")
    assert "Difference" not in notes("http-endpoint", "go")


@pytest.mark.parametrize("name, expected", [
    ("Golang", "go"), ("C++ userver", "cpp-userver"), ("CPP_CORO", "cpp-coro"), ("cppUserver", "cpp-userver"), ("TypeScript", "typescript")])
def test_contract_language_accepts_the_names_used_elsewhere(name, expected):
    assert contract_language(name) == expected


def test_unknown_contract_language_lists_the_available_ones():
    result = describe_architecture_object("delay", "java")
    assert result["status"] == "not_found" and "rust" in result["available"]


def test_runtime_examples_match_the_published_projects():
    root = Path(__file__).resolve().parents[1]
    subprocess.run([sys.executable, str(root / "scripts/sync_runtime_examples.py"), "--check"], check=True)


def test_objects_without_a_contract_do_not_mention_one():
    assert "runtimeContract" not in describe_architecture_object("map")


# --- automatic layout -------------------------------------------------------------

def _pipeline(project: Project, name: str):
    service = project.service(name, language=Golang(), module=ServiceModule(path=f"example.com/{name}"))
    return service, service.pipeline("Main")


def _map(pipeline, name, source=None, **values):
    text = Project("Types").string_type("Text")
    return pipeline.map(name, source=source, value_type=text,
                        function=Function(name, module=LOCAL_MODULE), **values)


def test_unplaced_nodes_follow_the_flow_without_overlapping():
    project = Project("Layout")
    service, pipeline = _pipeline(project, "a")
    first = _map(pipeline, "First")
    split = pipeline.split("Split", source=first)
    left, right = _map(pipeline, "Left", split), _map(pipeline, "Right", split)
    merge = pipeline.merge("Merge", sources=(left, right))
    _, other = _pipeline(project, "b")
    lone = _map(other, "Lone")
    positions = automatic_positions(project.services.values())
    columns = [positions[id(item)][0] // COLUMN_WIDTH for item in (first, split, left, right, merge)]
    assert columns == [0, 1, 2, 2, 3]
    assert len(set(positions.values())) == 6
    assert positions[id(lone)][1] > max(positions[id(item)][1] for item in (first, left, right, merge))
    assert service.to_document(positions)["appearance"]["pipelines"]["main"]["merge"]["x"] == 3 * COLUMN_WIDTH


def test_cycles_terminate_and_authored_coordinates_stay():
    project = Project("Layout")
    _, pipeline = _pipeline(project, "a")
    placed = _map(pipeline, "Placed", appearance=Appearance(x=-5, y=700))
    partial = _map(pipeline, "Partial", placed, appearance=Appearance(x=40))
    one = _map(pipeline, "One")
    two = _map(pipeline, "Two", one)
    two >> one
    positions = automatic_positions(project.services.values())
    assert set(positions) == {id(one), id(two)}
    assert all(y > 700 for _, y in positions.values())
    exported = project.to_document()["services"]["a"]["appearance"]["pipelines"]["main"]
    assert exported["placed"] == {"x": -5, "y": 700} and exported["partial"] == {"x": 40, "y": 0}


def test_fully_placed_projects_are_untouched():
    project = Project("Layout")
    _, pipeline = _pipeline(project, "a")
    _map(pipeline, "Placed", appearance=Appearance(x=1, y=2))
    assert automatic_positions(project.services.values()) == {}


def test_request_identity_leaves_the_stream_id_to_the_runtime() -> None:
    from sa_dsl.endpoint_handlers import ENDPOINT_HANDLERS

    assert "GetStreamID" not in ENDPOINT_HANDLERS["methods"]
    identity = ENDPOINT_HANDLERS["requestIdentity"]
    assert "x-stream-id" in identity["sinks"]["messageSinks"][0]
    # The method of older SDKs is named only where the difference is explained.
    mentions = [text for text in identity["exceptions"] if "GetStreamID" in text]
    assert len(mentions) == 1 and "v0.2.208" in mentions[0]


# --- type names -------------------------------------------------------------------

@pytest.mark.parametrize("name", ["string", "int32", "unicode string", "error"])
def test_a_type_cannot_be_named_like_a_built_in_one(name):
    project = Project("Types")
    project.string_type(name)
    found = [item for item in validate_project(project) if item.path.endswith(".name")]
    assert [item.code for item in found] == ["SG_SEMANTIC_INVALID_IDENTIFIER"]


def test_a_stream_refers_to_a_declared_type_only():
    project = Project("Types")
    _, pipeline = _pipeline(project, "a")
    pipeline.map("Map", value_type=DataType.INT32, function=Function("Map", module=LOCAL_MODULE))
    found = [item for item in validate_project(project) if item.path.endswith(".valueType")]
    assert [item.code for item in found] == ["SG_SEMANTIC_UNKNOWN_REFERENCE"]
    assert "built-in type 'int32'" in found[0].message
    assert "project.int32_type(" in _model_suggestion(found[0].to_dict())


def test_pattern_examples_use_the_go_version_of_the_sdk():
    go_mod = Path(__file__).resolve().parents[2] / "servicelib/go.mod"
    if not go_mod.is_file():
        pytest.skip("the Go SDK is not next to this repository")
    version = re.search(r"^go (\S+)", go_mod.read_text(), re.MULTILINE).group(1)
    for name, recipe in PATTERN_RECIPES.items():
        code = json.dumps(recipe)
        assert set(re.findall(r'version=\\?"(\d[\d.]*)', code)) <= {version}, name


def test_object_descriptions_include_the_constructors_of_their_arguments():
    arguments = describe_architecture_object("service")["argumentTypes"]
    assert arguments["ServiceModule"] == "ServiceModule(path: str)"
    assert "Golang(version: str | None = None)" in arguments["ServiceLanguage"]
    assert "JoinStorageType.HASH_MAP" in describe_architecture_object("multi-join")["argumentTypes"]["JoinStorageType"]
