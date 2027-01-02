"""Say what a verification found; the complete output stays in a file."""
from __future__ import annotations

import json
from collections import Counter
from pathlib import Path
from typing import Any

REPORTS_RELATIVE_PATH = ".service-architect/build/verification"
OUTPUT_TAIL = 6_000
SETTLED_RULES = frozenset({"passed", "not_applicable", "gated"})


def store_verification(workspace: Path, verification: str, result: dict[str, Any]) -> str | None:
    """Write the complete result next to the other build output, or return None."""
    path = workspace / REPORTS_RELATIVE_PATH / f"{verification}.json"
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(result, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    except OSError:
        return None
    return path.relative_to(workspace).as_posix()


def compact_verification(result: dict[str, Any], full_report: str) -> dict[str, Any]:
    """Keep what needs an action: the rules that are not settled and the end of the output.

    Diagnostics are not repeated here, because the tool returns them next to the result.
    """
    compact = {key: value for key, value in result.items() if key not in {"stdout", "stderr", "architectureReport", "argv"}}
    report = result.get("architectureReport")
    if report is not None:
        rules = report.get("rules", [])
        open_rules: dict[str, dict[str, str]] = {}
        for rule in rules:
            if rule["status"] not in SETTLED_RULES:
                open_rules.setdefault(rule["status"], {})[rule["code"]] = rule.get("title", "")
        compact["architectureReport"] = {
            **{key: value for key, value in report.items() if key not in {"rules", "diagnostics"}},
            "ruleCounts": dict(sorted(Counter(rule["status"] for rule in rules).items())),
            "openRules": open_rules,
        }
    if report is None or "message" in result:
        for stream in ("stdout", "stderr"):
            text = result.get(stream, "")
            # A failed build or test explains itself at the end of its output.
            compact[stream] = text if len(text) <= OUTPUT_TAIL else "... beginning omitted ...\n" + text[-OUTPUT_TAIL:]
    return {**compact, "detail": "summary", "fullReport": full_report,
            "more": "Search fullReport only if this answer is not enough; the verification does not have to run again."}
