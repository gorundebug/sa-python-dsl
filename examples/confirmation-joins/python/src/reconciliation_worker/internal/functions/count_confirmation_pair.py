"""User-owned function implementation. The generator never overwrites this file."""

from dataclasses import dataclass

from reconciliation_worker.models.confirmation_count_generated import ConfirmationCount
from reconciliation_worker.models.confirmation_reference_generated import ConfirmationReference

from pyservicelib_gorundebug.runtime.config.stream_types import JoinStreamConfig
from pyservicelib_gorundebug.runtime.context.context import Context
from pyservicelib_gorundebug.runtime.environment import ServiceEnvironment
from pyservicelib_gorundebug.runtime.environment.log.log import Logger, err_field
from pyservicelib_gorundebug.runtime.common import Collect, Stream
class CountConfirmationPair:
    """Emit the number of sources present, including provisional results when the join mode invokes the function early. Finish only when both sources are present; emit zero and finish on a storage error."""

    def __init__(self, logger: Logger) -> None:
        self._logger = logger

    async def join(
        self,
        stream: Stream,
        key: ConfirmationReference,
        left_values: list[ConfirmationReference],
        right_values: list[ConfirmationReference],
        out: Collect[ConfirmationCount],
        error: Exception | None,
    ) -> bool:
        if error is not None:
            self._logger.error("confirmation storage failed", err_field(error))
            await out.out(0)
            return True
        count = int(bool(left_values)) + int(bool(right_values))
        await out.out(count)
        return count == 2


@dataclass
class CountConfirmationPairDependencies:
    """Application-owned dependencies, populated by the registered maker.

    Declared fields are supplied only by application wiring: the generated
    default injects nothing and refuses to build this function instead.
    """


async def make_count_confirmation_pair(
    ctx: Context,
    config: JoinStreamConfig,
    environment: ServiceEnvironment,
    dependencies: CountConfirmationPairDependencies | None,
) -> CountConfirmationPair:
    """Construct CountConfirmationPair asynchronously while the graph is initialized."""
    del ctx, config, dependencies
    return CountConfirmationPair(environment.log)
