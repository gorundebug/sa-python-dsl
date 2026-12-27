from dataclasses import dataclass

from pyservicelib_gorundebug.dataquery.postgresqlsqlalchemy import (
    BeginTransaction,
    TransactionContext,
    TransactionOptions,
)
from pyservicelib_gorundebug.runtime.config.query import QueryEndpointConfig
from pyservicelib_gorundebug.runtime.context.context import Context
from pyservicelib_gorundebug.runtime.environment import ServiceEnvironment
from pyservicelib_gorundebug.runtime.transaction import TransactionOutcome
from transfer_worker.models.transfer_request import TransferRequest


class TransferTransaction:
    """Refuse a transfer with a non-positive amount before a transaction is opened."""

    async def begin_request(
        self, tc: TransactionContext, value: TransferRequest, options: TransactionOptions,
    ) -> BeginTransaction[None]:
        if value.amount <= 0:
            raise ValueError("the amount of a transfer must be positive")
        return BeginTransaction(None)

    async def end_request(
        self, tc: TransactionContext, outcome: TransactionOutcome, error: BaseException | None, state: None,
    ) -> None:
        """Nothing to record: the caller receives the same outcome."""


@dataclass
class TransferTransactionDependencies:
    pass


async def make_transfer_transaction(
    ctx: Context,
    config: QueryEndpointConfig,
    environment: ServiceEnvironment,
    dependencies: TransferTransactionDependencies | None,
) -> TransferTransaction:
    return TransferTransaction()
