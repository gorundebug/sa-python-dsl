// User-owned business implementation. Preserve this file during merge.
use servicelib::dataquery as endpoint;

use crate::internal::types::StorageRequest;
use crate::internal::types::StorageResult;

#[derive(Clone, Default)]
pub struct GetObjectQuery;

#[async_trait::async_trait]
impl endpoint::s3aws::GetObjectHandler<String, StorageRequest, StorageResult, String> for GetObjectQuery {

    async fn build_request(&self, _context: servicelib::MessageContext, _sc: &endpoint::StreamContext<'_, StorageResult, String>, _state: &mut String, _value: servicelib::Payload<StorageRequest>, _client: &aws_sdk_s3::Client) -> std::result::Result<aws_sdk_s3::operation::get_object::builders::GetObjectFluentBuilder, endpoint::HandlerError> {
        *_state = _value.request_id.clone();
        Ok(_client.get_object().bucket("query-example").key(&_value.key))
    }

    async fn handle_result(&self, _context: servicelib::MessageContext, _sc: &endpoint::StreamContext<'_, StorageResult, String>, _state: &mut String, _result: &mut aws_sdk_s3::operation::get_object::GetObjectOutput) -> endpoint::HandlerResult {
        while let Some(chunk) = _result.body.next().await {
            let chunk = chunk?;
            _sc.collect(_context.clone(), StorageResult { request_id: _state.clone(), kind: "object".into(), value: chunk.to_vec() }).await;
        }
        Ok(())
    }

}

#[async_trait::async_trait]
impl endpoint::EndpointHandler<String, StorageResult, String> for GetObjectQuery {

    async fn begin_request(&self, _context: servicelib::MessageContext, _sc: &endpoint::StreamContext<'_, StorageResult, String>) -> std::result::Result<endpoint::BeginRequest<String>, endpoint::HandlerError> {
        Ok(endpoint::BeginRequest { context: _context, state: String::new(), error: None })
    }

    async fn end_request(&self, _context: servicelib::MessageContext, _sc: &endpoint::StreamContext<'_, StorageResult, String>, _result: &endpoint::HandlerResult, _state: Option<String>) {
        match _result {
            Err(error) => _sc.error_collect(_context, error.to_string()).await,
            Ok(()) => {
                if let Some(request_id) = _state {
                    _sc.collect(_context, StorageResult { request_id, kind: "completed".into(), value: Vec::new() }).await;
                }
            }
        }
    }

}

#[derive(Clone, Default)]
pub struct GetObjectQueryDependencies;

pub async fn make_get_object_query(
    _context: servicelib::MessageContext,
    _config: servicelib::runtime::config::S3QueryEndpointConfig,
    _environment: servicelib::runtime::environment::RuntimeEnvironment,
    _dependencies: Option<GetObjectQueryDependencies>,
) -> servicelib::runtime::environment::RuntimeResult<GetObjectQuery> {
    Ok(GetObjectQuery)
}
