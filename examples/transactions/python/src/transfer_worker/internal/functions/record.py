from dataclasses import dataclass

from pyservicelib_gorundebug.runtime.common import Collect, Stream, SubStream, SubStreamCollectorFunc
from pyservicelib_gorundebug.runtime.config.stream_types import ProcessStreamConfig
from pyservicelib_gorundebug.runtime.context.context import Context
from pyservicelib_gorundebug.runtime.environment import ServiceEnvironment
from transfer_worker.models.transfer_result import TransferResult


class Record:
    """Call Journal. The invocation carries the transaction, so Journal joins it."""

    def __init__(self, journal: SubStream[TransferResult, TransferResult]) -> None:
        self._journal = journal

    async def process(
        self, stream: Stream, value: TransferResult, out: Collect[TransferResult], err_out: Collect[Exception],
    ) -> None:
        entries: list[TransferResult] = []

        async def collect(result: TransferResult) -> bool:
            entries.append(result)
            return True

        await self._journal.consume(value, SubStreamCollectorFunc(collect))
        await out.out(entries[0])


@dataclass
class RecordDependencies:
    journal: SubStream[TransferResult, TransferResult]


async def make_record(
    ctx: Context,
    config: ProcessStreamConfig,
    environment: ServiceEnvironment,
    dependencies: RecordDependencies | None,
) -> Record:
    if dependencies is None:
        raise ValueError("Record requires journal")
    return Record(dependencies.journal)
