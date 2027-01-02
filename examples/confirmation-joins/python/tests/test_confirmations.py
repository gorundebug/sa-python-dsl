"""Exercise the seven generated reconciliation paths with real storage."""
import asyncio
import os
import sys
from uuid import uuid4

import pytest
from pyservicelib_gorundebug.runtime.common import SubStreamCollectorFunc
from pyservicelib_gorundebug.runtime.config.config import ConfigSettings
from pyservicelib_gorundebug.runtime.context.context import Context
from pyservicelib_gorundebug.runtime.serviceapp import ServiceAppLoader
from reconciliation_worker.internal.app.service import Dependency, Service
from reconciliation_worker.internal.config import Config


@pytest.mark.asyncio
async def test_confirmations(monkeypatch):
    if os.getenv("SA_CONFIRMATION_LIVE") != "1":
        pytest.skip("requires the example Aerospike service; run run-live.sh")
    for flag in ("SERVICELIB_NOOP_LOGS", "SERVICELIB_NOOP_METRICS", "SERVICELIB_NOOP_TRACING"):
        monkeypatch.setenv(flag, "true")
    monkeypatch.setattr(sys, "argv", ["test", "--config", "config/config.yaml",
                                    "--values", "config/overrides.yaml"])
    context = Context()
    service = await ServiceAppLoader[Service, Config]().load(
        "Reconciliation Worker", Dependency(), ConfigSettings())
    try:
        await service.initialize_infrastructure(context)
        await service.build_runtime(context)
        await service.start_graph(context)
        for entry, expected in (
            (service.get_both_confirmations_substream(), [2]),
            (service.get_order_first_substream(), [1, 2]),
            (service.get_payment_first_substream(), [1, 2]),
            (service.get_any_confirmation_substream(), [1, 2]),
            (service.get_all_confirmations_substream(), [3]),
            (service.get_disk_confirmations_substream(), [3]),
            (service.get_remote_confirmations_substream(), [3]),
        ):
            for _ in range(3):
                answers = []

                async def collect(count):
                    answers.append(count)
                    return count == 0 or count == expected[-1]

                await asyncio.wait_for(entry.consume(str(uuid4()), SubStreamCollectorFunc(collect)), 10)
                assert answers == expected
    finally:
        await service.stop_service(context)
        await service.release(context)
