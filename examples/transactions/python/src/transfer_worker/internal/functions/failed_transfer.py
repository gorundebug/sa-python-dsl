from dataclasses import dataclass

from pyservicelib_gorundebug.runtime.common import Collect, Stream
from pyservicelib_gorundebug.runtime.config.stream_types import MapStreamConfig
from pyservicelib_gorundebug.runtime.context.context import Context
from pyservicelib_gorundebug.runtime.environment import ServiceEnvironment
from pyservicelib_gorundebug.runtime.transaction import TransactionError
from transfer_worker.models.transfer_result import FAILED, TransferResult


class FailedTransfer:
    """Bring an error to the result, where the caller decides."""

    async def map(self, stream: Stream, value: Exception, out: Collect[TransferResult]) -> None:
        # The text of SQLAlchemy contains the statement; its original error does not.
        detail = value.kind if isinstance(value, TransactionError) else str(getattr(value, "orig", None) or value)
        await out.out(TransferResult(FAILED, detail=detail))


@dataclass
class FailedTransferDependencies:
    pass


async def make_failed_transfer(
    ctx: Context,
    config: MapStreamConfig,
    environment: ServiceEnvironment,
    dependencies: FailedTransferDependencies | None,
) -> FailedTransfer:
    return FailedTransfer()
