from dataclasses import dataclass

from pyservicelib_gorundebug.runtime.common import Collect, Stream
from pyservicelib_gorundebug.runtime.config.stream_types import ProcessStreamConfig
from pyservicelib_gorundebug.runtime.context.context import Context
from pyservicelib_gorundebug.runtime.environment import ServiceEnvironment
from pyservicelib_gorundebug.runtime.transaction import (
    Transaction,
    TransactionCollectorFunc,
    TransactionDecision,
    TransactionError,
)
from transfer_worker.models.transfer_request import TransferRequest
from transfer_worker.models.transfer_result import COMPLETED, FAILED, TransferResult


class RunTransfer:
    """Decide how the transaction ends and answer after it has ended."""

    def __init__(self, transfer: Transaction[TransferRequest, TransferResult]) -> None:
        self._transfer = transfer

    async def process(
        self, stream: Stream, value: TransferRequest, out: Collect[TransferResult], err_out: Collect[Exception],
    ) -> None:
        answer = TransferResult(FAILED)

        async def decide(result: TransferResult) -> TransactionDecision:
            nonlocal answer
            answer = result
            return TransactionDecision.COMMIT if result.kind == COMPLETED else TransactionDecision.ROLLBACK

        try:
            await self._transfer.consume(value, TransactionCollectorFunc(decide))
        except TransactionError as error:
            # A completed result is not an answer here: the commit did not happen
            # or is not confirmed.
            answer = TransferResult(FAILED, detail=str(error))
        answer.request_id = value.request_id
        await out.out(answer)


@dataclass
class RunTransferDependencies:
    transfer: Transaction[TransferRequest, TransferResult]


async def make_run_transfer(
    ctx: Context,
    config: ProcessStreamConfig,
    environment: ServiceEnvironment,
    dependencies: RunTransferDependencies | None,
) -> RunTransfer:
    if dependencies is None:
        raise ValueError("RunTransfer requires transfer")
    return RunTransfer(dependencies.transfer)
