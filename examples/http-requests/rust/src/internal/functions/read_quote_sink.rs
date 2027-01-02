// User-owned business implementation. Preserve this file during merge.
use servicelib::datasink::http as endpoint;

use crate::internal::types::QuoteMessage;

#[derive(Clone, Default)]
pub struct ReadQuoteSink { url: String }
#[derive(Clone, Default)]
pub struct ReadQuoteSinkDependencies {}

#[async_trait::async_trait]
impl endpoint::EndpointHandler<(), QuoteMessage, QuoteMessage, String> for ReadQuoteSink {

    async fn begin_request(&self, _context: servicelib::MessageContext, _stream: endpoint::StreamContext<QuoteMessage, QuoteMessage, String>) -> Result<(servicelib::MessageContext, ()), endpoint::HandlerError> {
        Ok((_context, ()))
    }

    async fn handle_response(&self, _context: servicelib::MessageContext, _stream: endpoint::StreamContext<QuoteMessage, QuoteMessage, String>, _state: &mut (), _response: endpoint::Response) -> endpoint::HandlerResult {
        if _response.status != 200 { return Err(format!("unexpected HTTP status {}", _response.status).into()); }
        let mut response = _response;
        let value: QuoteMessage = serde_json::from_slice(&response.body.bytes().await?)?;
        _stream.collect(_context, value).await;
        Ok(())
    }

    async fn consume_message(&self, _context: servicelib::MessageContext, _stream: endpoint::StreamContext<QuoteMessage, QuoteMessage, String>, _state: &mut (), _value: servicelib::Payload<QuoteMessage>, _requester: &mut endpoint::Requester) -> endpoint::HandlerResult {
        if _value.id.is_empty() || !_value.id.bytes().all(|byte| byte.is_ascii_alphanumeric()) { return Err("invalid quote identifier".into()); }
        _requester.new_request("GET", format!("{}?request={}", self.url, _value.id), Vec::new());
        Ok(())
    }

    async fn end_request(&self, _context: servicelib::MessageContext, _stream: endpoint::StreamContext<QuoteMessage, QuoteMessage, String>, _result: &endpoint::HandlerResult, _state: ()) {

    }

}

pub async fn make_read_quote_sink(
    _context: servicelib::MessageContext,
    config: servicelib::runtime::config::HttpEndpointConfig,
    _environment: std::sync::Arc<dyn servicelib::runtime::environment::ServiceEnvironment>,
    _dependencies: Option<ReadQuoteSinkDependencies>,
) -> servicelib::runtime::environment::RuntimeResult<ReadQuoteSink> {
    Ok(ReadQuoteSink { url: config.properties.string_or("base_url", "http://127.0.0.1:8080".to_owned()).map_err(|error| servicelib::runtime::environment::RuntimeError::InvalidConfiguration(error.to_string()))? + &config.path })
}
