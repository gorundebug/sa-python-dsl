use crate::internal::types::Measurement;

#[derive(Default)]
pub struct MeasurementState {
    pub received: i32,
    pub aggregate: Measurement,
}

pub fn validate_measurement(value: &Measurement) -> Result<(), Box<dyn std::error::Error + Send + Sync>> {
    if value.id.is_empty() || !(1..=32).contains(&value.count) {
        return Err("Invalid measurement ID or count".into());
    }
    Ok(())
}

pub fn measurement_key(value: &Measurement) -> String {
    format!("{}:{}", value.id, value.index)
}
