// User-owned business implementation. Preserve this file during merge.
use crate::internal::types::Measurement;

#[derive(Clone, Default)]
pub struct CalibrateReading;
#[derive(Clone, Default)]
pub struct CalibrateReadingDependencies {}


impl servicelib::operators::map::MapFunction<Measurement, Measurement> for CalibrateReading {

    async fn map(&self, _context: servicelib::MessageContext, _stream: &dyn servicelib::runtime::common::Stream, _value: &Measurement, _out: &impl servicelib::runtime::collector::Collect<Measurement>) {
        _out.out(_context, Measurement { value: _value.value + 1, .._value.clone() }).await;
    }

}

pub async fn make_calibrate_reading(
    _context: servicelib::MessageContext,
    _config: servicelib::runtime::config::MapStreamConfig,
    _environment: std::sync::Arc<dyn servicelib::runtime::environment::ServiceEnvironment>,
    _dependencies: Option<CalibrateReadingDependencies>,
) -> servicelib::runtime::environment::RuntimeResult<CalibrateReading> {
    Ok(CalibrateReading)
}

