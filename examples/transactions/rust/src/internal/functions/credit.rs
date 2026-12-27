use std::sync::Arc;

use async_trait::async_trait;
use servicelib::{
    MessageContext, Payload,
    dataquery::{
        BeginRequest, EndpointHandler, HandlerError, HandlerResult, StreamContext,
        postgresqlsqlx::{Query, QueryBuilder, RowsHandler},
    },
    runtime::{
        config::StatementStreamConfig,
        environment::{RuntimeResult, ServiceEnvironment},
    },
};
use sqlx::{
    Arguments, Row,
    postgres::{PgArguments, PgRow},
};

use crate::internal::types::{TransferRequest, TransferResult, transfer_result::TransferKind};

/// Adds the amount and reads the balance of the source account.
#[derive(Clone, Default)]
pub struct Credit;

#[derive(Default)]
pub struct CreditState {
    request_id: String,
    found: bool,
}

#[derive(Clone, Default)]
pub struct CreditDependencies {}

#[async_trait]
impl QueryBuilder<CreditState, TransferRequest, TransferResult, String> for Credit {
    async fn build_query(
        &self,
        _context: MessageContext,
        _sc: &StreamContext<'_, TransferResult, String>,
        state: &mut CreditState,
        value: Payload<TransferRequest>,
    ) -> Result<Query, HandlerError> {
        let request = value.into_value();
        let mut arguments = PgArguments::default();
        arguments.add(request.amount)?;
        arguments.add(request.destination)?;
        arguments.add(request.source)?;
        state.request_id = request.request_id;
        Ok(Query {
            sql: "WITH credited AS (
                    UPDATE accounts SET balance = balance + $1 WHERE id = $2 RETURNING id
                  ) SELECT source.balance FROM credited, accounts AS source WHERE source.id = $3"
                .to_owned(),
            arguments,
        })
    }
}

#[async_trait]
impl RowsHandler<CreditState, TransferRequest, TransferResult, String> for Credit {
    async fn handle_row(
        &self,
        context: MessageContext,
        sc: &StreamContext<'_, TransferResult, String>,
        state: &mut CreditState,
        row: PgRow,
    ) -> HandlerResult {
        state.found = true;
        let result = TransferResult {
            kind: TransferKind::Completed,
            request_id: state.request_id.clone(),
            balance: row.try_get("balance")?,
            detail: String::new(),
        };
        sc.collect(context, result).await;
        Ok(())
    }
}

#[async_trait]
impl EndpointHandler<CreditState, TransferResult, String> for Credit {
    async fn begin_request(
        &self,
        context: MessageContext,
        _sc: &StreamContext<'_, TransferResult, String>,
    ) -> Result<BeginRequest<CreditState>, HandlerError> {
        Ok(BeginRequest {
            context,
            state: CreditState::default(),
            error: None,
        })
    }

    async fn end_request(
        &self,
        context: MessageContext,
        sc: &StreamContext<'_, TransferResult, String>,
        result: &HandlerResult,
        state: Option<CreditState>,
    ) {
        // The debit is rolled back by the caller, who receives this error as a result.
        let detail = match result {
            Err(error) => error.to_string(),
            Ok(()) if state.is_some_and(|state| !state.found) => {
                "the destination account does not exist".to_owned()
            }
            Ok(()) => return,
        };
        sc.error_collect(context, detail).await;
    }
}

pub async fn make_credit(
    _context: MessageContext,
    _config: StatementStreamConfig,
    _environment: Arc<dyn ServiceEnvironment>,
    _dependencies: Option<CreditDependencies>,
) -> RuntimeResult<Credit> {
    Ok(Credit)
}
