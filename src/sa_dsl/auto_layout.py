"""Give nodes without coordinates readable positions in the exported graph.

Coordinates are presentation only. Whatever the author placed stays exactly
where it is; nodes without any coordinate are laid out left to right in the
order data flows, below everything already placed.
"""
from __future__ import annotations

from typing import TYPE_CHECKING, Iterable

if TYPE_CHECKING:
    from .model import Pipeline, Service, Stream

COLUMN_WIDTH = 260
ROW_HEIGHT = 160
PIPELINE_GAP = 120

Position = tuple[int, int]


def automatic_positions(services: Iterable[Service]) -> dict[int, Position]:
    """Positions by id(stream), only for streams that declare neither x nor y."""
    pipelines = [pipeline for service in services for pipeline in service.pipelines.values()]
    streams = [stream for pipeline in pipelines for stream in pipeline.streams.values()]
    placed = [stream for stream in streams if not _unplaced(stream)]
    if len(placed) == len(streams):
        return {}
    # Pipelines of all services share one canvas, so each starts below the last.
    top = 0
    if placed:
        top = int(max(stream.appearance.y or 0 for stream in placed)) + ROW_HEIGHT + PIPELINE_GAP
    positions: dict[int, Position] = {}
    for pipeline in pipelines:
        cells = _cells(pipeline)
        if not cells:
            continue
        for identity, (column, row) in cells.items():
            positions[identity] = (column * COLUMN_WIDTH, top + row * ROW_HEIGHT)
        top += (max(row for _, row in cells.values()) + 1) * ROW_HEIGHT + PIPELINE_GAP
    return positions


def _unplaced(stream: Stream) -> bool:
    return stream.appearance.x is None and stream.appearance.y is None


def _cells(pipeline: Pipeline) -> dict[int, tuple[int, int]]:
    streams = [stream for stream in pipeline.streams.values() if _unplaced(stream)]
    members = {id(stream) for stream in streams}
    parents = {id(stream): [item for item in _parents(stream) if id(item) in members] for stream in streams}
    columns = _columns(streams, parents)
    rows: dict[int, int] = {}
    for column in range(max(columns.values(), default=-1) + 1):
        entries = []
        for order, stream in enumerate(streams):
            if columns[id(stream)] == column:
                above = [rows[id(parent)] for parent in parents[id(stream)] if id(parent) in rows]
                entries.append((sum(above) / len(above) if above else 0, order, id(stream)))
        following = 0
        for wanted, _, identity in sorted(entries):
            rows[identity] = max(following, int(wanted))
            following = rows[identity] + 1
    return {identity: (columns[identity], rows[identity]) for identity in rows}


def _parents(stream: Stream) -> list[Stream]:
    # The source of an Input is the result returned to its caller, not its input.
    if stream.type == "Input":
        return []
    return ([stream.source] if stream.source is not None else []) + stream.sources


def _columns(streams: list[Stream], parents: dict[int, list[Stream]]) -> dict[int, int]:
    """Longest distance from a start node; an edge that closes a cycle is ignored."""
    columns: dict[int, int] = {}
    active: set[int] = set()
    for start in streams:
        stack = [(start, False)]
        while stack:
            stream, finished = stack.pop()
            identity = id(stream)
            if finished:
                active.discard(identity)
                columns[identity] = 1 + max(
                    (columns[id(parent)] for parent in parents[identity] if id(parent) in columns), default=-1)
            elif identity not in columns and identity not in active:
                active.add(identity)
                stack.append((stream, True))
                stack.extend((parent, False) for parent in parents[identity]
                             if id(parent) not in columns and id(parent) not in active)
    return columns
