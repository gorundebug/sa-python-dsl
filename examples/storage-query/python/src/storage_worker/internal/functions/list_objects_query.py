from pyservicelib_gorundebug.runtime.config.query import QueryEndpointConfig
"""User-owned function implementation. The generator never overwrites this file."""

from collections.abc import Mapping
from typing import Any
import json
from .query_state import RequestState, finish

from storage_worker.models.storage_request import StorageRequest
from storage_worker.models.storage_result import StorageResult

from pyservicelib_gorundebug.runtime.context.context import Context
from pyservicelib_gorundebug.runtime.environment import ServiceEnvironment
from pyservicelib_gorundebug.dataquery import BeginRequest, StreamContext

class ListObjectsQuery:
    """Build and execute ListObjects using the connector's native request contract. Use the supplied context and maker-owned shared client. Map native results to StorageResult, preserving RequestID. EndRequest emits Kind=completed only on success; failures go to the error collector. Never retry unknown writes or partial output. No schema/bucket creation."""

    async def begin_request(self, sc: StreamContext[StorageRequest, StorageResult, Exception]) -> BeginRequest[RequestState]:
        return BeginRequest(RequestState())

    async def build_request(self, sc: StreamContext[StorageRequest, StorageResult, Exception], state: RequestState, value: StorageRequest) -> Mapping[str, Any]:
        state.request_id = value.request_id
        return {"Bucket": "query-example", "Prefix": value.key}

    async def handle_result(self, sc: StreamContext[StorageRequest, StorageResult, Exception], state: RequestState, result: Mapping[str, Any]) -> None:
        entries = [{"key": item["Key"], "size": item["Size"]} for item in result.get("Contents", [])]
        await sc.collect(StorageResult(state.request_id, "page", json.dumps(entries).encode()))

    async def end_request(self, sc: StreamContext[StorageRequest, StorageResult, Exception], error: BaseException | None, state: RequestState | None) -> None:
        await finish(sc, state, error)


class ListObjectsQueryDependencies:
    """Optional application capabilities; none are required by this example."""
    pass


async def make_list_objects_query(
    ctx: Context,
    config: QueryEndpointConfig,
    environment: ServiceEnvironment,
    dependencies: ListObjectsQueryDependencies | None,
) -> ListObjectsQuery:
    """Construct ListObjectsQuery asynchronously while the graph is initialized."""
    del ctx, environment, dependencies
    return ListObjectsQuery()
