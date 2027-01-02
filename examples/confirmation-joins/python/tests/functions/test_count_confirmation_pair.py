from unittest.mock import AsyncMock, Mock

import pytest
from pyservicelib_gorundebug.runtime.environment.log.log import NoopLogger
from reconciliation_worker.internal.functions.count_confirmation_pair import CountConfirmationPair


@pytest.mark.asyncio
async def test_provisional_pair_and_storage_failure():
    function = CountConfirmationPair(NoopLogger())
    stream, out = Mock(), AsyncMock()
    assert not await function.join(stream, "order", ["order"], [], out, None)
    out.out.assert_awaited_once_with(1)
    out.reset_mock()
    assert await function.join(stream, "order", ["order"], ["order"], out, None)
    out.out.assert_awaited_once_with(2)
    out.reset_mock()
    assert await function.join(stream, "order", [], [], out, RuntimeError("storage unavailable"))
    out.out.assert_awaited_once_with(0)
