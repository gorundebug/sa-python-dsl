import subprocess
import sys

import pytest

from sa_dsl import mcp_server
from sa_dsl.execution import execute_project
from sa_dsl.manifest import load_manifest

MODEL = '''from sa_dsl import Function, Golang, LOCAL_MODULE, Project, ServiceModule

project = Project("Example")
value = project.string_type("Tick")
service = project.service("Quotes", language=Golang(version="1.25.4"), module=ServiceModule("example.com/quotes"))
pipeline = service.pipeline("Quote")
entry = pipeline.substream("Quote entry", value_type=value)


def stage(name, source):
    return pipeline.map(name, source=source, value_type=value,
                        function=Function(name.replace(" ", ""), module=LOCAL_MODULE, description="Stage."))


first = stage("First stage", entry)
first >> entry
'''


def _validate(tmp_path, before="", after="", source=MODEL):
    assert before in source
    (tmp_path / ".service-architect").mkdir(exist_ok=True)
    (tmp_path / ".service-architect/project.yaml").write_text(
        "version: 1\nproject: {name: Example}\nauthoring: {mode: python, entrypoint: 'architecture:project'}\n"
        "canonical: {output: .service-architect/build/example.yaml}\ngeneration: {targets: [go]}\n")
    (tmp_path / "architecture.py").write_text(source.replace(before, after, 1) if before else source)
    return execute_project(load_manifest(tmp_path), "validate")


def _line(text, source):
    return next(index for index, line in enumerate(source.splitlines(), 1) if text in line)


def test_the_unchanged_model_is_valid(tmp_path):
    result = _validate(tmp_path)
    assert result.succeeded, result.diagnostics


def test_misspelled_method_names_the_line_the_method_and_its_signature(tmp_path):
    diagnostic = _validate(tmp_path, "pipeline.map(", "pipeline.mapp(").diagnostics[0]
    assert diagnostic["message"] == "AttributeError: 'Pipeline' object has no attribute 'mapp'"
    assert diagnostic["location"]["file"] == "architecture.py"
    assert diagnostic["location"]["line"] == _line("return pipeline.map(", MODEL)
    assert [item["line"] for item in diagnostic["calledFrom"]] == [_line("first = stage(", MODEL)]
    assert diagnostic["closest"][0] == "map"
    assert diagnostic["signature"].startswith("Pipeline.map(name: 'str', *, function:")


def test_wrong_keyword_returns_the_accepted_signature(tmp_path):
    result = _validate(tmp_path, source=MODEL + 'project.pool("Workers", workers=1)\n').diagnostics[0]
    assert "executors_count" in result["signature"]
    assert result["location"]["code"] == 'project.pool("Workers", workers=1)'
    close = _validate(tmp_path, "value_type=value)\n", "value_typ=value)\n").diagnostics[0]
    assert close["closest"] == ["value_type"]


def test_wrong_constructor_keyword_returns_the_constructor_signature(tmp_path):
    result = _validate(tmp_path, 'description="Stage."', 'descripton="Stage."').diagnostics[0]
    assert result["closest"][0] == "description"
    assert result["signature"].startswith("Function(")


@pytest.mark.parametrize("before,after,expected", [
    ("LOCAL_MODULE, Project", "LOCAL_MODULE, Projct, Project", "Did you mean Project"),
    ("Function, Golang", "Golang", "Import it: from sa_dsl import Function"),
])
def test_missing_names_are_explained(tmp_path, before, after, expected):
    diagnostic = _validate(tmp_path, before, after).diagnostics[0]
    assert expected in diagnostic["suggestion"]
    assert diagnostic["location"]["file"] == "architecture.py"
    assert all(item["file"] == "architecture.py" for item in diagnostic.get("calledFrom", ()))


def test_syntax_error_has_its_own_line(tmp_path):
    diagnostic = _validate(tmp_path, "first >> entry", "first >> >> entry").diagnostics[0]
    assert diagnostic["location"]["line"] == _line("first >> entry", MODEL)


def test_project_errors_are_not_given_dsl_advice(tmp_path):
    diagnostic = _validate(tmp_path, source=MODEL + "'text'.mapp()\n").diagnostics[0]
    assert "location" in diagnostic
    assert not {"suggestion", "signature", "available"} & set(diagnostic)


def test_model_diagnostic_points_at_the_declaration_and_the_repair(tmp_path):
    source = MODEL + 'second = stage("Second stage", first)\nthird = stage("Third stage", first)\n'
    result = _validate(tmp_path, source=source)
    diagnostic = next(item for item in result.diagnostics if "multiple consumers" in item["message"])
    assert diagnostic["location"]["line"] == _line("return pipeline.map(", source)
    assert _line("first = stage(", source) in [item["line"] for item in diagnostic["calledFrom"]]
    assert "pipeline.split(" in diagnostic["suggestion"]


def test_cli_prints_the_location_and_suggestion(tmp_path):
    _validate(tmp_path, "pipeline.map(", "pipeline.mapp(")
    completed = subprocess.run([sys.executable, "-m", "sa_dsl.cli", "validate", "--project", str(tmp_path)],
                               capture_output=True, text=True, check=False)
    assert "at architecture.py:" in completed.stderr
    assert "Did you mean map" in completed.stderr


@pytest.fixture
def workspace(tmp_path):
    previous = mcp_server._workspace.root
    mcp_server.configure_workspace(tmp_path)
    yield tmp_path
    mcp_server.configure_workspace(previous)


def _project(root):
    (root / ".service-architect").mkdir(parents=True)
    (root / ".service-architect/project.yaml").write_text("version: 1\n")


def test_only_project_is_used_when_the_call_names_none(workspace):
    _project(workspace / "shop-architecture")
    _project(workspace / "node_modules/ignored")
    _project(workspace / ".hidden/ignored")
    assert mcp_server._project_path(".") == (workspace / "shop-architecture").resolve()
    assert "projects" not in mcp_server.inspect_project()["diagnostics"][0]


def test_wrong_path_names_the_only_project_and_does_not_use_it(workspace):
    _project(workspace / "shop-architecture")
    diagnostic = mcp_server.inspect_project("absent")["diagnostics"][0]
    assert diagnostic["projects"] == ["shop-architecture"]
    assert 'project_path="shop-architecture"' in diagnostic["suggestion"]


def test_several_projects_are_not_chosen_for_an_omitted_path(workspace):
    for name in ("one", "two"):
        _project(workspace / name)
    assert mcp_server.inspect_project()["diagnostics"][0]["projects"] == ["one", "two"]


def test_missing_manifest_lists_several_projects_without_choosing(workspace):
    for name in ("one", "two"):
        _project(workspace / name)
    diagnostic = mcp_server.validate_project("absent")["diagnostics"][0]
    assert diagnostic["projects"] == ["one", "two"]
    assert "Choose" in diagnostic["suggestion"]


def test_missing_manifest_without_projects_says_how_to_start(workspace):
    diagnostic = mcp_server.inspect_project()["diagnostics"][0]
    assert diagnostic["projects"] == []
    assert "init_project" in diagnostic["suggestion"]


def test_invalid_manifest_is_not_reported_as_missing(workspace):
    _project(workspace)
    assert "projects" not in mcp_server.inspect_project()["diagnostics"][0]
