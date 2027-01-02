"""User-owned function implementation. The generator never overwrites this file."""

from dataclasses import dataclass

from measurement_worker.models.measurement import Measurement

from pyservicelib_gorundebug.runtime.config.stream_types import MapStreamConfig
from pyservicelib_gorundebug.runtime.context.context import Context
from pyservicelib_gorundebug.runtime.environment import ServiceEnvironment
from pyservicelib_gorundebug.runtime.common import Collect, Stream
class CalibrateReading:
    """Increase a measurement by one, preserving correlation and count."""

    async def map(
        self,
        stream: Stream,
        value: Measurement,
        out: Collect[Measurement],
    ) -> None:
        await out.out(Measurement(value.id, value.count, value.index, value.value + 1))


@dataclass
class CalibrateReadingDependencies:
    """Application-owned dependencies, populated by the registered maker.

    Declared fields are supplied only by application wiring: the generated
    default injects nothing and refuses to build this function instead.
    """


async def make_calibrate_reading(
    ctx: Context,
    config: MapStreamConfig,
    environment: ServiceEnvironment,
    dependencies: CalibrateReadingDependencies | None,
) -> CalibrateReading:
    """Construct CalibrateReading asynchronously while the graph is initialized."""
    del ctx, config, environment, dependencies
    return CalibrateReading()
