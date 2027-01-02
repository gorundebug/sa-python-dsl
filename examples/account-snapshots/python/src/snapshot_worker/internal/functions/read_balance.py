"""User-owned function implementation. The generator never overwrites this file."""

from dataclasses import dataclass
from typing import Any

from snapshot_worker.models.account_identifier_generated import AccountIdentifier
from snapshot_worker.models.balance_snapshot import BalanceSnapshot
from sqlalchemy import text
from sqlalchemy.engine import Row

from pyservicelib_gorundebug.runtime.config.stream_types import StatementStreamConfig
from pyservicelib_gorundebug.runtime.context.context import Context
from pyservicelib_gorundebug.runtime.environment import ServiceEnvironment
from pyservicelib_gorundebug.dataquery import BeginRequest, StreamContext
from pyservicelib_gorundebug.dataquery.postgresqlsqlalchemy import Query

class ReadBalance:
    """Read the requested account's balance and the actual PostgreSQL transaction isolation and read-only state. Return a result even when the account does not exist."""
    # One operation on the connection of the enclosing Transaction. A failed one
    # does not end the call: send its error to the error output and let the graph
    # bring the caller to a decision.

    async def begin_request(self, sc: StreamContext[AccountIdentifier, BalanceSnapshot, Exception]) -> BeginRequest[None]:
        return BeginRequest(None)

    async def build_query(self, sc: StreamContext[AccountIdentifier, BalanceSnapshot, Exception], state: None, value: AccountIdentifier) -> Query:
        return Query(text("SELECT requested.id AS account_id, account.id IS NOT NULL AS found, COALESCE(account.balance, 0) AS balance, current_setting('transaction_isolation') AS isolation, current_setting('transaction_read_only') = 'on' AS read_only FROM (SELECT CAST(:account_id AS text) AS id) requested LEFT JOIN accounts account ON account.id = requested.id"), {"account_id": value})

    async def handle_row(self, sc: StreamContext[AccountIdentifier, BalanceSnapshot, Exception], state: None, row: Row[Any]) -> None:
        await sc.collect(BalanceSnapshot(row[0], row[1], row[2], row[3], row[4]))

    async def end_request(self, sc: StreamContext[AccountIdentifier, BalanceSnapshot, Exception], error: BaseException | None, state: None) -> None:
        # Optionally emit application completion using sc.collect.
        if error is not None:
            await sc.error_collect(error)




@dataclass
class ReadBalanceDependencies:
    """Application-owned dependencies, populated by the registered maker.

    Declared fields are supplied only by application wiring: the generated
    default injects nothing and refuses to build this function instead.
    """


async def make_read_balance(
    ctx: Context,
    config: StatementStreamConfig,
    environment: ServiceEnvironment,
    dependencies: ReadBalanceDependencies | None,
) -> ReadBalance:
    """Construct ReadBalance asynchronously while the graph is initialized."""
    del ctx, config, environment, dependencies
    return ReadBalance()
