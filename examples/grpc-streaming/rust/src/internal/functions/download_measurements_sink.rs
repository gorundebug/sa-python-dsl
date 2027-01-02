// User-owned business implementation. Preserve this file during merge.
use servicelib::datasink::grpc as endpoint;

use crate::internal::types::Measurement;
#[path = "measurement_helpers.rs"]
mod measurement_helpers;
use measurement_helpers::{MeasurementState, validate_measurement, measurement_key};
use measurement_api::measurementapi::download::{DownloadRequest, DownloadResponse};

#[derive(Clone, Default)]
pub struct DownloadMeasurementsSink;
#[derive(Clone, Default)]
pub struct DownloadMeasurementsSinkDependencies {}

#[async_trait::async_trait]
impl endpoint::EndpointHandler<MeasurementState, measurement_api::measurementapi::download::DownloadRequest, measurement_api::measurementapi::download::DownloadResponse, Measurement, Measurement, String> for DownloadMeasurementsSink {

    async fn begin_request(&self, _context: servicelib::MessageContext, _stream: endpoint::StreamContext<Measurement, Measurement, String>) -> Result<(servicelib::MessageContext, MeasurementState), endpoint::HandlerError> {
        Ok((_context, MeasurementState::default()))
    }

    async fn handle_response(&self, _context: servicelib::MessageContext, _stream: endpoint::StreamContext<Measurement, Measurement, String>, _state: std::sync::Arc<tokio::sync::Mutex<MeasurementState>>, _response: measurement_api::measurementapi::download::DownloadResponse) -> endpoint::HandlerResult {
        let mut state = _state.lock().await;
        state.aggregate.id = _response.id;
        state.aggregate.count += 1;
        state.aggregate.value += _response.value;
        Ok(())
    }

    async fn consume_message(&self, _context: servicelib::MessageContext, _stream: endpoint::StreamContext<Measurement, Measurement, String>, _state: std::sync::Arc<tokio::sync::Mutex<MeasurementState>>, _value: servicelib::Payload<Measurement>, _sender: &dyn endpoint::Sender<measurement_api::measurementapi::download::DownloadRequest>, _result: endpoint::ResultContext) -> endpoint::HandlerResult {
        validate_measurement(&_value)?;
        _sender.send(_context.clone(), DownloadRequest { id: _value.id.clone(), count: _value.count, index: 0, value: 0 }).await?;
        _result.done();
        Ok(())
    }

    async fn end_request(&self, _context: servicelib::MessageContext, _stream: endpoint::StreamContext<Measurement, Measurement, String>, _result: &endpoint::HandlerResult, _state: std::sync::Arc<tokio::sync::Mutex<MeasurementState>>) {
        if _result.is_ok() {
            let aggregate = _state.lock().await.aggregate.clone();
            _stream.collect(_context, aggregate).await;
        }
    }

}

pub async fn make_download_measurements_sink(
    _context: servicelib::MessageContext,
    _config: servicelib::runtime::config::GrpcEndpointConfig,
    _environment: std::sync::Arc<dyn servicelib::runtime::environment::ServiceEnvironment>,
    _dependencies: Option<DownloadMeasurementsSinkDependencies>,
) -> servicelib::runtime::environment::RuntimeResult<DownloadMeasurementsSink> {
    Ok(DownloadMeasurementsSink)
}

