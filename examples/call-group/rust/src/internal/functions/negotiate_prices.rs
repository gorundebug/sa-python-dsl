// User-owned business implementation. Preserve this file during merge.
use servicelib::{Collect, MessageContext};
use servicelib::operators::CallGroupFunction;
use servicelib::runtime::environment::{RuntimeResult, ServiceEnvironment};
use crate::internal::types::Price;

#[path = "negotiate_prices_group.generated.rs"]
mod group_generated;
pub use group_generated::*;

#[derive(Clone, Default)]
pub struct NegotiatePrices;
#[derive(Clone, Default)]
pub struct NegotiatePricesDependencies {}

impl NegotiatePricesRequestFunction for NegotiatePrices {
    async fn secondary_request(&self, _context: MessageContext, value: &Price, done: &NegotiatePricesResults) -> RuntimeResult<Price> {
        Ok(done.primary.value.as_deref().copied().filter(|price| done.primary.ok() && *price > 0).unwrap_or(*value))
    }
}

impl CallGroupFunction<Price, NegotiatePricesResults, Price> for NegotiatePrices {
    async fn results(&self, context: MessageContext, _value: &Price, _results: &NegotiatePricesResults, out: &impl Collect<Price>) {
        let best = [&_results.primary, &_results.secondary].into_iter()
            .filter(|offer| offer.ok()).filter_map(|offer| offer.value.as_deref().copied())
            .filter(|price| *price > 0).min().unwrap_or(0);
        out.collect(context, best).await;
    }
}

pub async fn make_negotiate_prices(_context: MessageContext, _config: servicelib::CallGroupStreamConfig, _environment: std::sync::Arc<dyn ServiceEnvironment>, _dependencies: Option<NegotiatePricesDependencies>) -> RuntimeResult<NegotiatePrices> {
    Ok(NegotiatePrices)
}
