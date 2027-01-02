"""User-owned function implementation. The generator never overwrites this file."""

from dataclasses import dataclass

from snapshot_worker.models.balance_snapshot import BalanceSnapshot

from pyservicelib_gorundebug.runtime.config.stream_types import MapStreamConfig
from pyservicelib_gorundebug.runtime.context.context import Context
from pyservicelib_gorundebug.runtime.environment import ServiceEnvironment
from pyservicelib_gorundebug.runtime.common import Collect, Stream
class SnapshotFailed:
    """Represent a failed SQL statement as a snapshot failure so the transaction caller can roll back."""

    async def map(
        self,
        stream: Stream,
        value: Exception,
        out: Collect[BalanceSnapshot],
    ) -> None:
        await out.out(BalanceSnapshot(failure=str(value)))


@dataclass
class SnapshotFailedDependencies:
    """Application-owned dependencies, populated by the registered maker.

    Declared fields are supplied only by application wiring: the generated
    default injects nothing and refuses to build this function instead.
    """


async def make_snapshot_failed(
    ctx: Context,
    config: MapStreamConfig,
    environment: ServiceEnvironment,
    dependencies: SnapshotFailedDependencies | None,
) -> SnapshotFailed:
    """Construct SnapshotFailed asynchronously while the graph is initialized."""
    del ctx, config, environment, dependencies
    return SnapshotFailed()
