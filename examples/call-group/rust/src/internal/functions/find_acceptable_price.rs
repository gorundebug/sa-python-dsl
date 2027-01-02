// User-owned business implementation. Preserve this file during merge.
use servicelib::{Collect, MessageContext};
use servicelib::operators::CallGroupFunction;
use servicelib::runtime::environment::{RuntimeResult, ServiceEnvironment};
use crate::internal::types::Price;

#[path = "find_acceptable_price_group.generated.rs"]
mod group_generated;
pub use group_generated::*;

#[derive(Clone, Default)]
pub struct FindAcceptablePrice;
#[derive(Clone, Default)]
pub struct FindAcceptablePriceDependencies {}

impl FindAcceptablePriceRequestFunction for FindAcceptablePrice {
}

impl CallGroupFunction<Price, FindAcceptablePriceResults, Price> for FindAcceptablePrice {
    const CAN_STOP: bool = true;
    fn done(&self, _context: MessageContext, _value: &Price, _results: &FindAcceptablePriceResults) -> bool {
        [&_results.primary, &_results.secondary].into_iter().any(|offer| offer.ok() && offer.value.as_deref().is_some_and(|price| *price > 0 && price <= _value))
    }
    async fn results(&self, context: MessageContext, _value: &Price, _results: &FindAcceptablePriceResults, out: &impl Collect<Price>) {
        let best = [&_results.primary, &_results.secondary].into_iter()
            .filter(|offer| offer.ok()).filter_map(|offer| offer.value.as_deref().copied())
            .filter(|price| *price > 0 && price <= _value).min().unwrap_or(0);
        out.collect(context, best).await;
    }
}

pub async fn make_find_acceptable_price(_context: MessageContext, _config: servicelib::CallGroupStreamConfig, _environment: std::sync::Arc<dyn ServiceEnvironment>, _dependencies: Option<FindAcceptablePriceDependencies>) -> RuntimeResult<FindAcceptablePrice> {
    Ok(FindAcceptablePrice)
}
