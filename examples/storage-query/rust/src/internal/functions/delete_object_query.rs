// User-owned business implementation. Preserve this file during merge.
use servicelib::dataquery as endpoint;

use crate::internal::types::StorageRequest;
use crate::internal::types::StorageResult;

#[derive(Clone, Default)]
pub struct DeleteObjectQuery;

#[async_trait::async_trait]
impl endpoint::s3aws::DeleteObjectHandler<String, StorageRequest, StorageResult, String> for DeleteObjectQuery {

    async fn build_request(&self, _context: servicelib::MessageContext, _sc: &endpoint::StreamContext<'_, StorageResult, String>, _state: &mut String, _value: servicelib::Payload<StorageRequest>, _client: &aws_sdk_s3::Client) -> std::result::Result<aws_sdk_s3::operation::delete_object::builders::DeleteObjectFluentBuilder, endpoint::HandlerError> {
        *_state = _value.request_id.clone();
        Ok(_client.delete_object().bucket("query-example").key(&_value.key))
    }

    async fn handle_result(&self, _context: servicelib::MessageContext, _sc: &endpoint::StreamContext<'_, StorageResult, String>, _state: &mut String, _result: &mut aws_sdk_s3::operation::delete_object::DeleteObjectOutput) -> endpoint::HandlerResult {
        let value = Vec::new();
        _sc.collect(_context, StorageResult { request_id: _state.clone(), kind: "command".into(), value }).await;
        Ok(())
    }

}

#[async_trait::async_trait]
impl endpoint::EndpointHandler<String, StorageResult, String> for DeleteObjectQuery {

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
pub struct DeleteObjectQueryDependencies;

pub async fn make_delete_object_query(
    _context: servicelib::MessageContext,
    _config: servicelib::runtime::config::S3QueryEndpointConfig,
    _environment: servicelib::runtime::environment::RuntimeEnvironment,
    _dependencies: Option<DeleteObjectQueryDependencies>,
) -> servicelib::runtime::environment::RuntimeResult<DeleteObjectQuery> {
    Ok(DeleteObjectQuery)
}
