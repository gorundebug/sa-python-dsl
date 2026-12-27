//! Supplies the entries that business functions call.

use std::sync::Arc;

use super::ServiceMakers;
use crate::internal::functions::{
    RecordDependencies, RunTransferDependencies, make_record, make_run_transfer,
};

/// Call it from `Service::custom_makers_init`.
pub(super) fn install_call_makers(makers: &mut ServiceMakers) {
    let transfer = makers.substreams.get_transfer_transaction();
    makers.run_transfer = Arc::new(move |context, config, environment| {
        environment.register_substream_call(transfer.as_ref());
        let dependencies = RunTransferDependencies {
            transfer: transfer.clone(),
        };
        Box::pin(make_run_transfer(
            context,
            config,
            environment,
            Some(dependencies),
        ))
    });
    let journal = makers.substreams.get_journal_substream();
    makers.record = Arc::new(move |context, config, environment| {
        environment.register_substream_call(journal.as_ref());
        let dependencies = RecordDependencies {
            journal: journal.clone(),
        };
        Box::pin(make_record(
            context,
            config,
            environment,
            Some(dependencies),
        ))
    });
}
