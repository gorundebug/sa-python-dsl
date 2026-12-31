"""MCP adapter for the generated checker; the checker owns the review state."""
from __future__ import annotations

import json
import os
import re
import subprocess
from pathlib import Path
from typing import Any

from typing_extensions import TypedDict

from .business_tasks import BusinessTaskError, DEFAULT_VERIFICATION_TIMEOUT_SECONDS
from .process_execution import run_bounded_process


class ReviewCitation(TypedDict):
    file: str
    line: int
    fragment: str


def run_review_command(workspace: Path, action: str, payload: dict[str, Any], *, file: str = "", owner: str | None = None) -> dict[str, Any]:
    arguments = {
        "next": "--review-next --review-filter-stdin --format json",
        "summary": "--review-summary --review-filter-stdin --format json",
        "answer": "--review-answer - --format json",
        "next-task": "--next-task --format json" + (f" --owner {owner}" if owner else ""),
        "file": f"--task-file {file} --format json",
    }
    environment = {key: os.environ[key] for key in ("HOME", "LANG", "LC_ALL", "PATH", "TMPDIR", "DEPENDENCY_PROXY_DIR") if key in os.environ}
    try:
        completed = run_bounded_process(
            ["make", "architecture-check", f"ARCHITECTURE_CHECK_ARGS={arguments[action]}"],
            cwd=workspace, env=environment, capture_output=True, text=True,
            timeout=DEFAULT_VERIFICATION_TIMEOUT_SECONDS, check=False,
            input=json.dumps(payload, ensure_ascii=False),
        )
    except subprocess.TimeoutExpired as error:
        raise BusinessTaskError("SA_REVIEW_TIMEOUT", "The generated review checker timed out") from error
    if completed.returncode:
        raise BusinessTaskError("SA_REVIEW_FAILED", completed.stdout.strip() or completed.stderr.strip())
    try:
        result = json.loads(completed.stdout)
        if not isinstance(result, dict):
            raise ValueError("Review checker did not return a JSON object")
        return result
    except ValueError as error:
        raise BusinessTaskError("SA_REVIEW_FAILED", "The generated checker did not produce a review response") from error


def inspect_next_task(workspace: Path, owner: str | None) -> dict[str, Any]:
    if owner is not None and re.fullmatch(r"[A-Za-z0-9._-]+", owner) is None:
        raise BusinessTaskError("SA_TASK_INSPECTION_FAILED", "owner must be a service directory", "$.owner")
    try:
        return run_review_command(workspace, "next-task", {}, owner=owner)
    except BusinessTaskError as error:
        if "unrecognized arguments" in str(error):
            raise BusinessTaskError(
                "SA_TASK_INSPECTION_FAILED", "This project was generated before it could select the next task. Follow "
                "spec/implementation-order.md, or generate the project again.", "$.project_path") from error
        raise


def add_open_questions(workspace: Path, file: str, tasks: list[dict[str, Any]]) -> None:
    """Add the open review questions of a file's tasks, or why they are unknown."""
    try:
        if re.fullmatch(r"[A-Za-z0-9._/-]+", file) is None:
            raise BusinessTaskError("SA_REVIEW_FAILED", "The file name has characters that the checker does not accept")
        response = run_review_command(workspace, "file", {}, file=file)
        found = {item["path"]: item for item in response["tasks"]}
    except (BusinessTaskError, OSError, KeyError) as error:
        reason = str(error)
        if "unrecognized arguments" in reason:
            reason = "The checker of this project was generated before it could look up a file"
        for task in tasks:
            task["openQuestionsUnavailable"] = f"{reason}. Use next_review_item with this task."
        return
    for task in tasks:
        item = found.get(task["id"])
        if item is None:
            task["openQuestionsUnavailable"] = "The task is not in spec/tasks.generated.json"
            continue
        task["openQuestions"] = item["openQuestions"]
        task.update({key: item[key] for key in ("openRules", "findingRules") if item[key]})


def compact_review_summary(response: dict[str, Any]) -> dict[str, Any]:
    """Group statuses and retain every per-rule count without duplicating IDs."""
    if "rules" not in response:
        return response
    columns = ["ok", "finding", "not_found", "blocked", "stale", "unanswered"]
    result: dict[str, Any] = {"countColumns": columns}
    for code, item in response["rules"].items():
        status = item["status"]
        if item["total"]:
            if status == "passed":
                result.setdefault(status, {})[code] = item["total"]
            else:
                result.setdefault(status, {})[code] = [item["counts"].get(column, 0) for column in columns]
        else:
            result.setdefault(status, []).append(code)
    return result
