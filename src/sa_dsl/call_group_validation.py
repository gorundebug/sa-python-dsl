"""CallGroup: what only this node has.

Unknown, repeated and foreign calls are reported by call_validation, as for
every caller.
"""

from __future__ import annotations

import re
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .model import Stream
    from .validation import Validator

CALL_MODES = ("Parallel", "Sequential")
LANGUAGES = frozenset({"GoLang", "Python", "TypeScript", "Rust", "CppUserver", "CppCoro"})


def validate_call_group(validator: Validator, stream: Stream, path: str) -> None:
    from .validation import INVALID_IDENTIFIER, RANGE, REQUIRED, TYPE_MISMATCH, UNSUPPORTED

    def required(field: str, message: str) -> None:
        validator.add(REQUIRED, "schema", f"CallGroup {stream.name!r} requires {message}", f"{path}.{field}",
                      "stream", stream.name, field=field)

    if not stream.properties.get("valueType"):
        required("valueType", "an explicit result type")
    if stream.properties.get("callMode") not in CALL_MODES:
        validator.add(RANGE, "schema", f"callMode of a CallGroup must be one of {list(CALL_MODES)}",
                      path + ".callMode", "stream", stream.name, field="callMode")
    timeout = stream.properties.get("timeout")
    if timeout is None:
        required("timeout", "a timeout in milliseconds")
    elif isinstance(timeout, bool) or not isinstance(timeout, int) or not 1 <= timeout <= 9_223_372_036_854:
        validator.add(RANGE, "schema", "timeout of a CallGroup must be between 1 and 9223372036854 milliseconds",
                      path + ".timeout", "stream", stream.name, field="timeout", minimum=1, maximum=9_223_372_036_854)
    if not isinstance(stream.properties.get("stopEarly", False), (bool, type(None))):
        validator.add(TYPE_MISMATCH, "schema", "stopEarly of a CallGroup must be a boolean",
                      path + ".stopEarly", "stream", stream.name, field="stopEarly")
    if not stream.declared_calls:
        required("calls", "at least one SubStream: group.calls(entry)")
    names: dict[str, Stream] = {}
    for index, entry in enumerate(stream.declared_calls):
        where = f"{path}.calls[{index}]"
        if entry.type == "Transaction":
            validator.add(TYPE_MISMATCH, "semantic",
                          f"CallGroup {stream.name!r} may call only SubStreams, but {entry.name!r} is a Transaction: "
                          "its caller must decide to commit", where, "stream", stream.name,
                          expected="SubStream", actual=entry.type, reference=entry.key)
        member = "".join(part[0].upper() + part[1:] for part in re.split(r"[^A-Za-z0-9]+", entry.name) if part)
        if names.setdefault(member, entry) is not entry:
            validator.add(INVALID_IDENTIFIER, "semantic",
                          f"CallGroup {stream.name!r} calls {names[member].name!r} and {entry.name!r}, "
                          "which have the same generated name", where, "stream", stream.name, generatedName=member)
    language = stream.service.programming_language
    if language not in LANGUAGES:
        validator.add(UNSUPPORTED, "capability", f"CallGroup is not supported for {language}",
                      path + ".type", "stream", stream.name, feature="callGroup", language=language)


def validate_requests(validator: Validator, stream: Stream, path: str) -> None:
    from .validation import UNKNOWN_FIELD, UNKNOWN_REFERENCE

    if stream.type != "CallGroup":
        validator.add(UNKNOWN_FIELD, "schema", f"requests does not apply to {stream.type}", path + ".requests",
                      "stream", stream.name, transformationType=stream.type, field="requests")
        return
    calls = {entry.key for entry in stream.declared_calls}
    seen: set[str] = set()
    for index, entry in enumerate(stream.declared_requests):
        if entry.key not in calls or entry.key in seen:
            validator.add(UNKNOWN_REFERENCE, "semantic",
                          f"requests of the CallGroup {stream.name!r} must name each of its calls at most once",
                          f"{path}.requests[{index}]", "stream", stream.name,
                          referenceKind="stream", reference=entry.key)
        seen.add(entry.key)


def call_group_signature(validator: Validator, stream: Stream) -> str:
    """What the generated interface of the function depends on."""
    requests = {entry.key for entry in stream.declared_requests}
    return "@calls=" + str(stream.properties.get("callMode")) + "|stopEarly" * bool(stream.properties.get("stopEarly")) + "".join(
        f"|{entry.name}:{validator.output_wire_type(entry)}:{validator.output_wire_type(entry.source)}:{entry.key in requests}"
        for entry in stream.declared_calls)
