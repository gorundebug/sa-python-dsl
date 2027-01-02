// User-owned business implementation. Preserve this file during merge.
use crate::internal::types::ConfirmationCount;
use crate::internal::types::ConfirmationReference;

#[derive(Clone, Default)]
pub struct CountConfirmationPair;
#[derive(Clone, Default)]
pub struct CountConfirmationPairDependencies {}


impl servicelib::operators::join::JoinFunction<ConfirmationReference, ConfirmationReference, ConfirmationReference, ConfirmationCount> for CountConfirmationPair {

    async fn join(&self, context: servicelib::MessageContext, _stream: &dyn servicelib::runtime::common::Stream, _key: ConfirmationReference, _left: Vec<ConfirmationReference>, _right: Vec<ConfirmationReference>, out: &impl servicelib::runtime::collector::Collect<ConfirmationCount>, _error: Option<servicelib::runtime::environment::RuntimeError>) -> bool {
        if let Some(error) = _error {
            tracing::error!(error = &error as &(dyn std::error::Error + 'static), "confirmation storage failed");
            out.collect(context, 0).await;
            return true;
        }
        let count = i32::from(!_left.is_empty()) + i32::from(!_right.is_empty());
        out.collect(context, count).await;
        count == 2
    }

}

pub async fn make_count_confirmation_pair(
    _context: servicelib::MessageContext,
    _config: servicelib::runtime::config::JoinStreamConfig,
    _environment: std::sync::Arc<dyn servicelib::runtime::environment::ServiceEnvironment>,
    _dependencies: Option<CountConfirmationPairDependencies>,
) -> servicelib::runtime::environment::RuntimeResult<CountConfirmationPair> {
    Ok(CountConfirmationPair)
}
