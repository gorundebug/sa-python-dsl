"""User-owned function implementation. The generator never overwrites this file."""

from dataclasses import dataclass
from typing import Any

from reconciliation_worker.models.confirmation_count_generated import ConfirmationCount
from reconciliation_worker.models.confirmation_reference_generated import ConfirmationReference

from pyservicelib_gorundebug.runtime.config.stream_types import MultiJoinStreamConfig
from pyservicelib_gorundebug.runtime.context.context import Context
from pyservicelib_gorundebug.runtime.environment import ServiceEnvironment
from pyservicelib_gorundebug.runtime.environment.log.log import Logger, err_field
from pyservicelib_gorundebug.runtime.common import Collect, Stream
class CountConfirmationTriple:
    """Emit three only when all three independent sources have arrived. Finish then; emit zero and finish on a storage error."""

    def __init__(self, logger: Logger) -> None:
        self._logger = logger

    async def multi_join(
        self,
        stream: Stream,
        key: ConfirmationReference,
        values: list[list[Any]],
        out: Collect[ConfirmationCount],
        error: Exception | None,
    ) -> bool:
        if error is not None:
            self._logger.error("confirmation storage failed", err_field(error))
            await out.out(0)
            return True
        if len(values) < 3 or not all(values[:3]):
            return False
        await out.out(3)
        return True


@dataclass
class CountConfirmationTripleDependencies:
    """Application-owned dependencies, populated by the registered maker.

    Declared fields are supplied only by application wiring: the generated
    default injects nothing and refuses to build this function instead.
    """


async def make_count_confirmation_triple(
    ctx: Context,
    config: MultiJoinStreamConfig,
    environment: ServiceEnvironment,
    dependencies: CountConfirmationTripleDependencies | None,
) -> CountConfirmationTriple:
    """Construct CountConfirmationTriple asynchronously while the graph is initialized."""
    del ctx, config, dependencies
    return CountConfirmationTriple(environment.log)
