from dataclasses import dataclass
from typing import Any

from sqlalchemy import text
from sqlalchemy.engine import CursorResult

from pyservicelib_gorundebug.dataquery import BeginRequest, StreamContext
from pyservicelib_gorundebug.dataquery.postgresqlsqlalchemy import Query
from pyservicelib_gorundebug.runtime.config.stream_types import StatementStreamConfig
from pyservicelib_gorundebug.runtime.context.context import Context
from pyservicelib_gorundebug.runtime.environment import ServiceEnvironment
from transfer_worker.models.transfer_request import TransferRequest

type DebitContext = StreamContext[TransferRequest, TransferRequest, Exception]


class InsufficientFundsError(Exception):
    """Also covers an unknown source account."""


@dataclass
class DebitState:
    request: TransferRequest | None = None


class Debit:
    """Subtract the amount when the balance allows it."""

    async def begin_request(self, sc: DebitContext) -> BeginRequest[DebitState]:
        return BeginRequest(DebitState())

    async def build_query(self, sc: DebitContext, state: DebitState, value: TransferRequest) -> Query:
        state.request = value
        return Query(
            text("UPDATE accounts SET balance = balance - :amount WHERE id = :source AND balance >= :amount"),
            {"amount": value.amount, "source": value.source},
        )

    async def handle_result(self, sc: DebitContext, state: DebitState, result: CursorResult[Any]) -> None:
        # A value collected here reaches Credit after Debit has freed the connection.
        if result.rowcount == 0 or state.request is None:
            raise InsufficientFundsError("the source account has insufficient funds")
        await sc.collect(state.request)

    async def end_request(self, sc: DebitContext, error: BaseException | None, state: DebitState | None) -> None:
        if isinstance(error, Exception):
            await sc.error_collect(error)


@dataclass
class DebitDependencies:
    pass


async def make_debit(
    ctx: Context,
    config: StatementStreamConfig,
    environment: ServiceEnvironment,
    dependencies: DebitDependencies | None,
) -> Debit:
    return Debit()
