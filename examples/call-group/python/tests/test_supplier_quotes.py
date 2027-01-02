"""Exercise the generated graph through its service-local SubStream handles."""
import asyncio
import sys

import pytest
from pyservicelib_gorundebug.runtime.common import SubStreamCollectorFunc
from pyservicelib_gorundebug.runtime.config.config import ConfigSettings
from pyservicelib_gorundebug.runtime.context.context import Context
from pyservicelib_gorundebug.runtime.serviceapp import ServiceAppLoader
from quote_worker.internal.app.service import Dependency, Service
from quote_worker.internal.config import Config


@pytest.mark.asyncio
async def test_supplier_quotes(monkeypatch):
    for flag in ("SERVICELIB_NOOP_LOGS", "SERVICELIB_NOOP_METRICS", "SERVICELIB_NOOP_TRACING"):
        monkeypatch.setenv(flag, "true")
    monkeypatch.setattr(sys, "argv", ["test", "--config", "config/config.yaml",
                                    "--values", "config/overrides.yaml"])
    context = Context()
    service = await ServiceAppLoader[Service, Config]().load("Quote Worker", Dependency(), ConfigSettings())
    try:
        await service.initialize_infrastructure(context)
        await service.build_runtime(context)
        await service.start_graph(context)
        await check_quotes(service)
    finally:
        await service.stop_service(context)
        await service.release(context)


async def check_quotes(service):
    async def verify(entry, value, expected):
        answers = []

        async def collect(result):
            answers.append(result)
            return True

        await asyncio.wait_for(entry.consume(value, SubStreamCollectorFunc(collect)), 5)
        assert answers == [expected]

    await verify(service.get_compare_prices_substream(), 100, 99)
    await verify(service.get_negotiate_prices_substream(), 100, 101)
    await verify(service.get_find_acceptable_price_substream(), 100, 99)
    await verify(service.get_find_acceptable_price_substream(), 1, 0)

    expanded = []
    references = [12, 4, 8]

    async def collect_reference(price):
        expanded.append(price)
        return len(expanded) == len(references)

    await asyncio.wait_for(service.get_expand_quote_references_substream().consume(
        references, SubStreamCollectorFunc(collect_reference)), 5)
    assert expanded == references
