from __future__ import annotations

import os
import glob
import json
import re
import shlex
import subprocess
import time
from collections import Counter
from pathlib import Path
from typing import Any, Callable, Mapping, Sequence

from .process_execution import MAX_CAPTURED_OUTPUT, run_bounded_process


VERIFICATIONS: Mapping[str, tuple[str, ...]] = {
    "build": ("make", "build"),
    "test": ("make", "test"),
    "lint": ("make", "lint"),
    "integration-test": ("make", "integration-test"),
    "merge-validate": ("make", "merge-validate"),
    "architecture-check": ("make", "architecture-check", "ARCHITECTURE_CHECK_ARGS=--format json --diagnostic-limit 20"),
}
DEFAULT_VERIFICATION_TIMEOUT_SECONDS = 15 * 60
MAX_VERIFICATION_OUTPUT = MAX_CAPTURED_OUTPUT
_TASK_TITLE = re.compile(r"^# Task(?: (\d+)/(\d+))?: `([^`]+)`$", re.MULTILINE)
_TABLE_ROW = re.compile(r"^\|\s*([^|]+?)\s*\|\s*`?([^|`]+?)`?\s*\|$", re.MULTILINE)
_TYPE_LINE = re.compile(r"^- (Input|Output|Key|Error|Emits into graph|Receives graph result): `([^`]+)`(?:.*?`([^`]+)`)?.*$", re.MULTILINE)
_RUN_COMMAND = re.compile(r"^- \[[ xX]\] Run `([^`]+)`", re.MULTILINE)
_COMPLETED = re.compile(
    r"^- \[x\] ([^\s]+/task(?:\d+|-[^\s/]+)\.md)[ \t]+[-\u2013\u2014][ \t]+"
    r"(.+?)[ \t]+[-\u2013\u2014][ \t]+(.+?)[ \t]+[-\u2013\u2014][ \t]+done(?:[ \t]+[^\r\n]*)?$",
    re.MULTILINE,
)


_CODE_SUFFIXES = {".go", ".py", ".ts", ".tsx", ".rs", ".cpp", ".cc", ".cxx", ".hpp", ".h", ".hh"}


class BusinessTaskError(ValueError):
    def __init__(self, code: str, message: str, path: str = "$.verification") -> None:
        super().__init__(message)
        self.code = code
        self.path = path


def inspect_business_tasks(workspace: Path) -> dict[str, Any]:
    spec = workspace / "spec"
    progress_path = spec / "progress.md"
    progress = progress_path.read_text(encoding="utf-8") if progress_path.is_file() else ""
    # Task numbers change when generation adds/removes sorted functions.
    # Progress belongs to the function in its owner/runtime, not its old slot.
    completed = set(_COMPLETED.findall(progress))
    tasks: list[dict[str, Any]] = []
    if spec.is_dir():
        for path in sorted(spec.rglob("task*.md")):
            task = _parse_task(workspace, path, completed)
            if task is not None:
                tasks.append(task)
    indexed = enrich_task_receipts(workspace, tasks)
    tasks.sort(key=lambda task: (task["owner"], task.get("pipeline", ""), task.get("index", 0), task["id"]))
    migrations = _migration_tasks(workspace)
    complete_count = sum(task["status"] == "complete" for task in tasks)
    summary = {"total": len(tasks), "complete": complete_count, "pending": len(tasks) - complete_count, "migrations": len(migrations)}
    if indexed:
        summary["recordedUnverified"] = sum(task["status"] == "recorded_unverified" for task in tasks)
        summary["orphaned"] = sum(task["status"] == "orphaned" for task in tasks)
    return {
        "schemaVersion": "1.0",
        "status": "success",
        "summary": summary,
        "tasks": tasks,
        "implementationOrderFiles": [
            path.relative_to(workspace).as_posix()
            for path in sorted(spec.rglob("implementation-order.md"), key=lambda path: (len(path.parts), path))
        ],
        "migrations": migrations,
        "verifications": available_verifications(workspace),
    }


_COMPACT_FIELDS = ("id", "name", "status", "owner", "pipeline", "kind", "language", "file", "implementationOrder",
                   "verificationState", "review", "openQuestions", "openRules", "findingRules", "openQuestionsUnavailable")


def compact_task(task: Mapping[str, Any]) -> dict[str, Any]:
    """Enough to choose a task; types, uses and descriptions stay in the full one."""
    result = {key: task[key] for key in _COMPACT_FIELDS if task.get(key) is not None}
    if "pipeline" not in result:
        pipelines = sorted({use["pipeline"] for use in task.get("uses") or () if use.get("pipeline")})
        if pipelines:
            result["pipelines"] = pipelines
    return result


def _function_path(path: str) -> str:
    """The path that a function has in common with its header and with the test beside it."""
    return str(Path(path).with_suffix("")).removesuffix("_test")


def tasks_for_file(workspace: Path, tasks: Sequence[Mapping[str, Any]], file: str) -> tuple[str, list[dict[str, Any]]]:
    """Tasks of an implementation, test, task or review file, with the review record of each."""
    root = workspace.resolve()
    path = (root / file).resolve()
    if not path.is_relative_to(root) or not path.is_file():
        raise BusinessTaskError("SA_TASK_INSPECTION_FAILED", f"file not found in the generated project: {file}", "$.file")
    relative = path.relative_to(root).as_posix()
    selected = []
    for task in tasks:
        document = Path(task["id"])
        review = document.with_name(document.name.replace("task-", "review-", 1)).as_posix()
        source = task.get("file")
        if relative in {source, task.get("testFile"), task["id"], review} or (
                source and path.suffix in _CODE_SUFFIXES and _function_path(relative) == _function_path(source)):
            selected.append({**task, "review": review} if (root / review).is_file() and review != task["id"] else dict(task))
    return relative, selected


def tasks_by_owner(tasks: Sequence[Mapping[str, Any]]) -> dict[str, dict[str, int]]:
    counts: dict[str, Counter[str]] = {}
    for task in tasks:
        counts.setdefault(task["owner"], Counter())[task["status"]] += 1
    return {owner: {"total": sum(statuses.values()), **statuses} for owner, statuses in sorted(counts.items())}


def available_verifications(workspace: Path) -> list[dict[str, Any]]:
    targets = _make_targets(workspace)
    result = []
    for identifier, command in VERIFICATIONS.items():
        target = command[1]
        if target in targets:
            result.append({"id": identifier, "argv": list(command)})
    return result


def _make_targets(workspace: Path) -> set[str]:
    """Discover literal targets in local Make includes without evaluating Make.

    This is capability discovery, not a Make interpreter. Conditional execution
    and arbitrary variables are deliberately left to an explicit verification.
    """
    root = workspace.resolve()
    initial = next((root / name for name in ("GNUmakefile", "makefile", "Makefile")
                    if (root / name).is_file()), None)
    if initial is None:
        return set()
    pending = [initial]
    visited: set[Path] = set()
    targets: set[str] = set()
    total = 0
    while pending and len(visited) < 64:
        path = pending.pop().resolve()
        if path in visited or not path.is_relative_to(root) or not path.is_file():
            continue
        visited.add(path)
        if total + path.stat().st_size > 4 * 1024 * 1024:
            continue
        content = path.read_text(encoding="utf-8", errors="replace")
        total += len(content.encode("utf-8"))
        content = re.sub(r"\\\r?\n", " ", content)
        for line in content.splitlines():
            if line.startswith("\t"):
                continue
            rule = re.match(r"^ *([^#:=]+):(?!=)", line)
            if rule:
                targets.update(name for name in rule.group(1).split() if name in VERIFICATIONS)
            include = re.match(r"^ *(?:-?include|sinclude)\s+(.+)$", line)
            if not include:
                continue
            expression = include.group(1).strip()
            wildcard = re.fullmatch(r"\$\(wildcard\s+([^()]+)\)", expression)
            if wildcard:
                expression = wildcard.group(1)
            try:
                names = shlex.split(expression, comments=True)
            except ValueError:
                continue
            for name in names:
                name = name.replace("$(CURDIR)", str(root)).replace("${CURDIR}", str(root))
                if "$" in name:
                    continue
                for match in glob.iglob(str(root / name)):
                    if len(pending) >= 64:
                        break
                    pending.append(Path(match))
    return targets


def run_verification(
    workspace: Path,
    verification: str,
    *,
    timeout_seconds: int = DEFAULT_VERIFICATION_TIMEOUT_SECONDS,
    tasks: Sequence[str] = (),
    runner: Callable[..., subprocess.CompletedProcess[str]] | None = None,
    monotonic: Callable[[], float] = time.monotonic,
) -> dict[str, Any]:
    command = VERIFICATIONS.get(verification)
    if command is None:
        raise BusinessTaskError(
            "SA_VERIFICATION_NOT_ALLOWED",
            f"verification must be one of: {', '.join(sorted(VERIFICATIONS))}",
        )
    available = {item["id"] for item in available_verifications(workspace)}
    if verification not in available:
        raise BusinessTaskError(
            "SA_VERIFICATION_UNAVAILABLE",
            f"workspace does not provide the {verification!r} generated Make target",
        )
    if tasks:
        if verification != "architecture-check":
            raise BusinessTaskError("SA_VERIFICATION_NOT_ALLOWED", "Task selection is only supported by architecture-check")
        known = {task["id"] for task in inspect_business_tasks(workspace)["tasks"] if task["status"] != "orphaned"}
        if any(task not in known or re.fullmatch(r"spec/[A-Za-z0-9._/-]+/task(?:[0-9]+|-[A-Za-z0-9._-]+)\.md", task) is None for task in tasks):
            raise BusinessTaskError("SA_VERIFICATION_NOT_ALLOWED", "Select known generated spec task paths")
        command = (*command[:2], "ARCHITECTURE_CHECK_ARGS=--format json --diagnostic-limit 20 --verify-task " + " ".join(tasks))
    environment = {
        key: os.environ[key]
        for key in ("HOME", "LANG", "LC_ALL", "PATH", "TMPDIR", "DEPENDENCY_PROXY_DIR")
        if key in os.environ
    }
    started = monotonic()
    try:
        completed = (runner or run_bounded_process)(
            list(command),
            cwd=workspace,
            env=environment,
            capture_output=True,
            text=True,
            timeout=timeout_seconds,
            check=False,
        )
    except subprocess.TimeoutExpired as error:
        raise BusinessTaskError(
            "SA_VERIFICATION_TIMEOUT",
            f"verification exceeded the {timeout_seconds}-second timeout",
        ) from error
    duration_ms = max(0, round((monotonic() - started) * 1000))
    result = {
        "schemaVersion": "1.0",
        "status": "success" if completed.returncode == 0 else "failed",
        "verification": verification,
        "argv": list(command),
        "exitCode": completed.returncode,
        "durationMs": duration_ms,
        "stdout": _bounded(completed.stdout),
        "stderr": _bounded(completed.stderr),
    }
    if verification == "architecture-check":
        try:
            report = json.loads(completed.stdout)
            if not isinstance(report, dict) or "ruleCatalogVersion" not in report:
                raise ValueError("Missing architecture rule status report")
            result["architectureReport"] = report
            if completed.returncode and _only_review_questions(report):
                result["status"] = "review_pending"
            result["stdout"] = ""
        except (ValueError, TypeError):
            result["status"] = "failed"
            result["message"] = "Architecture checker did not return a complete JSON rule report"
    return result


def task_path(task: str | None) -> str | None:
    """Accept a task file named from inside spec/, as implementation-order.md links it."""
    return f"spec/{task}" if task and task.endswith(".md") and not task.startswith(("spec/", "/", ".")) else task


def _only_review_questions(report: dict[str, Any]) -> bool:
    """Whether the checker verified the code and stopped only at open review questions.

    A truncated list could hide a real violation, so it never qualifies.
    """
    errors = [item for item in report.get("diagnostics", []) if item.get("severity") == "error"]
    return bool(errors) and not report.get("diagnosticsTruncated") and all(
        item.get("code") == "SA-TASK-002" and str(item.get("message", "")).startswith("Verification passed; ")
        for item in errors)


def enrich_task_receipts(workspace: Path, tasks: list[dict[str, Any]]) -> bool:
    """Expose logical owners and recorded evidence without claiming freshness."""
    index_path = workspace / "spec/tasks.generated.json"
    if not index_path.is_file():
        return False
    index = json.loads(index_path.read_text(encoding="utf-8"))
    receipts = {item["path"]: item for item in index.get("tasks", [])}
    totals_by_owner = Counter(item["owner"] for item in receipts.values())
    totals_by_pipeline = Counter((item["owner"], item.get("pipeline")) for item in receipts.values())
    evidence_path = workspace / "spec/verification.json"
    evidence = json.loads(evidence_path.read_text(encoding="utf-8")).get("tasks", {}) if evidence_path.is_file() else {}
    for task in tasks:
        receipt = receipts.get(task["id"])
        if receipt is None:
            task["status"] = "orphaned"
            continue
        if "pipeline" in receipt:
            task["pipeline"] = receipt["pipeline"]
            if "implementationOrder" in receipt:
                task["implementationOrder"] = receipt["implementationOrder"]
                task["index"] = receipt["implementationOrder"]
            task["totalForPipeline"] = totals_by_pipeline[(receipt["owner"], receipt["pipeline"])]
            task["totalForOwner"] = totals_by_owner[receipt["owner"]]
        if task["status"] == "complete":
            # Progress is a recorded claim. Only the architecture checker can
            # establish current source fingerprints and verification evidence.
            task["status"] = "recorded_unverified"
        task["taskId"] = receipt["id"]
        task["uses"] = receipt.get("uses") or []
        task["verificationState"] = "recorded_unverified" if receipt["id"] in evidence else "missing"
        task["verificationIds"] = sorted(set(task["verificationIds"]) | {"architecture-check"})
    return True


def _parse_task(
    workspace: Path,
    path: Path,
    completed: set[tuple[str, str, str]],
) -> dict[str, Any] | None:
    content = path.read_text(encoding="utf-8", errors="replace")
    title = _TASK_TITLE.search(content)
    if title is None:
        return None
    fields = {
        key.strip().lower().replace(" ", "_"): value.strip()
        for key, value in _TABLE_ROW.findall(content)
        if key.strip() not in {"Field", "-------"}
    }
    types = {
        kind.lower(): {"name": name, **({"file": file_path} if file_path else {})}
        for kind, name, file_path in _TYPE_LINE.findall(content)
    }
    relative = path.relative_to(workspace).as_posix()
    commands = _RUN_COMMAND.findall(content)
    verification_ids = sorted(
        {
            identifier
            for command in commands
            for identifier in [_verification_id(command)]
            if identifier is not None
        }
    )
    task_path = path.relative_to(workspace / "spec")
    owner = task_path.parts[0]
    identity = (task_path.as_posix(), title.group(3), fields.get("language"))
    recorded = identity in completed
    if not path.name.startswith("task-"):
        # Older numbered filenames can move when another function is inserted.
        recorded = any(Path(previous).parts[0] == owner and name == identity[1] and language == identity[2]
                       for previous, name, language in completed)
    task = {
        "id": relative,
        "name": title.group(3),
        "status": "complete" if recorded else "pending",
        "owner": owner,
        "language": fields.get("language"),
        "kind": fields.get("kind"),
        "file": fields.get("file"),
        "testFile": fields.get("test"),
        "types": types,
        "verificationIds": verification_ids,
    }
    # Numbered documents from older releases still carry their old metadata.
    # Named documents obtain ordering and totals exclusively from the index.
    if title.group(1) is not None:
        task["index"] = int(title.group(1))
        if path.name.startswith("task-"):
            task["totalForPipeline"] = int(title.group(2))
        else:
            task["totalForOwner"] = int(title.group(2))
    if path.name.startswith("task-") and len(task_path.parts) > 2:
        task["pipeline"] = task_path.parts[1]
    return task


def _verification_id(command: str) -> str | None:
    normalized = command.strip()
    if normalized == "make build":
        return "build"
    if normalized == "make test" or normalized == "cargo test --workspace --all-targets":
        return "test"
    if normalized in {"make lint", "./scripts/python/typecheck.generated.sh"}:
        return "lint"
    if normalized == "make integration-test":
        return "integration-test"
    if normalized == "make merge-validate":
        return "merge-validate"
    if normalized.endswith("/test.generated.sh"):
        return "test"
    return None


def _migration_tasks(workspace: Path) -> list[dict[str, Any]]:
    directory = workspace / ".servicegen" / "migrations"
    if not directory.is_dir():
        return []
    result = []
    for path in sorted(directory.glob("*.md")):
        content = path.read_text(encoding="utf-8", errors="replace")
        items = [line[6:] for line in content.splitlines() if line.startswith("- [ ] ")]
        result.append(
            {
                "id": path.relative_to(workspace).as_posix(),
                "status": "pending" if items else "complete",
                "items": items,
            }
        )
    return result


def _bounded(value: str) -> str:
    if len(value) <= MAX_VERIFICATION_OUTPUT:
        return value
    return value[:MAX_VERIFICATION_OUTPUT] + "\n... output truncated ...\n"
