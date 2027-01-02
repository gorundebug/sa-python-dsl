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
#include <proto/measurementapi/upload/upload.pb.h>

#include <servicelib/runtime/common.hpp>
#include <servicelib/runtime/config/endpoint_types.hpp>
#include <servicelib/runtime/environment/environment.hpp>


namespace measurement_streams::measurement_worker::functions {

// User-owned transport mapping. The generated endpoint owns request
// correlation, cancellation, metrics and graceful shutdown.
struct UploadMeasurementsSource final {
  using State = std::shared_ptr<MeasurementState>;

  servicelib::BeginResult<State> beginRequest(
      servicelib::MessageContext context, auto&) const {
    return {std::move(context), std::make_shared<MeasurementState>()};
  }

  void consumeMessage(
      servicelib::MessageContext context, auto& stream_context, State&,
      const ::measurementapi::upload::UploadRequest& request, auto result_context,
      auto& sender) const {
    (void)sender;
    Measurement value{request.id(), request.count(), request.index(), request.value()};
    validateMeasurement(value);
    auto respond = [result_context](servicelib::MessageContext, auto&, State& state,
                                    const Measurement& reading, auto& callback_sender) mutable {
      auto result = reading;
      {
        std::lock_guard lock(state->mutex);
        ++state->received;
        state->aggregate = {result.id, state->received, 0, state->aggregate.value + result.value};
        if (state->received < result.count) return true;
        result = state->aggregate;
      }
      const bool finished = true;
      ::measurementapi::upload::UploadResponse response;
      response.set_id(result.id);
      response.set_count(result.count);
      response.set_index(result.index);
      response.set_value(result.value);
      callback_sender.send(std::move(response));
      if (finished) result_context.done();
      return true;
    };
    result_context.setResultCallback(measurementKey(value), respond);
    stream_context.collect(std::move(context), std::move(value));
  }

  std::string getMessageId(
      servicelib::MessageContext context, auto& stream_context, State&,
      const measurement_streams::measurement_worker::types::Measurement& result) const {
    return measurementKey(result);
  }

  void eof(servicelib::MessageContext, auto&, State&) const noexcept {}

  // Decides the final result: throwing fails the call, returning completes it.
  void endRequest(servicelib::MessageContext, auto&, std::exception_ptr error,
                  State&) const {
    if (error) std::rethrow_exception(error);
  }
};

struct UploadMeasurementsSourceDependencies {};

inline userver::engine::TaskWithResult<std::unique_ptr<UploadMeasurementsSource>> MakeUploadMeasurementsSource(
    servicelib::Context context, const servicelib::config::GrpcEndpointConfig& config,
    servicelib::IServiceEnvironment& environment, const UploadMeasurementsSourceDependencies* dependencies) {
  return userver::utils::Async(
      "make-upload_measurements_source", [context = std::move(context), &environment, &config, dependencies]() mutable {
        (void)context;
        (void)environment;
        (void)config;
        (void)dependencies;
        return std::make_unique<UploadMeasurementsSource>();
      });
}

}  // namespace measurement_streams::measurement_worker::functions
