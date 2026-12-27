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

use crate::internal::types::TransferRequest;

/// Subtracts the amount when the balance allows it.
#[derive(Clone, Default)]
pub struct Debit;

#[derive(Clone, Default)]
pub struct DebitDependencies {}

#[async_trait]
impl QueryBuilder<Option<TransferRequest>, TransferRequest, TransferRequest, String> for Debit {
    async fn build_query(
        &self,
        _context: MessageContext,
        _sc: &StreamContext<'_, TransferRequest, String>,
        state: &mut Option<TransferRequest>,
        value: Payload<TransferRequest>,
    ) -> Result<Query, HandlerError> {
        let request = value.into_value();
        let mut arguments = PgArguments::default();
        arguments.add(request.amount)?;
        arguments.add(request.source.as_str())?;
        *state = Some(request);
        Ok(Query {
            sql: "UPDATE accounts SET balance = balance - $1 WHERE id = $2 AND balance >= $1"
                .to_owned(),
            arguments,
        })
    }
}

#[async_trait]
impl ExecuteHandler<Option<TransferRequest>, TransferRequest, TransferRequest, String> for Debit {
    async fn handle_result(
        &self,
        context: MessageContext,
        sc: &StreamContext<'_, TransferRequest, String>,
        state: &mut Option<TransferRequest>,
        result: PgQueryResult,
    ) -> HandlerResult {
        // Also covers an unknown source account.
        if result.rows_affected() == 0 {
            return Err("the source account has insufficient funds".into());
        }
        if let Some(request) = state.take() {
            // A value collected here reaches Credit after Debit has freed the connection.
            sc.collect(context, request).await;
        }
        Ok(())
    }
}

#[async_trait]
impl EndpointHandler<Option<TransferRequest>, TransferRequest, String> for Debit {
    async fn begin_request(
        &self,
        context: MessageContext,
        _sc: &StreamContext<'_, TransferRequest, String>,
    ) -> Result<BeginRequest<Option<TransferRequest>>, HandlerError> {
        Ok(BeginRequest {
            context,
            state: None,
            error: None,
        })
    }

    async fn end_request(
        &self,
        context: MessageContext,
        sc: &StreamContext<'_, TransferRequest, String>,
        result: &HandlerResult,
        _state: Option<Option<TransferRequest>>,
    ) {
        if let Err(error) = result {
            sc.error_collect(context, error.to_string()).await;
        }
    }
}

pub async fn make_debit(
    _context: MessageContext,
    _config: StatementStreamConfig,
    _environment: Arc<dyn ServiceEnvironment>,
    _dependencies: Option<DebitDependencies>,
) -> RuntimeResult<Debit> {
    Ok(Debit)
}
