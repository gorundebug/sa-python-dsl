// User-owned business implementation. Preserve this file during merge.
use crate::internal::types::ConfirmationCount;
use crate::internal::types::ConfirmationReference;

#[derive(Clone, Default)]
pub struct CountConfirmationTriple;
#[derive(Clone, Default)]
pub struct CountConfirmationTripleDependencies {}


impl servicelib::operators::multijoin::MultiJoinFunction<ConfirmationReference, ConfirmationCount> for CountConfirmationTriple {

    async fn multi_join(&self, context: servicelib::MessageContext, _stream: &dyn servicelib::runtime::common::Stream, _key: ConfirmationReference, _values: servicelib::runtime::store::JoinValues, out: &impl servicelib::runtime::collector::Collect<ConfirmationCount>, _error: Option<servicelib::runtime::environment::RuntimeError>) -> bool {
        if let Some(error) = _error {
            tracing::error!(error = &error as &(dyn std::error::Error + 'static), "confirmation storage failed");
            out.collect(context, 0).await;
            return true;
        }
        if _values.len() < 3 || _values[..3].iter().any(Vec::is_empty) { return false; }
        out.collect(context, 3).await;
        true
    }

}

pub async fn make_count_confirmation_triple(
    _context: servicelib::MessageContext,
    _config: servicelib::runtime::config::MultiJoinStreamConfig,
    _environment: std::sync::Arc<dyn servicelib::runtime::environment::ServiceEnvironment>,
    _dependencies: Option<CountConfirmationTripleDependencies>,
) -> servicelib::runtime::environment::RuntimeResult<CountConfirmationTriple> {
    Ok(CountConfirmationTriple)
}
