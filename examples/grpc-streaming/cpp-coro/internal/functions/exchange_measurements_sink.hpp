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
#include <proto/measurementapi/exchange/exchange.pb.h>

#include <servicelib/runtime/common.hpp>
#include <servicelib/runtime/config/endpoint_types.hpp>
#include <servicelib/runtime/environment/environment.hpp>


namespace measurement_streams::measurement_worker::functions {

// User-owned transport mapping. The generated endpoint owns request
// correlation, cancellation, metrics and graceful shutdown.
struct ExchangeMeasurementsSink final {
  using State = std::shared_ptr<MeasurementState>;

  boost::asio::awaitable<servicelib::BeginResult<State>> beginRequest(
      servicelib::MessageContext context, auto&) const {
    co_return servicelib::BeginResult<State>{std::move(context), std::make_shared<MeasurementState>()};
  }

  boost::asio::awaitable<void> consumeMessage(
      servicelib::MessageContext context, auto& stream_context, State&,
      const measurement_streams::measurement_worker::types::Measurement& value, auto& sender,
      auto result_context) const {
    validateMeasurement(value);
    for (std::int32_t index = 1; index <= value.count; ++index) {
      ::measurementapi::exchange::ExchangeRequest request;
      request.set_id(value.id);
      request.set_count(value.count);
      request.set_index(index);
      request.set_value(index);
      co_await sender.send(std::move(request));
    }
    co_await result_context.done();
  }

  boost::asio::awaitable<void> handleResponse(
      servicelib::MessageContext context, auto& stream_context, State& state,
      const ::measurementapi::exchange::ExchangeResponse& response) const {
    std::lock_guard lock(state->mutex);
    state->aggregate.id = response.id();
    state->aggregate.count += 1;
    state->aggregate.value += response.value();
    co_return;
  }

  boost::asio::awaitable<void> endRequest(servicelib::MessageContext context, auto& stream_context, std::exception_ptr error,
                  State& state) const {
    if (!error) {
      Measurement aggregate;
      {
        std::lock_guard lock(state->mutex);
        aggregate = state->aggregate;
      }
      co_await stream_context.collect(std::move(context), std::move(aggregate));
    }
  }
};

struct ExchangeMeasurementsSinkDependencies {};

inline boost::asio::awaitable<std::unique_ptr<ExchangeMeasurementsSink>> MakeExchangeMeasurementsSink(
    servicelib::Context context, const servicelib::config::GrpcEndpointConfig& config,
    servicelib::IServiceEnvironment& environment, const ExchangeMeasurementsSinkDependencies* dependencies) {
  (void)context;
  (void)environment;
  (void)config;
  (void)dependencies;
  co_return std::make_unique<ExchangeMeasurementsSink>();
}

}  // namespace measurement_streams::measurement_worker::functions
