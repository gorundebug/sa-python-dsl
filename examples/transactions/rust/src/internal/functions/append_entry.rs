use std::sync::Arc;

use async_trait::async_trait;
use servicelib::{
    MessageContext, Payload,
    dataquery::{
        BeginRequest, EndpointHandler, HandlerError, HandlerResult, StreamContext,
        postgresqlsqlx::{ExecuteHandler, Query, QueryBuilder},
    },
    runtime::{
        config::StatementStreamConfig,
        environment::{RuntimeResult, ServiceEnvironment},
    },
};
use sqlx::{
    Arguments,
    postgres::{PgArguments, PgQueryResult},
};

use crate::internal::types::TransferResult;

/// Records a transfer. The primary key rejects a repeated request.
#[derive(Clone, Default)]
pub struct AppendEntry;

#[derive(Clone, Default)]
pub struct AppendEntryDependencies {}

#[async_trait]
impl QueryBuilder<Option<TransferResult>, TransferResult, TransferResult, String> for AppendEntry {
    async fn build_query(
        &self,
        _context: MessageContext,
        _sc: &StreamContext<'_, TransferResult, String>,
        state: &mut Option<TransferResult>,
        value: Payload<TransferResult>,
    ) -> Result<Query, HandlerError> {
        let entry = value.into_value();
        let mut arguments = PgArguments::default();
        arguments.add(entry.request_id.as_str())?;
        arguments.add(entry.balance)?;
        *state = Some(entry);
        Ok(Query {
            sql: "INSERT INTO journal (request_id, source_balance) VALUES ($1, $2)".to_owned(),
            arguments,
        })
    }
}

#[async_trait]
impl ExecuteHandler<Option<TransferResult>, TransferResult, TransferResult, String>
    for AppendEntry
{
    async fn handle_result(
        &self,
        context: MessageContext,
        sc: &StreamContext<'_, TransferResult, String>,
        state: &mut Option<TransferResult>,
        _result: PgQueryResult,
    ) -> HandlerResult {
        if let Some(entry) = state.take() {
            sc.collect(context, entry).await;
        }
        Ok(())
    }
}

#[async_trait]
impl EndpointHandler<Option<TransferResult>, TransferResult, String> for AppendEntry {
    async fn begin_request(
        &self,
        context: MessageContext,
        _sc: &StreamContext<'_, TransferResult, String>,
    ) -> Result<BeginRequest<Option<TransferResult>>, HandlerError> {
        Ok(BeginRequest {
            context,
            state: None,
            error: None,
        })
    }

    async fn end_request(
        &self,
        context: MessageContext,
        sc: &StreamContext<'_, TransferResult, String>,
        result: &HandlerResult,
        _state: Option<Option<TransferResult>>,
    ) {
        if let Err(error) = result {
            sc.error_collect(context, error.to_string()).await;
        }
    }
}

pub async fn make_append_entry(
    _context: MessageContext,
    _config: StatementStreamConfig,
    _environment: Arc<dyn ServiceEnvironment>,
    _dependencies: Option<AppendEntryDependencies>,
) -> RuntimeResult<AppendEntry> {
    Ok(AppendEntry)
}
