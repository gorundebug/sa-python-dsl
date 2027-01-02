// User-owned business implementation. Preserve this file during merge.
use servicelib::datasink::grpc as endpoint;

use crate::internal::types::Measurement;
#[path = "measurement_helpers.rs"]
mod measurement_helpers;
use measurement_helpers::{MeasurementState, validate_measurement, measurement_key};
use measurement_api::measurementapi::upload::{UploadRequest, UploadResponse};

#[derive(Clone, Default)]
pub struct UploadMeasurementsSink;
#[derive(Clone, Default)]
pub struct UploadMeasurementsSinkDependencies {}

#[async_trait::async_trait]
impl endpoint::EndpointHandler<MeasurementState, measurement_api::measurementapi::upload::UploadRequest, measurement_api::measurementapi::upload::UploadResponse, Measurement, Measurement, String> for UploadMeasurementsSink {

    async fn begin_request(&self, _context: servicelib::MessageContext, _stream: endpoint::StreamContext<Measurement, Measurement, String>) -> Result<(servicelib::MessageContext, MeasurementState), endpoint::HandlerError> {
        Ok((_context, MeasurementState::default()))
    }

    async fn handle_response(&self, _context: servicelib::MessageContext, _stream: endpoint::StreamContext<Measurement, Measurement, String>, _state: std::sync::Arc<tokio::sync::Mutex<MeasurementState>>, _response: measurement_api::measurementapi::upload::UploadResponse) -> endpoint::HandlerResult {
        let mut state = _state.lock().await;
        state.aggregate.id = _response.id;
        state.aggregate.count += _response.count;
        state.aggregate.value += _response.value;
        Ok(())
    }

    async fn consume_message(&self, _context: servicelib::MessageContext, _stream: endpoint::StreamContext<Measurement, Measurement, String>, _state: std::sync::Arc<tokio::sync::Mutex<MeasurementState>>, _value: servicelib::Payload<Measurement>, _sender: &dyn endpoint::Sender<measurement_api::measurementapi::upload::UploadRequest>, _result: endpoint::ResultContext) -> endpoint::HandlerResult {
        validate_measurement(&_value)?;
        for index in 1..=_value.count {
            _sender.send(_context.clone(), UploadRequest { id: _value.id.clone(), count: _value.count, index, value: index }).await?;
        }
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

pub async fn make_upload_measurements_sink(
    _context: servicelib::MessageContext,
    _config: servicelib::runtime::config::GrpcEndpointConfig,
    _environment: std::sync::Arc<dyn servicelib::runtime::environment::ServiceEnvironment>,
    _dependencies: Option<UploadMeasurementsSinkDependencies>,
) -> servicelib::runtime::environment::RuntimeResult<UploadMeasurementsSink> {
    Ok(UploadMeasurementsSink)
}

