#pragma once
#include <measurementworker/internal/types/measurement.hpp>
#include <mutex>
#include <stdexcept>

namespace measurement_streams::measurement_worker::functions {
using types::Measurement;

struct MeasurementState {
  std::mutex mutex;
  std::int32_t received{};
  Measurement aggregate;
};

inline void validateMeasurement(const Measurement& value) {
  if (value.id.empty() || value.count < 1 || value.count > 32)
    throw std::invalid_argument("Invalid measurement ID or count");
}

inline std::string measurementKey(const Measurement& value) {
  return value.id + ":" + std::to_string(value.index);
}
}
