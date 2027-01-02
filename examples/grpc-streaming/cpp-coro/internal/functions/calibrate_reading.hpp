#pragma once

#include <chrono>
#include <cstddef>
#include <memory>
#include <stdexcept>
#include <tuple>
#include <utility>
#include <vector>

#include <boost/asio/awaitable.hpp>
#include <measurementworker/internal/types/measurement.hpp>

#include <servicelib/runtime/context.hpp>
#include <servicelib/runtime/common.hpp>
#include <servicelib/runtime/consumer.hpp>
#include <servicelib/runtime/base.hpp>
#include <servicelib/runtime/config/stream_types.hpp>
#include <servicelib/runtime/environment/environment.hpp>


namespace measurement_streams::measurement_worker::functions {

// User-owned callable. Its operator is checked by servicelib::StreamFunction
// when the generated stream graph binds it to an operator.
struct CalibrateReading final {
  template <typename Output>
  boost::asio::awaitable<void> operator()(servicelib::MessageContext context,
                  servicelib::IStream& stream,
                  const measurement_streams::measurement_worker::types::Measurement& value,
                  Output&& out) const {
    (void)context;
    (void)stream;
    auto result = value;
    ++result.value;
    co_await out.out(std::move(context), std::move(result));
    co_return;
  }
};

struct CalibrateReadingDependencies {};

inline boost::asio::awaitable<std::unique_ptr<CalibrateReading>> MakeCalibrateReading(
    servicelib::Context context, const servicelib::config::MapStreamConfig& config,
    servicelib::IServiceEnvironment& environment, const CalibrateReadingDependencies* dependencies) {
  (void)context;
  (void)environment;
  (void)dependencies;
  (void)config;
  co_return std::make_unique<CalibrateReading>();
}

}  // namespace measurement_streams::measurement_worker::functions
