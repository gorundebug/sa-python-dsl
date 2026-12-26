"""Point an authoring failure at the Python line and the DSL name that was meant.

Runs in the authoring worker. Everything here describes a failure that already
happened: it must never replace the original error or evaluate project code.
"""

from __future__ import annotations

import difflib
import inspect
import linecache
import re
import types
from pathlib import Path
from typing import Any, Iterable

from . import model
from .source_locations import SourceLocations

_UNEXPECTED = re.compile(r"^([\w.<>]+)\(\) got an unexpected keyword argument '(\w+)'")
_CALL_SHAPE = re.compile(r"^([\w.<>]+)\(\) (?:missing \d+ required|takes |got multiple values)")
_IMPORT_NAME = re.compile(r"^cannot import name '(\w+)' from '(sa_dsl(?:\.\w+)*)'")
_MAX_FRAMES = 5
_MAX_AVAILABLE = 80


def describe_exception(error: BaseException, workspace: Path) -> dict[str, Any]:
    """Return optional location, suggestion, signature and available fields."""
    details: dict[str, Any] = {}
    for part in (lambda: _location(error, workspace.resolve()), lambda: _repair(error)):
        try:
            details.update(part())
        except Exception:  # Advice must not mask the authoring error itself.
            continue
    return details


def _location(error: BaseException, root: Path) -> dict[str, Any]:
    positions = []
    if isinstance(error, SyntaxError) and error.filename and error.lineno:
        positions.append(_position(root, error.filename, error.lineno))
    trace = error.__traceback__
    frames = []
    while trace is not None:
        frames.append((trace.tb_frame.f_code.co_filename, trace.tb_lineno))
        trace = trace.tb_next
    positions += [_position(root, filename, line) for filename, line in reversed(frames)]
    found = []
    for position in positions:
        if position is not None and position not in found:
            found.append(position)
    if not found:
        return {}
    result: dict[str, Any] = {"location": found[0]}
    if len(found) > 1:
        # A shared factory reports its own line first; the call that passed the
        # wrong value is one of its callers.
        result["calledFrom"] = found[1:1 + _MAX_FRAMES]
    return result


def _position(root: Path, filename: str, line: int) -> dict[str, Any] | None:
    if filename.startswith("<"):
        return None
    path = Path(filename).resolve()
    if not path.is_relative_to(root) or path.is_relative_to(Path(__file__).resolve().parent):
        return None
    relative = path.relative_to(root)
    if any(part in {".venv", "venv", "site-packages"} for part in relative.parts):
        return None
    return {"file": relative.as_posix(), "line": line, "code": linecache.getline(str(path), line).strip()[:200]}


def _repair(error: BaseException) -> dict[str, Any]:
    message = str(error)
    if isinstance(error, AttributeError) and error.name and error.obj is not None:
        return _attribute(error.obj, error.name)
    if isinstance(error, ImportError):
        found = _IMPORT_NAME.match(message)
        return _import(found.group(1)) if found else {}
    if isinstance(error, NameError) and error.name:
        if error.name in _exports():
            return {"suggestion": f"Import it: from sa_dsl import {error.name}"}
        return {}
    if isinstance(error, TypeError):
        unexpected = _UNEXPECTED.match(message)
        shape = unexpected or _CALL_SHAPE.match(message)
        function = _dsl_callable(shape.group(1)) if shape else None
        if function is None:
            return {}
        result = {"signature": _signature(shape.group(1), function)}
        if unexpected:
            names = [name for name in inspect.signature(function).parameters if name != "self"]
            result.update(_closest(unexpected.group(2), names))
        return result
    return {}


def _attribute(owner: Any, name: str) -> dict[str, Any]:
    kind = owner if isinstance(owner, type) else type(owner)
    if isinstance(owner, types.ModuleType) or not kind.__module__.startswith("sa_dsl"):
        return {}
    names = [item for item in dir(owner) if not item.startswith("_")]
    result = _closest(name, names)
    if "suggestion" not in result:
        return {"available": names[:_MAX_AVAILABLE]}
    function = getattr(kind, result["closest"][0], None)
    if inspect.isfunction(function):
        result["signature"] = _signature(f"{kind.__name__}.{function.__name__}", function)
    return result


def _import(name: str) -> dict[str, Any]:
    result = _closest(name, _exports())
    unavailable = f"This sa_dsl version has no public {name}."
    guidance = "servicegen://authoring/object-index lists the current objects."
    suggestion = result.get("suggestion")
    return {**result, "suggestion": " ".join(filter(None, (unavailable, suggestion, guidance)))}


def _closest(name: str, names: Iterable[str]) -> dict[str, Any]:
    folded: dict[str, str] = {}
    for item in names:
        folded.setdefault(item.lower(), item)
    matches = [folded[item] for item in difflib.get_close_matches(name.lower(), folded, n=3, cutoff=0.65)]
    return {"suggestion": "Did you mean " + " or ".join(matches) + "?", "closest": matches} if matches else {}


def _exports() -> list[str]:
    import sa_dsl

    return list(sa_dsl.__all__)


def _dsl_callable(qualified: str) -> Any:
    owner_name, _, name = qualified.rpartition(".")
    if name == "__init__":
        name, owner_name = owner_name, ""
    if not owner_name:
        # Constructors report Function.__init__(); plain calls their own name.
        import sa_dsl

        found = getattr(sa_dsl, name, None) if name in _exports() else None
        return found if callable(found) else None
    owner = getattr(model, owner_name, None)
    found = inspect.getattr_static(owner, name, None) if isinstance(owner, type) else None
    return found if inspect.isfunction(found) else None


def _signature(qualified: str, function: Any) -> str:
    signature = inspect.signature(function)
    parameters = [item for item in signature.parameters.values() if item.name != "self"]
    text = str(signature.replace(parameters=parameters, return_annotation=inspect.Signature.empty))
    return qualified.removesuffix(".__init__") + text


def enrich_diagnostics(diagnostics: list[dict[str, Any]], project: Any, locations: SourceLocations | None) -> None:
    """Add the declaring Python line and a DSL-level repair to model diagnostics."""
    positions = None
    if locations is not None:
        try:
            positions = locations.document(project)
        except Exception:  # An invalid model may be too incomplete to index.
            positions = None
    for diagnostic in diagnostics:
        try:
            if positions is not None:
                position = _model_position(diagnostic["path"], project, positions)
                if position is not None:
                    diagnostic.update(_with_code(position, locations.root))
            suggestion = _model_suggestion(diagnostic)
            if suggestion:
                diagnostic["suggestion"] = suggestion
        except (KeyError, TypeError, AttributeError, ValueError, OSError):
            continue


def _with_code(position: dict[str, Any], root: Path) -> dict[str, Any]:
    found = [_position(root, str(root / item["file"]), item["line"]) for item in position.get("related") or (position,)]
    result = {"location": found[0]}
    return {**result, "calledFrom": found[1:1 + _MAX_FRAMES]} if len(found) > 1 else result


def _model_position(path: str, project: Any, positions: dict[str, Any]) -> dict[str, Any] | None:
    parts = path.split(".")
    if len(parts) < 5 or parts[:2] != ["$", "services"]:
        return None
    service = parts[2]
    if parts[3] == "pipelines" and len(parts) > 5:
        return positions["nodes"].get(service, {}).get(parts[5])
    if parts[3] == "links":
        link = project.services[service].links[parts[4]]
        return positions["links"].get(service, {}).get(link.source.key, {}).get(link.target.key)
    return None


def _model_suggestion(diagnostic: dict[str, Any]) -> str | None:
    """Repairs that follow from the reported condition alone, in DSL terms."""
    code, details, message = diagnostic["code"], diagnostic.get("details") or {}, diagnostic["message"]
    if code == "SG_SEMANTIC_INVALID_SOURCE_CARDINALITY":
        if message.startswith("non-split stream"):
            return ("Only Split and Case can feed several consumers. If every consumer needs each value, add "
                    "pipeline.split(name, source=this_stream) and connect the consumers to it. If each value takes "
                    "one route, use pipeline.case(...) with one pipeline.when(...) per route.")
        if message.startswith("Split stream") and details.get("minimum") == 2:
            return "Connect a second consumer, or remove the Split and connect its only consumer to the Split's source."
        if message.endswith("multiple error consumers"):
            return "Keep one Error stream for this node and branch after it with pipeline.split(...)."
    if code == "SG_SEMANTIC_UNKNOWN_REFERENCE" and details.get("reason") == "built-in-type":
        factory = str(details["reference"]).replace(" ", "_") + "_type"
        return (f'Declare a named type for its meaning, for example request_id = project.{factory}("RequestID", '
                "module=...), and pass that object instead of the DataType value.")
    if code == "SG_SEMANTIC_INVALID_IDENTIFIER" and details.get("reason") == "reserved-simple-type":
        return "Name the type after its meaning, for example RequestID; its data type may still be the built-in one."
    if code == "SG_SEMANTIC_MISSING_SOURCE":
        return "Pass source=producer when creating the stream, or connect it afterwards with producer >> stream."
    if code == "SG_SEMANTIC_TYPE_MISMATCH":
        if message.startswith("Case stream"):
            return "Put pipeline.when(name, source=case_stream) between the Case and this consumer."
        if message.startswith("When stream"):
            return "Connect the When to a stream created by pipeline.case(...)."
    return None
