"""User-owned function implementation. The generator never overwrites this file."""

from dataclasses import dataclass

from snapshot_worker.models.account_identifier_generated import AccountIdentifier

from pyservicelib_gorundebug.runtime.config.query import QueryEndpointConfig
from pyservicelib_gorundebug.runtime.context.context import Context
from pyservicelib_gorundebug.runtime.environment import ServiceEnvironment
from pyservicelib_gorundebug.dataquery.postgresqlsqlalchemy import BeginTransaction, TransactionContext, TransactionOptions
from pyservicelib_gorundebug.runtime.transaction import TransactionOutcome

class BeginSnapshotTransaction:
    """Reject an empty account identifier before opening a read-only transaction."""

    async def begin_request(self, tc: TransactionContext, value: AccountIdentifier, options: TransactionOptions) -> BeginTransaction[None]:
        # Runs before BEGIN. Set request_deadline for this call here and change
        # options when it needs another isolation level. An error starts nothing.
        if not value:
            raise ValueError("account identifier is required")
        return BeginTransaction(None)

    async def end_request(self, tc: TransactionContext, outcome: TransactionOutcome, error: BaseException | None, state: None) -> None:
        # Runs after COMMIT or ROLLBACK. The caller receives the same outcome from
        # consume, so record it here only when the endpoint itself needs it.
        del tc, outcome, error, state



@dataclass
class BeginSnapshotTransactionDependencies:
    """Application-owned dependencies, populated by the registered maker.

    Declared fields are supplied only by application wiring: the generated
    default injects nothing and refuses to build this function instead.
    """


async def make_begin_snapshot_transaction(
    ctx: Context,
    config: QueryEndpointConfig,
    environment: ServiceEnvironment,
    dependencies: BeginSnapshotTransactionDependencies | None,
) -> BeginSnapshotTransaction:
    """Construct BeginSnapshotTransaction asynchronously while the graph is initialized."""
    del ctx, config, environment, dependencies
    return BeginSnapshotTransaction()
