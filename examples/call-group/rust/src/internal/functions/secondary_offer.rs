// User-owned business implementation. Preserve this file during merge.
use crate::internal::types::Price;

#[derive(Clone, Default)]
pub struct SecondaryOffer;
#[derive(Clone, Default)]
pub struct SecondaryOfferDependencies {}


impl servicelib::operators::map::MapFunction<Price, Price> for SecondaryOffer {

    async fn map(&self, context: servicelib::MessageContext, _stream: &dyn servicelib::runtime::common::Stream, value: &Price, out: &impl servicelib::runtime::collector::Collect<Price>) {
        out.collect(context, value - 1).await;
    }

}

pub async fn make_secondary_offer(
    _context: servicelib::MessageContext,
    _config: servicelib::runtime::config::MapStreamConfig,
    _environment: std::sync::Arc<dyn servicelib::runtime::environment::ServiceEnvironment>,
    _dependencies: Option<SecondaryOfferDependencies>,
) -> servicelib::runtime::environment::RuntimeResult<SecondaryOffer> {
    Ok(SecondaryOffer)
}
