// User-owned business implementation. Preserve this file during merge.
use servicelib::datasink::http as endpoint;

use crate::internal::types::QuoteMessage;

#[derive(Clone, Default)]
pub struct SubmitQuoteSink { url: String }
#[derive(Clone, Default)]
pub struct SubmitQuoteSinkDependencies {}

#[async_trait::async_trait]
impl endpoint::EndpointHandler<(), QuoteMessage, QuoteMessage, String> for SubmitQuoteSink {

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
        let request = _requester.new_request("POST", self.url.clone(), serde_json::to_vec(&_value.into_value())?);
        request.headers.insert("content-type".into(), "application/json".into());
        Ok(())
    }

    async fn end_request(&self, _context: servicelib::MessageContext, _stream: endpoint::StreamContext<QuoteMessage, QuoteMessage, String>, _result: &endpoint::HandlerResult, _state: ()) {

    }

}

pub async fn make_submit_quote_sink(
    _context: servicelib::MessageContext,
    config: servicelib::runtime::config::HttpEndpointConfig,
    _environment: std::sync::Arc<dyn servicelib::runtime::environment::ServiceEnvironment>,
    _dependencies: Option<SubmitQuoteSinkDependencies>,
) -> servicelib::runtime::environment::RuntimeResult<SubmitQuoteSink> {
    Ok(SubmitQuoteSink { url: config.properties.string_or("base_url", "http://127.0.0.1:8080".to_owned()).map_err(|error| servicelib::runtime::environment::RuntimeError::InvalidConfiguration(error.to_string()))? + &config.path })
}
