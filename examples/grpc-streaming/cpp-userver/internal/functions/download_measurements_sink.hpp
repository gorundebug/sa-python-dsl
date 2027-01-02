#pragma once

#include <exception>
#include "measurement_helpers.hpp"
#include <memory>
#include <stdexcept>
#include <string>
#include <utility>
#include <variant>

#include <userver/engine/task/task_with_result.hpp>
#include <userver/utils/async.hpp>
#include <measurementworker/internal/types/measurement.hpp>
#include <proto/measurementapi/download/download.pb.h>

#include <servicelib/runtime/common.hpp>
#include <servicelib/runtime/config/endpoint_types.hpp>
#include <servicelib/runtime/environment/environment.hpp>


namespace measurement_streams::measurement_worker::functions {

// User-owned transport mapping. The generated endpoint owns request
// correlation, cancellation, metrics and graceful shutdown.
struct DownloadMeasurementsSink final {
  using State = std::shared_ptr<MeasurementState>;

  servicelib::BeginResult<State> beginRequest(
      servicelib::MessageContext context, auto&) const {
    return {std::move(context), std::make_shared<MeasurementState>()};
  }

  void consumeMessage(
      servicelib::MessageContext context, auto& stream_context, State&,
      const measurement_streams::measurement_worker::types::Measurement& value, auto& sender,
      auto result_context) const {
    validateMeasurement(value);
    ::measurementapi::download::DownloadRequest request;
    request.set_id(value.id);
    request.set_count(value.count);
    sender.send(std::move(request));
    result_context.done();
  }

  void handleResponse(
      servicelib::MessageContext context, auto& stream_context, State& state,
      const ::measurementapi::download::DownloadResponse& response) const {
    std::lock_guard lock(state->mutex);
    state->aggregate.id = response.id();
    state->aggregate.count += 1;
    state->aggregate.value += response.value();
  }

  void endRequest(servicelib::MessageContext context, auto& stream_context, std::exception_ptr error,
                  State& state) const noexcept {
    if (!error) {
      Measurement aggregate;
      {
        std::lock_guard lock(state->mutex);
        aggregate = state->aggregate;
      }
      stream_context.collect(std::move(context), std::move(aggregate));
    }
  }
};

struct DownloadMeasurementsSinkDependencies {};

inline userver::engine::TaskWithResult<std::unique_ptr<DownloadMeasurementsSink>> MakeDownloadMeasurementsSink(
    servicelib::Context context, const servicelib::config::GrpcEndpointConfig& config,
    servicelib::IServiceEnvironment& environment, const DownloadMeasurementsSinkDependencies* dependencies) {
  return userver::utils::Async(
      "make-download_measurements_sink", [context = std::move(context), &environment, &config, dependencies]() mutable {
        (void)context;
        (void)environment;
        (void)config;
        (void)dependencies;
        return std::make_unique<DownloadMeasurementsSink>();
      });
}

}  // namespace measurement_streams::measurement_worker::functions
