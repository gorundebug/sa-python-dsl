"""Run the generated graph on a disposable PostgreSQL with schema.sql applied."""

import asyncio
import os

import pytest
from sqlalchemy import text

from pyservicelib_gorundebug.runtime.common import SubStreamCollectorFunc
from pyservicelib_gorundebug.runtime.context.context import Context
from pyservicelib_gorundebug.runtime.environment.log.log import NoopLogger
from pyservicelib_gorundebug.runtime.environment.metrics.metrics import NoopMetricsEngine
from transfer_worker.internal.app.calls import install_call_makers
from transfer_worker.internal.app.service import Service
from transfer_worker.internal.config import Config
from transfer_worker.models.transfer_request import TransferRequest
from transfer_worker.models.transfer_result import COMPLETED, FAILED, TransferResult


class LiveService(Service):
    log = NoopLogger()
    tracing = None

    async def custom_makers_init(self, ctx: Context) -> None:
        install_call_makers(self)


async def ask(entry, value) -> TransferResult:
    answers = []

    async def collect(result):
        answers.append(result)
        return True

    await asyncio.wait_for(entry.consume(value, SubStreamCollectorFunc(collect)), 20)
    return answers[0]


@pytest.mark.asyncio
async def test_live_transfers() -> None:
    dsn = os.getenv("SA_TRANSACTION_PG_DSN")
    if not dsn:
        pytest.skip("requires a disposable PostgreSQL")
    service, ctx = LiveService(), Context()
    config = Config.from_dict({"dataConnectors": {"accounts": {"connectionString": dsn}}})
    assert config is not None
    service.set_config(config)
    service._id = 1
    service._serviceConfig = config.get_service_config_by_id(1)
    service._metrics_engine = NoopMetricsEngine()
    await service.initialize_infrastructure(ctx)
    database = service._connectors.accounts_query_connector
    await database.start(ctx)
    try:
        await service.build_runtime(ctx)
        await check(service, database.engine)
    finally:
        await database.stop(ctx)


async def check(service, engine) -> None:
    async def sql(statement):
        async with engine.begin() as connection:
            result = await connection.execute(text(statement))
            return list(result.all()) if result.returns_rows else []

    async def transfer(request_id, source, destination, amount):
        answer = await ask(service.get_transfer_money_substream(),
                           TransferRequest(request_id, source, destination, amount))
        assert answer.request_id == request_id
        return answer

    async def expect(answer, kind, detail, state):
        assert (answer.kind, detail in answer.detail) == (kind, True), answer
        a, b, entries = (await sql(
            "SELECT (SELECT balance FROM accounts WHERE id = 'a'), (SELECT balance FROM accounts WHERE id = 'b'), "
            "(SELECT count(*) FROM journal)"))[0]
        assert (a, b, entries) == state

    await sql("INSERT INTO accounts VALUES ('a', 100), ('b', 0), ('full', 9223372036854775807)")
    first = await transfer("one", "a", "b", 30)
    await expect(first, COMPLETED, "", (70, 30, 1))
    assert first.balance == 70

    # Refused before opening, by a handler, by missing data, by the store in the
    # middle of the body, and in a nested SubStream.
    unchanged = (70, 30, 1)
    await expect(await transfer("zero", "a", "b", 0), FAILED, "must be positive", unchanged)
    await expect(await transfer("two", "a", "b", 71), FAILED, "insufficient funds", unchanged)
    await expect(await transfer("three", "a", "nobody", 10), FAILED, "does not exist", unchanged)
    await expect(await transfer("four", "a", "full", 10), FAILED, "out of range", unchanged)
    await expect(await transfer("one", "a", "b", 10), FAILED, "duplicate key", unchanged)

    # Serializable transfers in both directions: a conflict is a failed result
    # that the client repeats, and no money appears or disappears.
    conflicts = 0

    async def client(number):
        nonlocal conflicts
        source, destination = ("a", "b") if number % 2 == 0 else ("b", "a")
        for _ in range(200):
            answer = await transfer(f"client-{number}", source, destination, 1)
            if answer.kind == COMPLETED:
                return
            assert "transaction conflict" in answer.detail, answer
            conflicts += 1
        raise AssertionError("the client never succeeded")

    await asyncio.gather(*(client(number) for number in range(8)))
    assert conflicts > 0
    await expect(TransferResult(COMPLETED), COMPLETED, "", (70, 30, 9))

    # Outside a transaction the same Statement has no connection to use.
    outside = await ask(service.get_journal_substream(), TransferResult(COMPLETED, "outside"))
    await expect(outside, FAILED, "transaction required", (70, 30, 9))

    assert engine.pool.checkedout() == 0
    assert await sql("SELECT pid FROM pg_stat_activity WHERE datname = current_database() "
                     "AND state LIKE 'idle in transaction%'") == []
