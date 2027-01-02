#pragma once

#include <exception>
#include "measurement_helpers.hpp"
#include <memory>
#include <stdexcept>
#include <string>
#include <utility>
#include <variant>

#include <boost/asio/awaitable.hpp>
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

  boost::asio::awaitable<servicelib::BeginResult<State>> beginRequest(
      servicelib::MessageContext context, auto&) const {
    co_return servicelib::BeginResult<State>{std::move(context), std::make_shared<MeasurementState>()};
  }

  boost::asio::awaitable<void> consumeMessage(
      servicelib::MessageContext context, auto& stream_context, State&,
      const ::measurementapi::upload::UploadRequest& request, auto result_context,
      auto& sender) const {
    (void)sender;
    Measurement value{request.id(), request.count(), request.index(), request.value()};
    validateMeasurement(value);
    auto respond = [result_context](servicelib::MessageContext, auto&, State& state,
                                    const Measurement& reading, auto& callback_sender) mutable -> boost::asio::awaitable<bool> {
      auto result = reading;
      {
        std::lock_guard lock(state->mutex);
        ++state->received;
        state->aggregate = {result.id, state->received, 0, state->aggregate.value + result.value};
        if (state->received < result.count) co_return true;
        result = state->aggregate;
      }
      const bool finished = true;
      ::measurementapi::upload::UploadResponse response;
      response.set_id(result.id);
      response.set_count(result.count);
      response.set_index(result.index);
      response.set_value(result.value);
      co_await callback_sender.send(std::move(response));
      if (finished) result_context.done();
      co_return true;
    };
    result_context.setResultCallback(measurementKey(value), respond);
    co_await stream_context.collect(std::move(context), std::move(value));
  }

  boost::asio::awaitable<std::string> getMessageId(
      servicelib::MessageContext context, auto& stream_context, State&,
      const measurement_streams::measurement_worker::types::Measurement& result) const {
    co_return measurementKey(result);
  }

  boost::asio::awaitable<void> eof(servicelib::MessageContext, auto&, State&) const { co_return; }

  // Decides the final result: throwing fails the call, returning completes it.
  boost::asio::awaitable<void> endRequest(servicelib::MessageContext, auto&, std::exception_ptr error,
                  State&) const {
    if (error) std::rethrow_exception(error);
    co_return;
  }
};

struct UploadMeasurementsSourceDependencies {};

inline boost::asio::awaitable<std::unique_ptr<UploadMeasurementsSource>> MakeUploadMeasurementsSource(
    servicelib::Context context, const servicelib::config::GrpcEndpointConfig& config,
    servicelib::IServiceEnvironment& environment, const UploadMeasurementsSourceDependencies* dependencies) {
  (void)context;
  (void)environment;
  (void)config;
  (void)dependencies;
  co_return std::make_unique<UploadMeasurementsSource>();
}

}  // namespace measurement_streams::measurement_worker::functions
