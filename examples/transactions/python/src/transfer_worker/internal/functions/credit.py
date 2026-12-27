from dataclasses import dataclass
from typing import Any

from sqlalchemy import text
from sqlalchemy.engine import Row

from pyservicelib_gorundebug.dataquery import BeginRequest, StreamContext
from pyservicelib_gorundebug.dataquery.postgresqlsqlalchemy import Query
from pyservicelib_gorundebug.runtime.config.stream_types import StatementStreamConfig
from pyservicelib_gorundebug.runtime.context.context import Context
from pyservicelib_gorundebug.runtime.environment import ServiceEnvironment
from transfer_worker.models.transfer_request import TransferRequest
from transfer_worker.models.transfer_result import COMPLETED, TransferResult

type CreditContext = StreamContext[TransferRequest, TransferResult, Exception]


class UnknownDestinationError(Exception):
    """Leaves the debit to be rolled back by the caller."""


@dataclass
class CreditState:
    request_id: str = ""
    found: bool = False


class Credit:
    """Add the amount and read the balance of the source account."""

    async def begin_request(self, sc: CreditContext) -> BeginRequest[CreditState]:
        return BeginRequest(CreditState())

    async def build_query(self, sc: CreditContext, state: CreditState, value: TransferRequest) -> Query:
        state.request_id = value.request_id
        return Query(
            text(
                "WITH credited AS (UPDATE accounts SET balance = balance + :amount WHERE id = :destination RETURNING id) "
                "SELECT source.balance FROM credited, accounts AS source WHERE source.id = :source"
            ),
            {"amount": value.amount, "destination": value.destination, "source": value.source},
        )

    async def handle_row(self, sc: CreditContext, state: CreditState, row: Row[Any]) -> None:
        state.found = True
        await sc.collect(TransferResult(COMPLETED, state.request_id, row[0]))

    async def end_request(self, sc: CreditContext, error: BaseException | None, state: CreditState | None) -> None:
        if error is None and state is not None and not state.found:
            error = UnknownDestinationError("the destination account does not exist")
        if isinstance(error, Exception):
            await sc.error_collect(error)


@dataclass
class CreditDependencies:
    pass


async def make_credit(
    ctx: Context,
    config: StatementStreamConfig,
    environment: ServiceEnvironment,
    dependencies: CreditDependencies | None,
) -> Credit:
    return Credit()
