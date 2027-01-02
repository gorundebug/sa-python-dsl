// User-owned business implementation. Preserve this file during merge.
use servicelib::datasource::http as endpoint;

use crate::internal::types::QuoteMessage;

#[derive(Clone, Default)]
pub struct ReadQuoteClientSource;
#[derive(Clone, Default)]
pub struct ReadQuoteClientSourceDependencies {}

#[async_trait::async_trait]
impl endpoint::EndpointHandler<(), quote_api::models::ReadQuoteClientEndpointRequest, quote_api::models::ReadQuoteClientEndpointResponse, QuoteMessage, QuoteMessage, String> for ReadQuoteClientSource {

    async fn begin_request(&self, _context: servicelib::MessageContext, _stream: servicelib::runtime::datasource::StreamContext<QuoteMessage, QuoteMessage, String>, _data: endpoint::HandlerData) -> Result<(servicelib::MessageContext, ()), endpoint::HandlerError> {
        Ok((_context, ()))
    }

    async fn consume_message(&self, _context: servicelib::MessageContext, _stream: servicelib::runtime::datasource::StreamContext<QuoteMessage, QuoteMessage, String>, _state: std::sync::Arc<tokio::sync::Mutex<()>>, _data: endpoint::HandlerData, _result: std::sync::Arc<endpoint::ResultContext<(), quote_api::models::ReadQuoteClientEndpointRequest, quote_api::models::ReadQuoteClientEndpointResponse, QuoteMessage, QuoteMessage, String>>) -> endpoint::HandlerResult {
        let id = _data.uri.query().and_then(|query| query.strip_prefix("request=")).unwrap_or_default().to_owned();
        let value = QuoteMessage { text: format!("quote {id}"), id };
        if value.id.is_empty() || !value.id.bytes().all(|byte| byte.is_ascii_alphanumeric()) {
            _data.set_status(400.try_into()?);
            _data.set_response_body("invalid quote identifier");
            return Err("invalid quote identifier".into());
        }
        let result_context = _result.clone();
        _result.set_result_callback(value.id.clone(), endpoint::ResultCallback::new(move |_ctx, _sc, _state, result: servicelib::Payload<QuoteMessage>, data| {
            let result_context = result_context.clone();
            Box::pin(async move {
                data.set_header("content-type".parse().unwrap(), "application/json".parse().unwrap());
                data.set_response_body(serde_json::to_vec(&result.into_value()).expect("serialize quote"));
                result_context.done();
                true
            })
        }));
        _stream.collect(_context, value).await;
        Ok(())
    }

    async fn get_message_id(&self, _context: &servicelib::MessageContext, _stream: &servicelib::runtime::datasource::StreamContext<QuoteMessage, QuoteMessage, String>, _state: std::sync::Arc<tokio::sync::Mutex<()>>, _value: &QuoteMessage) -> String {
        _value.id.clone()
    }

    async fn end_request(&self, _context: servicelib::MessageContext, _stream: servicelib::runtime::datasource::StreamContext<QuoteMessage, QuoteMessage, String>, _result: &endpoint::HandlerResult, _state: std::sync::Arc<tokio::sync::Mutex<()>>, _data: endpoint::HandlerData) {

    }

}

pub async fn make_read_quote_client_source(
    _context: servicelib::MessageContext,
    _config: servicelib::runtime::config::HttpEndpointConfig,
    _environment: std::sync::Arc<dyn servicelib::runtime::environment::ServiceEnvironment>,
    _dependencies: Option<ReadQuoteClientSourceDependencies>,
) -> servicelib::runtime::environment::RuntimeResult<ReadQuoteClientSource> {
    Ok(ReadQuoteClientSource)
}
