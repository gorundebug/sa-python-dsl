use std::sync::Arc;

use servicelib::{
    MessageContext,
    operators::map::MapFunction,
    runtime::{
        collector::Collect,
        common::Stream,
        config::MapStreamConfig,
        environment::{RuntimeResult, ServiceEnvironment},
    },
};

use crate::internal::types::TransferResult;

/// Brings an error to the result, where the caller decides.
#[derive(Clone, Default)]
pub struct FailedTransfer;

#[derive(Clone, Default)]
pub struct FailedTransferDependencies {}

impl MapFunction<String, TransferResult> for FailedTransfer {
    async fn map(
        &self,
        context: MessageContext,
        _stream: &dyn Stream,
        value: &String,
        out: &impl Collect<TransferResult>,
    ) {
        out.out(context, TransferResult::failed(value)).await;
    }
}

pub async fn make_failed_transfer(
    _context: MessageContext,
    _config: MapStreamConfig,
    _environment: Arc<dyn ServiceEnvironment>,
    _dependencies: Option<FailedTransferDependencies>,
) -> RuntimeResult<FailedTransfer> {
    Ok(FailedTransfer)
}
