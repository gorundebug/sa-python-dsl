"""Say what a merge means for the person, not only which files it touched."""
from __future__ import annotations

from collections import Counter
from pathlib import Path
from typing import Any, Mapping

import yaml

CONFIG_FILE = Path("config/config.yaml")
VALUES_FILE = Path("config/overrides.yaml")
# These actions are routine and dominate every report. Any other action, such as
# OVR or STALE, concerns files a person may have edited, so it is always listed.
ROUTINE_ACTIONS = frozenset({"ADD", "UPD", "SKP"})
SHORT_LIST = 10


def compact_merge(report: Mapping[str, Any], *, full_report: str) -> dict[str, Any]:
    """Counts for routine actions, paths for the rest, and where the whole list is."""
    by_action: dict[str, list[str]] = {}
    for item in report["files"]:
        by_action.setdefault(item["action"], []).append(item["path"])
    paths, counted = {}, {}
    for action, files in by_action.items():
        if action in ROUTINE_ACTIONS and len(files) > SHORT_LIST:
            counted[action] = dict(sorted(Counter(_group(path) for path in files).items()))
        else:
            paths[action] = files
    return {
        **{key: value for key, value in report.items() if key != "files"},
        "detail": "summary", "paths": paths, "countsByDirectory": counted,
        "omittedPaths": sum(sum(groups.values()) for groups in counted.values()),
        "fullReport": full_report,
        "legend": "ADD new, UPD generated file refreshed, OVR overwritten, SKP your file kept, STALE no longer generated",
    }


def implementation_steps(report: Mapping[str, Any]) -> list[str]:
    """What to do after a merge: generated functions are stubs until their tasks are completed."""
    added = [item["path"] for item in report["files"]
             if item["action"] == "ADD" and item["path"].startswith("spec/") and Path(item["path"]).name.startswith("task-")]
    if not added:
        return []
    subject = "1 new function has a task" if len(added) == 1 else f"{len(added)} new functions have tasks"
    return [
        f"{subject} in spec/. The generated code compiles, but the functions are not implemented.",
        "Call next_task: it returns one task with its description and checklist. Implement that function with its tests, "
        "complete the task, then call next_task again until none remain. architecture-check rejects a written "
        "function whose task is not completed.",
    ]


def _group(path: str) -> str:
    return path.split("/", 1)[0] + "/" if "/" in path else "./"


def compare_configuration_values(
    incoming: Path, destination: Path, report: Mapping[str, Any],
) -> list[dict[str, Any]]:
    """Settings whose value in the preserved file is missing or is not the model's.

    The merge replaces config.yaml and keeps overrides.yaml, because the values
    belong to the project. A new configurable setting therefore reaches the first
    file only, and the service receives the placeholder text instead of a value.
    For the same reason a value changed in the model does not reach the service.
    The preserved value is not reported: it can be a secret.
    """
    actions = {item["path"]: item["action"] for item in report["files"]}
    gaps = []
    for generated in sorted(incoming.rglob(CONFIG_FILE.as_posix())):
        relative = generated.relative_to(incoming)
        values = relative.parent / VALUES_FILE.name
        kept_config = actions.get(relative.as_posix()) == "SKP"
        config = _mapping(destination / relative if kept_config else generated)
        suggested = _mapping(incoming / values)
        own_values = destination / values
        current = _mapping(own_values) if own_values.is_file() else suggested
        if config is None or current is None:
            continue
        missing, different = [], []
        for path, placeholder in _placeholders(config):
            entry = {"path": ".".join(path), "placeholder": placeholder}
            in_model = suggested is not None and _has(suggested, path)
            if in_model:
                entry["modelValue"] = _get(suggested, path)
            if not _has(current, path):
                missing.append(entry)
            elif in_model and _get(current, path) != entry["modelValue"]:
                different.append(entry)
        if missing or different:
            gaps.append({"valuesFile": values.as_posix(), "configFile": relative.as_posix(),
                         "missing": missing, "different": different})
    return gaps


def configuration_diagnostics(gaps: list[dict[str, Any]]) -> list[dict[str, Any]]:
    missing = [{
        "code": "SA_CONFIG_VALUES_MISSING", "severity": "warning", "path": "$.configurationValues",
        "file": gap["valuesFile"],
        "message": f"{gap['valuesFile']} has no value for " + ", ".join(item["path"] for item in gap["missing"]),
        "remediation": (
            f"Add these keys to {gap['valuesFile']} after applying and before starting the service. The merge keeps "
            "this file because its values are yours; without them the service reads the placeholder text and usually "
            "fails to start. modelValue is the value from the model."),
    } for gap in gaps if gap["missing"]]
    different = [{
        "code": "SA_CONFIG_VALUES_DIFFER", "severity": "warning", "path": "$.configurationValues",
        "file": gap["valuesFile"],
        "message": f"{gap['valuesFile']} does not have the model's value for "
                   + ", ".join(item["path"] for item in gap["different"]),
        "remediation": (
            f"The service uses {gap['valuesFile']}, not the model, and the merge keeps this file. If you changed one of "
            "these settings in the model, set it to modelValue here too. Leave a value that was set on purpose for this "
            "environment."),
    } for gap in gaps if gap["different"]]
    return [*missing, *different]


def _mapping(path: Path) -> dict[str, Any] | None:
    """The document, or None when it cannot be compared; the merge itself stands."""
    try:
        document = yaml.safe_load(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, yaml.YAMLError):
        return None
    return {} if document is None else document if isinstance(document, dict) else None


def _placeholders(value: Any, path: tuple[str, ...] = ()) -> list[tuple[tuple[str, ...], str]]:
    if isinstance(value, dict):
        return [found for key, item in value.items() for found in _placeholders(item, (*path, str(key)))]
    if isinstance(value, str) and value.startswith("$") and value[1:].isidentifier():
        return [(path, value)]
    return []


def _get(document: dict[str, Any], path: tuple[str, ...]) -> Any:
    value: Any = document
    for key in path:
        if not isinstance(value, dict) or key not in value:
            raise KeyError(key)
        value = value[key]
    return value


def _has(document: dict[str, Any], path: tuple[str, ...]) -> bool:
    try:
        _get(document, path)
    except KeyError:
        return False
    return True
