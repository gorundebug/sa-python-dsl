use std::sync::{Arc, Mutex, PoisonError};

use servicelib::{
    CallableSubStream, MessageContext, Payload,
    operators::process::ProcessFunction,
    runtime::{
        collector::Collect,
        common::{Stream, SubStreamCollectorFunc},
        config::ProcessStreamConfig,
        environment::{RuntimeError, RuntimeResult, ServiceEnvironment},
    },
};

use crate::internal::types::TransferResult;

/// Calls Journal. The context carries the transaction, so Journal joins it.
#[derive(Clone)]
pub struct Record {
    journal: Arc<dyn CallableSubStream<TransferResult, TransferResult>>,
}

#[derive(Clone)]
pub struct RecordDependencies {
    pub journal: Arc<dyn CallableSubStream<TransferResult, TransferResult>>,
}

impl ProcessFunction<TransferResult, TransferResult, String> for Record {
    async fn process(
        &self,
        context: MessageContext,
        _stream: &dyn Stream,
        value: &TransferResult,
        out: &impl Collect<TransferResult>,
        _error: &impl Collect<String>,
    ) {
        let entry = Arc::new(Mutex::new(None));
        let received = Arc::clone(&entry);
        let collect = move |_context: MessageContext, result: Payload<TransferResult>| {
            *received.lock().unwrap_or_else(PoisonError::into_inner) = Some(result.into_value());
            async { true }
        };
        let called = self
            .journal
            .consume(
                context.clone(),
                value.clone(),
                Arc::new(SubStreamCollectorFunc(collect)),
            )
            .await;
        let entry = entry.lock().unwrap_or_else(PoisonError::into_inner).take();
        // Without a result the caller could not decide.
        let result = match (called, entry) {
            (Ok(()), Some(entry)) => entry,
            (Ok(()), None) => TransferResult::failed("the journal gave no result"),
            (Err(error), _) => TransferResult::failed(error.to_string()),
        };
        out.out(context, result).await;
    }
}

pub async fn make_record(
    _context: MessageContext,
    _config: ProcessStreamConfig,
    _environment: Arc<dyn ServiceEnvironment>,
    dependencies: Option<RecordDependencies>,
) -> RuntimeResult<Record> {
    let dependencies = dependencies
        .ok_or_else(|| RuntimeError::InvalidConfiguration("Record requires journal".to_owned()))?;
    Ok(Record {
        journal: dependencies.journal,
    })
}
