"""Short answers keep what needs an action and say where the rest is."""
import json
import subprocess

import pytest

from sa_dsl import review_queue
from sa_dsl.business_tasks import BusinessTaskError, task_path
from sa_dsl.canonical_examples import find_examples, select_examples
from sa_dsl.runtime_contracts import CONTRACT_LANGUAGES
from sa_dsl.verification_report import OUTPUT_TAIL, compact_verification, store_verification


def _rule(code, status):
    return {"code": code, "status": status, "title": f"Title {code}", "requirement": "long " * 200}


def test_architecture_check_names_open_rules_and_counts_the_rest(tmp_path):
    result = {"status": "failed", "exitCode": 2, "stdout": "", "stderr": "progress " * 500, "architectureReport": {
        "tasks": {"total": 2}, "summary": {"errors": 1}, "diagnostics": [{"code": "A"}],
        "rules": [_rule("A", "violation"), _rule("B", "review_required"), _rule("C", "passed"), _rule("D", "passed")]}}
    full_report = store_verification(tmp_path, "architecture-check", result)
    compact = compact_verification(result, full_report)
    assert compact["architectureReport"] == {
        "tasks": {"total": 2}, "summary": {"errors": 1},
        "ruleCounts": {"passed": 2, "review_required": 1, "violation": 1},
        "openRules": {"violation": {"A": "Title A"}, "review_required": {"B": "Title B"}}}
    assert len(json.dumps(compact)) < 800
    assert json.loads((tmp_path / full_report).read_text(encoding="utf-8")) == result


def test_failed_build_keeps_the_end_of_the_output():
    compact = compact_verification({"status": "failed", "stdout": "start" + "x" * OUTPUT_TAIL + "the error", "stderr": "short"}, "r.json")
    assert compact["stdout"].endswith("the error") and "start" not in compact["stdout"]
    assert compact["stderr"] == "short"


def test_unreadable_checker_report_keeps_its_output():
    compact = compact_verification({"status": "failed", "message": "not JSON", "stdout": "Traceback", "stderr": ""}, "r.json")
    assert compact["stdout"] == "Traceback"


@pytest.mark.parametrize("language", CONTRACT_LANGUAGES)
def test_one_example_is_complete_and_the_others_can_be_read_by_id(language):
    every = find_examples(language, "Map", limit=5)
    short = select_examples(language, "Map", limit=5)
    assert short["examples"] == every["examples"][:1]
    assert [item["id"] for item in short["otherExamples"]] == [item["id"] for item in every["examples"][1:]]
    assert short["total"] == every["total"] and short["remaining"] == every["total"] - 1
    assert select_examples(language, example=short["otherExamples"][0]["id"])["examples"] == [every["examples"][1]]
    assert select_examples(language, "Map", limit=5, detail="full") == every


def test_coverage_stays_when_nothing_matched_and_an_unknown_id_is_an_error():
    assert select_examples("go")["coverage"]["operators"]
    assert select_examples("rust", "Input", "RabbitMQ")["coverage"]["connectors"]
    with pytest.raises(ValueError, match="otherExamples"):
        select_examples("go", example="absent")


def test_review_item_shows_the_verdicts_and_a_citation_that_resolves(tmp_path):
    (tmp_path / "graph.yaml").write_text("a: 1\n\n    shop:\n        type: Map\n", encoding="utf-8")
    item = {"rule": "R", "sources": [{"file": "graph.yaml", "first": 2, "last": 4}]}
    answer = review_queue.with_answer_format(tmp_path, {"item": item})["item"]["answerFormat"]
    assert set(answer["verdicts"]) == {"ok", "finding", "not_found", "blocked"}
    assert answer["subjectCitation"] == {"file": "graph.yaml", "line": 3, "fragment": "shop:"}
    assert review_queue.with_answer_format(tmp_path, {"item": None}) == {"item": None}
    missing = {"item": {"sources": [{"file": "absent", "first": 1, "last": 1}]}}
    assert "subjectCitation" not in review_queue.with_answer_format(tmp_path, missing)["item"]["answerFormat"]


def test_refused_answer_is_reported_as_text(tmp_path, monkeypatch):
    monkeypatch.setattr(review_queue, "run_bounded_process", lambda *args, **kwargs: subprocess.CompletedProcess(
        args, 2, '{"status": "failed", "error": "A finding needs a citation and a note"}', ""))
    with pytest.raises(BusinessTaskError) as raised:
        review_queue.run_review_command(tmp_path, "answer", {})
    assert str(raised.value) == "A finding needs a citation and a note"


def test_task_path_may_omit_the_spec_directory():
    assert task_path("orders/create/task-Create.md") == "spec/orders/create/task-Create.md"
    for unchanged in ("spec/orders/task1.md", "orders/golang//Create/map", "../task1.md", None):
        assert task_path(unchanged) == unchanged
