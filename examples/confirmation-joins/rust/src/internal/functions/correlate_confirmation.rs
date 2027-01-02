// User-owned business implementation. Preserve this file during merge.
use servicelib::runtime::datastruct::KeyValue;

use crate::internal::types::ConfirmationReference;

#[derive(Clone, Default)]
pub struct CorrelateConfirmation;
#[derive(Clone, Default)]
pub struct CorrelateConfirmationDependencies {}


impl servicelib::operators::keyby::KeyByFunction<ConfirmationReference, ConfirmationReference, ConfirmationReference> for CorrelateConfirmation {

    async fn key_by(&self, context: servicelib::MessageContext, _stream: &dyn servicelib::runtime::common::Stream, _value: &ConfirmationReference, out: &impl servicelib::runtime::collector::Collect<KeyValue<ConfirmationReference, ConfirmationReference>>) {
        out.collect(context, KeyValue { key: _value.clone(), value: _value.clone() }).await;
    }

}

pub async fn make_correlate_confirmation(
    _context: servicelib::MessageContext,
    _config: servicelib::runtime::config::KeyByStreamConfig,
    _environment: std::sync::Arc<dyn servicelib::runtime::environment::ServiceEnvironment>,
    _dependencies: Option<CorrelateConfirmationDependencies>,
) -> servicelib::runtime::environment::RuntimeResult<CorrelateConfirmation> {
    Ok(CorrelateConfirmation)
}
