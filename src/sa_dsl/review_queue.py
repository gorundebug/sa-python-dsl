"""MCP adapter for the generated checker; the checker owns the review state."""
from __future__ import annotations

import json
import os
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


def run_review_command(workspace: Path, action: str, payload: dict[str, Any]) -> dict[str, Any]:
    arguments = {
        "next": "--review-next --review-filter-stdin --format json",
        "summary": "--review-summary --review-filter-stdin --format json",
        "answer": "--review-answer - --format json",
    }
    environment = {key: os.environ[key] for key in ("HOME", "LANG", "LC_ALL", "PATH", "TMPDIR") if key in os.environ}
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
