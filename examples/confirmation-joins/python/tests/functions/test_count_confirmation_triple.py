from unittest.mock import AsyncMock, Mock

import pytest
from pyservicelib_gorundebug.runtime.environment.log.log import NoopLogger
from reconciliation_worker.internal.functions.count_confirmation_triple import CountConfirmationTriple


@pytest.mark.asyncio
async def test_triple_waits_for_every_confirmation():
    function = CountConfirmationTriple(NoopLogger())
    stream, out = Mock(), AsyncMock()
    assert not await function.multi_join(stream, "order", [["order"], [], ["order"]], out, None)
    out.out.assert_not_awaited()
    assert await function.multi_join(stream, "order", [["order"]] * 3, out, None)
    out.out.assert_awaited_once_with(3)
    out.reset_mock()
    assert await function.multi_join(stream, "order", [], out, RuntimeError("storage unavailable"))
    out.out.assert_awaited_once_with(0)
