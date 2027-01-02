// User-owned business implementation. Preserve this file during merge.
use servicelib::datasource::grpc as endpoint;

use crate::internal::types::Measurement;
#[path = "measurement_helpers.rs"]
mod measurement_helpers;
use measurement_helpers::{MeasurementState, validate_measurement, measurement_key};
use measurement_api::measurementapi::exchange::{ExchangeRequest, ExchangeResponse};

#[derive(Clone, Default)]
pub struct ExchangeMeasurementsSource;
#[derive(Clone, Default)]
pub struct ExchangeMeasurementsSourceDependencies {}

#[async_trait::async_trait]
impl endpoint::EndpointHandler<MeasurementState, measurement_api::measurementapi::exchange::ExchangeRequest, measurement_api::measurementapi::exchange::ExchangeResponse, Measurement, Measurement, Measurement> for ExchangeMeasurementsSource {

    async fn begin_request(&self, _context: servicelib::MessageContext, _stream: endpoint::StreamContext<Measurement, Measurement, Measurement>) -> Result<(servicelib::MessageContext, MeasurementState), endpoint::HandlerError> {
        Ok((_context, MeasurementState::default()))
    }

    async fn consume_message(&self, _context: servicelib::MessageContext, _stream: endpoint::StreamContext<Measurement, Measurement, Measurement>, _state: std::sync::Arc<tokio::sync::Mutex<MeasurementState>>, _request: measurement_api::measurementapi::exchange::ExchangeRequest, _result: std::sync::Arc<endpoint::ResultContext<MeasurementState, Measurement, measurement_api::measurementapi::exchange::ExchangeResponse, Measurement, Measurement>>, _sender: std::sync::Arc<dyn endpoint::Sender<measurement_api::measurementapi::exchange::ExchangeResponse>>) -> endpoint::HandlerResult<servicelib::MessageContext> {
        let value = Measurement { id: _request.id, count: _request.count, index: _request.index, value: _request.value };
        validate_measurement(&value)?;
        let completion = _result.clone();
        let respond: endpoint::ResultCallback<MeasurementState, Measurement, ExchangeResponse, Measurement, Measurement> = std::sync::Arc::new(move |context, _stream, state, reading, sender| {
            let completion = completion.clone();
            Box::pin(async move {
                let mut result = (*reading).clone();
                let finished = {
                    let mut state = state.lock().await;
                    state.received += 1;
                    state.received == result.count
                };
                if let Err(error) = sender.send(context, ExchangeResponse { id: result.id, count: result.count, index: result.index, value: result.value }).await {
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

pub async fn make_exchange_measurements_source(
    _context: servicelib::MessageContext,
    _config: servicelib::runtime::config::GrpcEndpointConfig,
    _environment: std::sync::Arc<dyn servicelib::runtime::environment::ServiceEnvironment>,
    _dependencies: Option<ExchangeMeasurementsSourceDependencies>,
) -> servicelib::runtime::environment::RuntimeResult<ExchangeMeasurementsSource> {
    Ok(ExchangeMeasurementsSource)
}

