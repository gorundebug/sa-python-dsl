"""Declared SubStream and Transaction calls: contradictions are errors, open questions are warnings.

A declaration says that a business function may call an entry; it does not prove
the call. Everything here looks only at what was declared, so a project without
declarations is never reported.
"""

from __future__ import annotations

from collections import defaultdict
from typing import TYPE_CHECKING, Any, Iterator

from .call_group_validation import validate_requests
from .model import Endpoint, Stream
from .transaction_validation import CALLABLE_TYPES, ENDPOINT_TYPES

if TYPE_CHECKING:
    from .validation import Validator

_POOLED = {"TaskPool", "PriorityTaskPool"}


def validate_calls(validator: Validator) -> None:
    """Report declarations that contradict the model."""
    from .validation import FUNCTION_TYPES, UNKNOWN_FIELD

    for stream in validator.streams.values():
        if stream.declared_requests:
            validate_requests(validator, stream, validator.stream_path(stream))
        if not stream.declared_calls:
            continue
        path = validator.stream_path(stream) + ".calls"
        if stream.type not in FUNCTION_TYPES:
            where = "declare them on its endpoint" if stream.type in ENDPOINT_TYPES else "it has no business function"
            validator.add(UNKNOWN_FIELD, "schema", f"calls does not apply to {stream.type}: {where}",
                          path, "stream", stream.name, transformationType=stream.type, field="calls")
        _targets(validator, stream, path, "stream", {stream.service.key})
    for endpoint in validator.endpoints.values():
        if endpoint.declared_calls:
            path = f"$.dataConnectors.{endpoint.connector.key}.endpoints.{endpoint.key}.calls"
            services = {user.service.key for user in validator.streams.values() if user.endpoint is endpoint}
            _targets(validator, endpoint, path, "endpoint", services)
    _workflow_operators(validator)
    _cycles(validator)


def _targets(validator: Validator, caller: Stream | Endpoint, path: str, kind: str, services: set[str]) -> None:
    from .validation import DUPLICATE, TYPE_MISMATCH, UNKNOWN_REFERENCE

    seen: set[str] = set()
    for index, entry in enumerate(caller.declared_calls):
        where = f"{path}[{index}]"
        if validator.streams.get(entry.key) is not entry:
            validator.add(UNKNOWN_REFERENCE, "semantic",
                          f"{kind} {caller.name!r} declares a call to {entry.name!r}, which is not part of this project",
                          where, kind, caller.name, referenceKind="stream", reference=entry.key)
            continue
        if entry.key in seen:
            validator.add(DUPLICATE, "semantic", f"{kind} {caller.name!r} declares the call to {entry.name!r} twice",
                          where, kind, caller.name, identity="calls", value=entry.key)
            continue
        seen.add(entry.key)
        if entry.type not in CALLABLE_TYPES:
            validator.add(TYPE_MISMATCH, "semantic",
                          f"{kind} {caller.name!r} may call only a SubStream or a Transaction, but {entry.name!r} is a {entry.type}",
                          where, kind, caller.name, expected=sorted(CALLABLE_TYPES), actual=entry.type, reference=entry.key)
        elif entry.service.key not in services:
            validator.add(UNKNOWN_REFERENCE, "semantic",
                          f"{kind} {caller.name!r} declares a call to {entry.name!r} from another service; "
                          f"a {entry.type} can be called only inside its own service",
                          where, kind, caller.name, referenceKind="stream", reference=entry.key,
                          reason="different-service")


def _entries(validator: Validator) -> Iterator[Stream]:
    return (stream for stream in validator.streams.values() if stream.type in CALLABLE_TYPES)


def _body(validator: Validator, entry: Stream) -> list[Stream]:
    """Nodes that run inside one invocation of the entry."""
    found: dict[str, Stream] = {}
    pending = list(validator.normal_consumers[entry.key])
    while pending:
        stream = pending.pop()
        if stream.type in CALLABLE_TYPES | {"Input"} or stream.key in found or stream.service is not entry.service:
            continue
        found[stream.key] = stream
        pending.extend(validator.normal_consumers[stream.key])
        pending.extend(validator.error_consumers[stream.key])
    return list(found.values())


def _called(stream: Stream) -> list[Stream]:
    """Entries of its own service that the function behind this node declares."""
    calls = list(stream.declared_calls)
    if stream.endpoint is not None:
        calls.extend(stream.endpoint.declared_calls)
    return [entry for entry in calls if entry.type in CALLABLE_TYPES and entry.service is stream.service]


def _workflow_operators(validator: Validator) -> None:
    """Workflow code must be deterministic, so only an Activity may open a transaction or run a CallGroup."""
    from .validation import UNSUPPORTED

    for start in validator.streams.values():
        if (start.type != "Input" or start.endpoint is None
                or start.endpoint.properties.get("temporalExecutionType") != "Workflow"):
            continue
        visited: set[str] = set()
        pending = [start]
        while pending:
            stream = pending.pop()
            if stream.key in visited or (stream.type == "Input" and stream is not start):
                continue
            visited.add(stream.key)
            if stream.type == "CallGroup":
                validator.add(UNSUPPORTED, "capability",
                              f"CallGroup {stream.name!r} cannot run in the Temporal Workflow {start.name!r}; "
                              "call it from an Activity",
                              validator.stream_path(stream), "stream", stream.name, feature="callGroup")
            for entry in _called(stream):
                if entry.type != "Transaction":
                    pending.append(entry)
                    continue
                validator.add(UNSUPPORTED, "capability",
                              f"Transaction {entry.name!r} cannot run in the Temporal Workflow {start.name!r}; "
                              "call it from an Activity",
                              validator.stream_path(stream), "stream", stream.name,
                              feature="transaction", reference=entry.key)
            pending.extend(validator.normal_consumers[stream.key])
            pending.extend(validator.error_consumers[stream.key])


def _cycles(validator: Validator) -> None:
    from .validation import INVALID_CYCLE

    # The endpoint function of a Transaction runs within its call.
    adjacency = {entry.key: list(dict.fromkeys(called.key for stream in [entry, *_body(validator, entry)]
                                               for called in _called(stream)))
                 for entry in _entries(validator)}
    done: set[str] = set()

    def visit(key: str, active: list[str]) -> list[str] | None:
        if key in active:
            return [*active[active.index(key):], key]
        if key in done:
            return None
        for following in adjacency.get(key, ()):
            cycle = visit(following, [*active, key])
            if cycle is not None:
                return cycle
        done.add(key)
        return None

    for key in adjacency:
        cycle = visit(key, [])
        if cycle is not None:
            entry = validator.streams[cycle[0]]
            names = " -> ".join(validator.streams[item].name for item in cycle)
            validator.add(INVALID_CYCLE, "semantic", f"declared calls form a cycle: {names}",
                          validator.stream_path(entry), "stream", entry.name, calls=cycle)
            return


def call_warnings(validator: Validator) -> list[dict[str, Any]]:
    """Report what a valid model leaves open. Never blocks validation or generation."""
    callers: dict[str, list[Stream]] = defaultdict(list)
    declaring: set[str] = set()
    for stream in validator.streams.values():
        for entry in _called(stream):
            callers[entry.key].append(stream)
            declaring.add(stream.service.key)
    result = []
    for entry in _entries(validator):
        if entry.service.key not in declaring:
            continue
        path = validator.stream_path(entry)
        if not callers[entry.key]:
            result.append(_warning(
                "SA_SUBSTREAM_WITHOUT_CALLER", path, entry,
                f"No node declares a call to {entry.type} {entry.name!r}, while other calls in service "
                f"{entry.service.name!r} are declared",
                f"If a business function calls it, declare that with caller.calls({entry.key}). "
                "If only code outside the graph calls it, leave the model as it is. Otherwise remove the entry.",
            ))
            continue
        used = {pool for stream in _body(validator, entry) for pool in _incoming_pools(validator, stream)}
        for caller in callers[entry.key]:
            for pool in sorted(_running_pools(validator, caller) & used):
                result.append(_warning(
                    "SA_SUBSTREAM_POOL_DEADLOCK", path, entry,
                    f"{caller.name!r} runs in pool {pool!r} and calls {entry.type} {entry.name!r}, whose body needs the same pool",
                    "When every worker of the pool waits for such a call, nothing can complete it. "
                    "Give the body or the caller another pool, or use an ordinary function call inside the body.",
                    caller=caller.key, pool=pool,
                ))
    return result


def _incoming_pools(validator: Validator, stream: Stream) -> set[str]:
    return {str(link.properties.get("poolName")) for link in stream.service.links.values()
            if link.target is stream and link.properties.get("callSemantics") in _POOLED}


def _running_pools(validator: Validator, stream: Stream) -> set[str]:
    """Pools whose worker executes this node: function calls stay on the caller's worker."""
    pools: set[str] = set()
    pending, seen = [stream], set()
    while pending:
        current = pending.pop()
        if current.key in seen or current.type in CALLABLE_TYPES | {"Input"}:
            continue
        seen.add(current.key)
        for source in [*([current.source] if current.source else []), *current.sources]:
            link = next((item for item in current.service.links.values()
                         if item.source is source and item.target is current), None)
            semantics = link.properties.get("callSemantics") if link is not None else None
            if semantics in (None, "", "Inherited"):
                semantics = current.service.properties.get("defaultCallSemantics") or "FunctionCall"
            if link is not None and semantics in _POOLED:
                pools.add(str(link.properties.get("poolName")))
            elif semantics == "FunctionCall":
                pending.append(source)
    return pools


def _warning(code: str, path: str, entry: Stream, message: str, remediation: str, **details: Any) -> dict[str, Any]:
    return {"code": code, "severity": "warning", "stage": "semantic", "path": path, "message": message,
            "remediation": remediation, "object_kind": "stream", "object_name": entry.name, "details": details}
