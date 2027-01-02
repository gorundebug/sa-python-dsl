// User-owned business implementation. Preserve this file during merge.
use crate::internal::types::QuoteMessage;

#[derive(Clone, Default)]
pub struct NormalizeQuote { prefix: String }
#[derive(Clone, Default)]
pub struct NormalizeQuoteDependencies {}


impl servicelib::operators::map::MapFunction<QuoteMessage, QuoteMessage> for NormalizeQuote {

    async fn map(&self, _context: servicelib::MessageContext, _stream: &dyn servicelib::runtime::common::Stream, _value: &QuoteMessage, _out: &impl servicelib::runtime::collector::Collect<QuoteMessage>) {
        _out.collect(_context, QuoteMessage { id: _value.id.clone(), text: self.prefix.clone() + &_value.text.trim().to_ascii_uppercase() }).await;
    }

}

pub async fn make_normalize_quote(
    _context: servicelib::MessageContext,
    config: servicelib::runtime::config::MapStreamConfig,
    _environment: std::sync::Arc<dyn servicelib::runtime::environment::ServiceEnvironment>,
    _dependencies: Option<NormalizeQuoteDependencies>,
) -> servicelib::runtime::environment::RuntimeResult<NormalizeQuote> {
    Ok(NormalizeQuote { prefix: config.stream.properties.string_or("prefix", String::new()).map_err(|error| servicelib::runtime::environment::RuntimeError::InvalidConfiguration(error.to_string()))? })
}
