use std::sync::Arc;

use async_trait::async_trait;
use servicelib::{
    MessageContext, TransactionError, TransactionOutcome,
    dataquery::{
        BeginRequest, HandlerError, TransactionContext, TransactionHandler,
        postgresqlsqlx::TransactionOptions,
    },
    runtime::{
        config::QueryEndpointConfig,
        environment::{RuntimeResult, ServiceEnvironment},
    },
};

use crate::internal::types::TransferRequest;

/// Refuses a transfer with a non-positive amount before a transaction is opened.
#[derive(Clone, Default)]
pub struct TransferTransaction;

#[derive(Clone, Default)]
pub struct TransferTransactionDependencies {}

#[async_trait]
impl TransactionHandler<(), TransferRequest, TransactionOptions> for TransferTransaction {
    async fn begin_request(
        &self,
        context: MessageContext,
        _tc: &TransactionContext<'_>,
        value: &TransferRequest,
        _options: &mut TransactionOptions,
    ) -> Result<BeginRequest<()>, HandlerError> {
        if value.amount <= 0 {
            return Err("the amount of a transfer must be positive".into());
        }
        Ok(BeginRequest {
            context,
            state: (),
            error: None,
        })
    }

    async fn end_request(
        &self,
        _context: MessageContext,
        _tc: &TransactionContext<'_>,
        _outcome: TransactionOutcome,
        _error: Option<&TransactionError>,
        _state: (),
    ) {
        // Nothing to record: the caller receives the same outcome.
    }
}

pub async fn make_transfer_transaction(
    _context: MessageContext,
    _config: QueryEndpointConfig,
    _environment: Arc<dyn ServiceEnvironment>,
    _dependencies: Option<TransferTransactionDependencies>,
) -> RuntimeResult<TransferTransaction> {
    Ok(TransferTransaction)
}
