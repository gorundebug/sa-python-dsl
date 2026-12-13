from pyservicelib_gorundebug.runtime.config.query import QueryEndpointConfig
"""User-owned function implementation. The generator never overwrites this file."""

from typing import Any
from .query_state import RequestState, finish

from storage_worker.models.storage_request import StorageRequest
from storage_worker.models.storage_result import StorageResult
from sqlalchemy.engine import Row
from sqlalchemy import bindparam, insert
from .storage_schema import items

from pyservicelib_gorundebug.runtime.context.context import Context
from pyservicelib_gorundebug.runtime.environment import ServiceEnvironment
from pyservicelib_gorundebug.dataquery import BeginRequest, StreamContext
from pyservicelib_gorundebug.dataquery.postgresqlsqlalchemy import Query

class ReturningQuery:
    """Insert a bound key/value and return its stored value using PostgreSQL Rows. Use the supplied context and maker-owned shared client. Map native results to StorageResult, preserving RequestID. EndRequest emits Kind=completed only on success; failures go to the error collector. Never retry unknown writes or partial output. No schema/bucket creation."""

    async def begin_request(self, sc: StreamContext[StorageRequest, StorageResult, Exception]) -> BeginRequest[RequestState]:
        return BeginRequest(RequestState())

    async def build_query(self, sc: StreamContext[StorageRequest, StorageResult, Exception], state: RequestState, value: StorageRequest) -> Query:
        state.request_id = value.request_id
        return Query(insert(items).values(key=bindparam("key"), value=bindparam("value")).returning(items.c.value), {"key": value.key, "value": value.value})

    async def handle_row(self, sc: StreamContext[StorageRequest, StorageResult, Exception], state: RequestState, row: Row[Any]) -> None:
        await sc.collect(StorageResult(state.request_id, "record", bytes(row._mapping["value"])))

    async def end_request(self, sc: StreamContext[StorageRequest, StorageResult, Exception], error: BaseException | None, state: RequestState | None) -> None:
        await finish(sc, state, error)


class ReturningQueryDependencies:
    """Optional application capabilities; none are required by this example."""
    pass


async def make_returning_query(
    ctx: Context,
    config: QueryEndpointConfig,
    environment: ServiceEnvironment,
    dependencies: ReturningQueryDependencies | None,
) -> ReturningQuery:
    """Construct ReturningQuery asynchronously while the graph is initialized."""
    del ctx, environment, dependencies
    return ReturningQuery()
