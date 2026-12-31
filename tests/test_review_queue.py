import json
from types import SimpleNamespace

from sa_dsl import review_queue
from sa_dsl.architecture_guidance import ARCHITECTURE_RULES
from sa_dsl.change_gates import STEP_LEAVES
from sa_dsl.mcp_resources import RESOURCE_CATALOG


def test_review_catalogue_guidance_and_change_gates_resolve():
    rules = [rule for rule in ARCHITECTURE_RULES["rules"] if rule["verificationMode"] == "review"]
    assert len(rules) == 37
    for rule in rules:
        assert {"subject", "candidates", "evidence", "guidance"} <= rule.keys()
        category, topic = rule["guidance"].removeprefix("servicegen://").split("/")
        assert topic in RESOURCE_CATALOG[category]
        if rule["candidates"] == "none":
            assert rule["gate"].removeprefix("gate-") in STEP_LEAVES
        if isinstance(rule["candidates"], dict) and "code" in rule["candidates"]:
            assert set(rule["candidates"]["code"]) <= set(ARCHITECTURE_RULES["languages"])


def test_review_adapter_sends_payload_over_stdin(tmp_path, monkeypatch):
    captured = {}

    def runner(command, **kwargs):
        captured.update(command=command, **kwargs)
        return SimpleNamespace(returncode=0, stdout='{"verdict":"finding"}', stderr="")

    monkeypatch.setattr(review_queue, "run_bounded_process", runner)
    monkeypatch.setenv("DEPENDENCY_PROXY_DIR", "/cache")
    payload = {"subject": "stage", "rule": "SA-MAKER-003", "note": "literal $(touch anything) `quoted`"}
    assert review_queue.run_review_command(tmp_path, "answer", payload) == {"verdict": "finding"}
    assert captured["command"] == ["make", "architecture-check", "ARCHITECTURE_CHECK_ARGS=--review-answer - --format json"]
    assert json.loads(captured["input"]) == payload
    assert captured["cwd"] == tmp_path
    assert captured["env"]["DEPENDENCY_PROXY_DIR"] == "/cache"
