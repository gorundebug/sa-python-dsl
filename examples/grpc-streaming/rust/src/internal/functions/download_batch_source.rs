// User-owned business implementation. Preserve this file during merge.
use servicelib::datasource::grpc as endpoint;

use crate::internal::types::Measurement;
#[path = "measurement_helpers.rs"]
mod measurement_helpers;
use measurement_helpers::{MeasurementState, validate_measurement, measurement_key};
use measurement_api::measurementapi::downloadbatch::{DownloadBatchRequest, DownloadBatchResponse};

#[derive(Clone, Default)]
pub struct DownloadBatchSource;
#[derive(Clone, Default)]
pub struct DownloadBatchSourceDependencies {}

#[async_trait::async_trait]
impl endpoint::EndpointHandler<(), measurement_api::measurementapi::downloadbatch::DownloadBatchRequest, measurement_api::measurementapi::downloadbatch::DownloadBatchResponse, Measurement, Measurement, Measurement> for DownloadBatchSource {

    async fn begin_request(&self, _context: servicelib::MessageContext, _stream: endpoint::StreamContext<Measurement, Measurement, Measurement>) -> Result<(servicelib::MessageContext, ()), endpoint::HandlerError> {
        Ok((_context, ()))
    }

    async fn consume_message(&self, _context: servicelib::MessageContext, _stream: endpoint::StreamContext<Measurement, Measurement, Measurement>, _state: std::sync::Arc<tokio::sync::Mutex<()>>, _request: measurement_api::measurementapi::downloadbatch::DownloadBatchRequest, _result: std::sync::Arc<endpoint::ResultContext<(), Measurement, measurement_api::measurementapi::downloadbatch::DownloadBatchResponse, Measurement, Measurement>>, _sender: std::sync::Arc<dyn endpoint::Sender<measurement_api::measurementapi::downloadbatch::DownloadBatchResponse>>) -> endpoint::HandlerResult<servicelib::MessageContext> {
        let value = Measurement { id: _request.id, count: _request.count, index: _request.index, value: _request.value };
        validate_measurement(&value)?;
        let completion = _result.clone();
        let respond: endpoint::ResultCallback<(), Measurement, DownloadBatchResponse, Measurement, Measurement> = std::sync::Arc::new(move |context, _stream, state, reading, sender| {
            let completion = completion.clone();
            Box::pin(async move {
                let mut result = (*reading).clone();
                let finished = true;
                if let Err(error) = sender.send(context, DownloadBatchResponse { id: result.id, count: result.count, index: result.index, value: result.value }).await {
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

pub async fn make_download_batch_source(
    _context: servicelib::MessageContext,
    _config: servicelib::runtime::config::GrpcEndpointConfig,
    _environment: std::sync::Arc<dyn servicelib::runtime::environment::ServiceEnvironment>,
    _dependencies: Option<DownloadBatchSourceDependencies>,
) -> servicelib::runtime::environment::RuntimeResult<DownloadBatchSource> {
    Ok(DownloadBatchSource)
}

