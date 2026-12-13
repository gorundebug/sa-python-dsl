use sqlx::Arguments;
// User-owned business implementation. Preserve this file during merge.
use servicelib::dataquery as endpoint;

use crate::internal::types::StorageRequest;
use crate::internal::types::StorageResult;

#[derive(Clone, Default)]
pub struct ExecuteQuery;

#[async_trait::async_trait]
impl endpoint::postgresqlsqlx::QueryBuilder<String, StorageRequest, StorageResult, String> for ExecuteQuery {

    async fn build_query(&self, _context: servicelib::MessageContext, _sc: &endpoint::StreamContext<'_, StorageResult, String>, _state: &mut String, _value: servicelib::Payload<StorageRequest>) -> std::result::Result<endpoint::postgresqlsqlx::Query, endpoint::HandlerError> {
        *_state = _value.request_id.clone();
        let mut arguments = sqlx::postgres::PgArguments::default();
        arguments.add(_value.key.clone())?;
        arguments.add(_value.value.clone())?;
        Ok(endpoint::postgresqlsqlx::Query { sql: "INSERT INTO query_example_items (key, value) VALUES ($1, $2) ON CONFLICT (key) DO UPDATE SET value = EXCLUDED.value".into(), arguments })
    }

}

#[async_trait::async_trait]
impl endpoint::postgresqlsqlx::ExecuteHandler<String, StorageRequest, StorageResult, String> for ExecuteQuery {

    async fn handle_result(&self, _context: servicelib::MessageContext, _sc: &endpoint::StreamContext<'_, StorageResult, String>, _state: &mut String, _result: sqlx::postgres::PgQueryResult) -> endpoint::HandlerResult {
        let value = _result.rows_affected().to_string().into_bytes();
        _sc.collect(_context, StorageResult { request_id: _state.clone(), kind: "command".into(), value }).await;
        Ok(())
    }

}

#[async_trait::async_trait]
impl endpoint::EndpointHandler<String, StorageResult, String> for ExecuteQuery {

    async fn begin_request(&self, _context: servicelib::MessageContext, _sc: &endpoint::StreamContext<'_, StorageResult, String>) -> std::result::Result<endpoint::BeginRequest<String>, endpoint::HandlerError> {
        Ok(endpoint::BeginRequest { context: _context, state: String::new(), error: None })
    }

    async fn end_request(&self, _context: servicelib::MessageContext, _sc: &endpoint::StreamContext<'_, StorageResult, String>, _result: &endpoint::HandlerResult, _state: Option<String>) {
        match _result {
            Err(error) => _sc.error_collect(_context, error.to_string()).await,
            Ok(()) => {
                if let Some(request_id) = _state {
                    _sc.collect(_context, StorageResult { request_id, kind: "completed".into(), value: Vec::new() }).await;
                }
            }
        }
    }

}

#[derive(Clone, Default)]
pub struct ExecuteQueryDependencies;

pub async fn make_execute_query(
    _context: servicelib::MessageContext,
    _config: servicelib::runtime::config::QueryEndpointConfig,
    _environment: servicelib::runtime::environment::RuntimeEnvironment,
    _dependencies: Option<ExecuteQueryDependencies>,
) -> servicelib::runtime::environment::RuntimeResult<ExecuteQuery> {
    Ok(ExecuteQuery)
}
