"""User-owned function implementation. The generator never overwrites this file."""

from dataclasses import dataclass

from reconciliation_worker.models.confirmation_reference_generated import ConfirmationReference

from pyservicelib_gorundebug.runtime.config.stream_types import KeyByStreamConfig
from pyservicelib_gorundebug.runtime.context.context import Context
from pyservicelib_gorundebug.runtime.environment import ServiceEnvironment
from pyservicelib_gorundebug.runtime.datastruct import KeyValue
from pyservicelib_gorundebug.runtime.common import Collect, Stream
class CorrelateConfirmation:
    """Use the unique reconciliation reference as the key; preserve the confirmation value."""

    async def key_by(
        self,
        stream: Stream,
        value: ConfirmationReference,
        out: Collect[KeyValue[ConfirmationReference, ConfirmationReference]],
    ) -> None:
        await out.out(KeyValue(value, value))


@dataclass
class CorrelateConfirmationDependencies:
    """Application-owned dependencies, populated by the registered maker.

    Declared fields are supplied only by application wiring: the generated
    default injects nothing and refuses to build this function instead.
    """


async def make_correlate_confirmation(
    ctx: Context,
    config: KeyByStreamConfig,
    environment: ServiceEnvironment,
    dependencies: CorrelateConfirmationDependencies | None,
) -> CorrelateConfirmation:
    """Construct CorrelateConfirmation asynchronously while the graph is initialized."""
    del ctx, config, environment, dependencies
    return CorrelateConfirmation()
