import asyncio
import os
import sys

import pytest
from pyservicelib_gorundebug.runtime.config.config import ConfigSettings
from pyservicelib_gorundebug.runtime.context.context import Context
from pyservicelib_gorundebug.runtime.serviceapp import ServiceAppLoader
from pyservicelib_gorundebug.runtime.transaction import TransactionCollectorFunc, TransactionDecision
from snapshot_worker.internal.app.service import Dependency, Service
from snapshot_worker.internal.config import Config
from snapshot_worker.models.balance_snapshot import BalanceSnapshot


@pytest.mark.asyncio
async def test_account_snapshots(monkeypatch):
    if os.getenv("SA_SNAPSHOT_LIVE") != "1":
        pytest.skip("requires the example PostgreSQL; run run-live.sh")
    for flag in ("SERVICELIB_NOOP_LOGS", "SERVICELIB_NOOP_METRICS", "SERVICELIB_NOOP_TRACING"):
        monkeypatch.setenv(flag, "true")
    monkeypatch.setattr(sys, "argv", ["test", "--config", "config/config.yaml", "--values", "config/overrides.yaml"])
    context = Context()
    service = await ServiceAppLoader[Service, Config]().load("Snapshot Worker", Dependency(), ConfigSettings())
    try:
        await service.initialize_infrastructure(context)
        await service.build_runtime(context)
        await service.start_graph(context)
        for entry, isolation in ((service.get_read_committed_balance_transaction(), "read committed"),
                                 (service.get_repeatable_read_balance_transaction(), "repeatable read")):
            for account in ("a", "a' OR 1=1 --"):
                answers = []

                async def collect(result):
                    answers.append(result)
                    return TransactionDecision.ROLLBACK if result.failure else TransactionDecision.COMMIT

                await asyncio.wait_for(entry.consume(account, TransactionCollectorFunc(collect)), 10)
                assert answers == [BalanceSnapshot(account, account == "a", 125 if account == "a" else 0, isolation, True)]
    finally:
        await service.stop_service(context)
        await service.release(context)
