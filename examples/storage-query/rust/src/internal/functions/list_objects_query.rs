// User-owned business implementation. Preserve this file during merge.
use servicelib::dataquery as endpoint;

use crate::internal::types::StorageRequest;
use crate::internal::types::StorageResult;

#[derive(Clone, Default)]
pub struct ListObjectsQuery;

#[async_trait::async_trait]
impl endpoint::s3aws::ListObjectsHandler<String, StorageRequest, StorageResult, String> for ListObjectsQuery {

    async fn build_request(&self, _context: servicelib::MessageContext, _sc: &endpoint::StreamContext<'_, StorageResult, String>, _state: &mut String, _value: servicelib::Payload<StorageRequest>, _client: &aws_sdk_s3::Client) -> std::result::Result<aws_sdk_s3::operation::list_objects_v2::builders::ListObjectsV2FluentBuilder, endpoint::HandlerError> {
        *_state = _value.request_id.clone();
        Ok(_client.list_objects_v2().bucket("query-example").prefix(&_value.key))
    }

    async fn handle_page(&self, _context: servicelib::MessageContext, _sc: &endpoint::StreamContext<'_, StorageResult, String>, _state: &mut String, _result: &mut aws_sdk_s3::operation::list_objects_v2::ListObjectsV2Output) -> endpoint::HandlerResult {
        let value = serde_json::to_vec(&_result.contents().iter().map(|item| serde_json::json!({"key": item.key(), "size": item.size()})).collect::<Vec<_>>())?;
        _sc.collect(_context, StorageResult { request_id: _state.clone(), kind: "page".into(), value }).await;
        Ok(())
    }

}

#[async_trait::async_trait]
impl endpoint::EndpointHandler<String, StorageResult, String> for ListObjectsQuery {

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
pub struct ListObjectsQueryDependencies;

pub async fn make_list_objects_query(
    _context: servicelib::MessageContext,
    _config: servicelib::runtime::config::S3QueryEndpointConfig,
    _environment: servicelib::runtime::environment::RuntimeEnvironment,
    _dependencies: Option<ListObjectsQueryDependencies>,
) -> servicelib::runtime::environment::RuntimeResult<ListObjectsQuery> {
    Ok(ListObjectsQuery)
}
