from dataclasses import dataclass
from typing import Any

from sqlalchemy import text
from sqlalchemy.engine import CursorResult

from pyservicelib_gorundebug.dataquery import BeginRequest, StreamContext
from pyservicelib_gorundebug.dataquery.postgresqlsqlalchemy import Query
from pyservicelib_gorundebug.runtime.config.stream_types import StatementStreamConfig
from pyservicelib_gorundebug.runtime.context.context import Context
from pyservicelib_gorundebug.runtime.environment import ServiceEnvironment
from transfer_worker.models.transfer_result import TransferResult

type AppendEntryContext = StreamContext[TransferResult, TransferResult, Exception]


@dataclass
class AppendEntryState:
    entry: TransferResult | None = None


class AppendEntry:
    """Record a transfer. The primary key rejects a repeated request."""

    async def begin_request(self, sc: AppendEntryContext) -> BeginRequest[AppendEntryState]:
        return BeginRequest(AppendEntryState())

    async def build_query(self, sc: AppendEntryContext, state: AppendEntryState, value: TransferResult) -> Query:
        state.entry = value
        return Query(
            text("INSERT INTO journal (request_id, source_balance) VALUES (:request_id, :balance)"),
            {"request_id": value.request_id, "balance": value.balance},
        )

    async def handle_result(self, sc: AppendEntryContext, state: AppendEntryState, result: CursorResult[Any]) -> None:
        if state.entry is not None:
            await sc.collect(state.entry)

    async def end_request(self, sc: AppendEntryContext, error: BaseException | None, state: AppendEntryState | None) -> None:
        if isinstance(error, Exception):
            await sc.error_collect(error)


@dataclass
class AppendEntryDependencies:
    pass


async def make_append_entry(
    ctx: Context,
    config: StatementStreamConfig,
    environment: ServiceEnvironment,
    dependencies: AppendEntryDependencies | None,
) -> AppendEntry:
    return AppendEntry()
