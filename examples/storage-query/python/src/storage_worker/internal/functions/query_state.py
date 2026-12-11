"""Per-invocation application state; no clients, registry or retained collectors."""
from dataclasses import dataclass
from pyservicelib_gorundebug.dataquery import StreamContext
from storage_worker.models.storage_request import StorageRequest
from storage_worker.models.storage_result import StorageResult

@dataclass(slots=True)
class RequestState:
    request_id: str = ""

async def finish(sc: StreamContext[StorageRequest, StorageResult, Exception], state: RequestState | None, error: BaseException | None) -> None:
    if error is not None:
        await sc.error_collect(error if isinstance(error, Exception) else RuntimeError(str(error)))
    else:
        assert state is not None  # A successful begin_request always creates state.
        await sc.collect(StorageResult(state.request_id, "completed"))
