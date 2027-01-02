// User-owned business implementation. Preserve this file during merge.
use servicelib::datasource::grpc as endpoint;

use crate::internal::types::Measurement;
#[path = "measurement_helpers.rs"]
mod measurement_helpers;
use measurement_helpers::{MeasurementState, validate_measurement, measurement_key};
use measurement_api::measurementapi::download::{DownloadRequest, DownloadResponse};

#[derive(Clone, Default)]
pub struct DownloadMeasurementsSource;
#[derive(Clone, Default)]
pub struct DownloadMeasurementsSourceDependencies {}

#[async_trait::async_trait]
impl endpoint::EndpointHandler<MeasurementState, measurement_api::measurementapi::download::DownloadRequest, measurement_api::measurementapi::download::DownloadResponse, Measurement, Measurement, Measurement> for DownloadMeasurementsSource {

    async fn begin_request(&self, _context: servicelib::MessageContext, _stream: endpoint::StreamContext<Measurement, Measurement, Measurement>) -> Result<(servicelib::MessageContext, MeasurementState), endpoint::HandlerError> {
        Ok((_context, MeasurementState::default()))
    }

    async fn consume_message(&self, _context: servicelib::MessageContext, _stream: endpoint::StreamContext<Measurement, Measurement, Measurement>, _state: std::sync::Arc<tokio::sync::Mutex<MeasurementState>>, _request: measurement_api::measurementapi::download::DownloadRequest, _result: std::sync::Arc<endpoint::ResultContext<MeasurementState, Measurement, measurement_api::measurementapi::download::DownloadResponse, Measurement, Measurement>>, _sender: std::sync::Arc<dyn endpoint::Sender<measurement_api::measurementapi::download::DownloadResponse>>) -> endpoint::HandlerResult<servicelib::MessageContext> {
        let value = Measurement { id: _request.id, count: _request.count, index: _request.index, value: _request.value };
        validate_measurement(&value)?;
        let completion = _result.clone();
        let respond: endpoint::ResultCallback<MeasurementState, Measurement, DownloadResponse, Measurement, Measurement> = std::sync::Arc::new(move |context, _stream, state, reading, sender| {
            let completion = completion.clone();
            Box::pin(async move {
                let mut result = (*reading).clone();
                let finished = {
                    let mut state = state.lock().await;
                    state.received += 1;
                    state.received == result.count
                };
                if let Err(error) = sender.send(context, DownloadResponse { id: result.id, count: result.count, index: result.index, value: result.value }).await {
                    tracing::error!(%error, "failed to send measurement");
                }
                if finished { completion.done(); }
                true
            })
        });
        for index in 1..=value.count {
            let reading = Measurement { id: value.id.clone(), count: value.count, index, value: index };
            _result.set_result_callback(measurement_key(&reading), respond.clone());
            _stream.collect(_context.clone(), reading).await;
        }
        Ok(_context)
    }

    async fn get_message_id(&self, _context: &servicelib::MessageContext, _stream: &endpoint::StreamContext<Measurement, Measurement, Measurement>, _state: std::sync::Arc<tokio::sync::Mutex<MeasurementState>>, _value: &Measurement) -> String {
        measurement_key(_value)
    }

    async fn eof(&self, _context: servicelib::MessageContext, _stream: endpoint::StreamContext<Measurement, Measurement, Measurement>, _state: std::sync::Arc<tokio::sync::Mutex<MeasurementState>>) {
        // The expected count controls completion of this RPC.
    }

    async fn end_request(&self, _context: servicelib::MessageContext, _stream: endpoint::StreamContext<Measurement, Measurement, Measurement>, _result: &endpoint::HandlerResult, _state: std::sync::Arc<tokio::sync::Mutex<MeasurementState>>) -> endpoint::HandlerResult {
        _result.as_ref().map(|_| ()).map_err(|error| error.to_string().into())
    }

}

pub async fn make_download_measurements_source(
    _context: servicelib::MessageContext,
    _config: servicelib::runtime::config::GrpcEndpointConfig,
    _environment: std::sync::Arc<dyn servicelib::runtime::environment::ServiceEnvironment>,
    _dependencies: Option<DownloadMeasurementsSourceDependencies>,
) -> servicelib::runtime::environment::RuntimeResult<DownloadMeasurementsSource> {
    Ok(DownloadMeasurementsSource)
}

