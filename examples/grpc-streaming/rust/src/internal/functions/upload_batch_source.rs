// User-owned business implementation. Preserve this file during merge.
use servicelib::datasource::grpc as endpoint;

use crate::internal::types::Measurement;
#[path = "measurement_helpers.rs"]
mod measurement_helpers;
use measurement_helpers::{MeasurementState, validate_measurement, measurement_key};
use measurement_api::measurementapi::uploadbatch::{UploadBatchRequest, UploadBatchResponse};

#[derive(Clone, Default)]
pub struct UploadBatchSource;
#[derive(Clone, Default)]
pub struct UploadBatchSourceDependencies {}

#[async_trait::async_trait]
impl endpoint::EndpointHandler<(), measurement_api::measurementapi::uploadbatch::UploadBatchRequest, measurement_api::measurementapi::uploadbatch::UploadBatchResponse, Measurement, Measurement, Measurement> for UploadBatchSource {

    async fn begin_request(&self, _context: servicelib::MessageContext, _stream: endpoint::StreamContext<Measurement, Measurement, Measurement>) -> Result<(servicelib::MessageContext, ()), endpoint::HandlerError> {
        Ok((_context, ()))
    }

    async fn consume_message(&self, _context: servicelib::MessageContext, _stream: endpoint::StreamContext<Measurement, Measurement, Measurement>, _state: std::sync::Arc<tokio::sync::Mutex<()>>, _request: measurement_api::measurementapi::uploadbatch::UploadBatchRequest, _result: std::sync::Arc<endpoint::ResultContext<(), Measurement, measurement_api::measurementapi::uploadbatch::UploadBatchResponse, Measurement, Measurement>>, _sender: std::sync::Arc<dyn endpoint::Sender<measurement_api::measurementapi::uploadbatch::UploadBatchResponse>>) -> endpoint::HandlerResult<servicelib::MessageContext> {
        let value = Measurement { id: _request.id, count: _request.count, index: _request.index, value: _request.value };
        validate_measurement(&value)?;
        let completion = _result.clone();
        let respond: endpoint::ResultCallback<(), Measurement, UploadBatchResponse, Measurement, Measurement> = std::sync::Arc::new(move |context, _stream, state, reading, sender| {
            let completion = completion.clone();
            Box::pin(async move {
                let mut result = (*reading).clone();
                let finished = true;
                if let Err(error) = sender.send(context, UploadBatchResponse { id: result.id, count: result.count, index: result.index, value: result.value }).await {
                    tracing::error!(%error, "failed to send measurement");
                }
                if finished { completion.done(); }
                true
            })
        });
        _result.set_result_callback(measurement_key(&value), respond);
        _stream.collect(_context.clone(), value).await;
        Ok(_context)
    }

    async fn get_message_id(&self, _context: &servicelib::MessageContext, _stream: &endpoint::StreamContext<Measurement, Measurement, Measurement>, _state: std::sync::Arc<tokio::sync::Mutex<()>>, _value: &Measurement) -> String {
        measurement_key(_value)
    }

    async fn eof(&self, _context: servicelib::MessageContext, _stream: endpoint::StreamContext<Measurement, Measurement, Measurement>, _state: std::sync::Arc<tokio::sync::Mutex<()>>) {
        // The expected count controls completion of this RPC.
    }

    async fn end_request(&self, _context: servicelib::MessageContext, _stream: endpoint::StreamContext<Measurement, Measurement, Measurement>, _result: &endpoint::HandlerResult, _state: std::sync::Arc<tokio::sync::Mutex<()>>) -> endpoint::HandlerResult {
        _result.as_ref().map(|_| ()).map_err(|error| error.to_string().into())
    }

}

pub async fn make_upload_batch_source(
    _context: servicelib::MessageContext,
    _config: servicelib::runtime::config::GrpcEndpointConfig,
    _environment: std::sync::Arc<dyn servicelib::runtime::environment::ServiceEnvironment>,
    _dependencies: Option<UploadBatchSourceDependencies>,
) -> servicelib::runtime::environment::RuntimeResult<UploadBatchSource> {
    Ok(UploadBatchSource)
}

