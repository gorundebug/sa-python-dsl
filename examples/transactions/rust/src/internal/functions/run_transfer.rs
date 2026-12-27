use std::sync::{Arc, Mutex, PoisonError};

use servicelib::{
    CallableTransaction, MessageContext, Payload, TransactionCollectorFunc, TransactionDecision,
    operators::process::ProcessFunction,
    runtime::{
        collector::Collect,
        common::Stream,
        config::ProcessStreamConfig,
        environment::{RuntimeError, RuntimeResult, ServiceEnvironment},
    },
};

use crate::internal::types::{TransferRequest, TransferResult, transfer_result::TransferKind};

/// Decides how the transaction ends and answers after it has ended.
#[derive(Clone)]
pub struct RunTransfer {
    transfer: Arc<dyn CallableTransaction<TransferRequest, TransferResult>>,
}

#[derive(Clone)]
pub struct RunTransferDependencies {
    pub transfer: Arc<dyn CallableTransaction<TransferRequest, TransferResult>>,
}

impl ProcessFunction<TransferRequest, TransferResult, String> for RunTransfer {
    async fn process(
        &self,
        context: MessageContext,
        _stream: &dyn Stream,
        value: &TransferRequest,
        out: &impl Collect<TransferResult>,
        _error: &impl Collect<String>,
    ) {
        let answer = Arc::new(Mutex::new(TransferResult::default()));
        let received = Arc::clone(&answer);
        let decide = move |_context: MessageContext, result: Payload<TransferResult>| {
            let decision = match result.kind {
                TransferKind::Completed => TransactionDecision::Commit,
                TransferKind::Failed => TransactionDecision::Rollback,
            };
            *received.lock().unwrap_or_else(PoisonError::into_inner) = result.into_value();
            async move { decision }
        };
        let ended = self
            .transfer
            .consume(
                context.clone(),
                value.clone(),
                Arc::new(TransactionCollectorFunc(decide)),
            )
            .await;
        let mut answer = match ended {
            Ok(()) => answer
                .lock()
                .unwrap_or_else(PoisonError::into_inner)
                .clone(),
            // A completed result is not an answer here: the commit did not
            // happen or is not confirmed.
            Err(error) => TransferResult::failed(error.to_string()),
        };
        answer.request_id.clone_from(&value.request_id);
        out.out(context, answer).await;
    }
}

pub async fn make_run_transfer(
    _context: MessageContext,
    _config: ProcessStreamConfig,
    _environment: Arc<dyn ServiceEnvironment>,
    dependencies: Option<RunTransferDependencies>,
) -> RuntimeResult<RunTransfer> {
    let dependencies = dependencies.ok_or_else(|| {
        RuntimeError::InvalidConfiguration("RunTransfer requires transfer".to_owned())
    })?;
    Ok(RunTransfer {
        transfer: dependencies.transfer,
    })
}
