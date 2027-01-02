#pragma once

#include <chrono>
#include <cstddef>
#include <memory>
#include <stdexcept>
#include <tuple>
#include <utility>
#include <vector>

#include <boost/asio/awaitable.hpp>
#include <reconciliationworker/internal/types/confirmation_reference.hpp>

#include <servicelib/runtime/context.hpp>
#include <servicelib/runtime/common.hpp>
#include <servicelib/runtime/consumer.hpp>
#include <servicelib/runtime/base.hpp>
#include <servicelib/runtime/config/stream_types.hpp>
#include <servicelib/runtime/environment/environment.hpp>


namespace confirmation_joins::reconciliation_worker::functions {

// User-owned callable. Its operator is checked by servicelib::StreamFunction
// when the generated stream graph binds it to an operator.
struct CorrelateConfirmation final {
  template <typename Output>
  boost::asio::awaitable<void> operator()(servicelib::MessageContext context,
                  servicelib::IStream& stream,
                  const confirmation_joins::reconciliation_worker::types::ConfirmationReference& value,
                  Output&& out) const {
    (void)stream;
    co_await std::forward<Output>(out).out(context, servicelib::make_key_value(value, value));
    co_return;
  }
};

struct CorrelateConfirmationDependencies {};

inline boost::asio::awaitable<std::unique_ptr<CorrelateConfirmation>> MakeCorrelateConfirmation(
    servicelib::Context context, const servicelib::config::KeyByStreamConfig& config,
    servicelib::IServiceEnvironment& environment, const CorrelateConfirmationDependencies* dependencies) {
  (void)context;
  (void)environment;
  (void)dependencies;
  (void)config;
  co_return std::make_unique<CorrelateConfirmation>();
}

}  // namespace confirmation_joins::reconciliation_worker::functions
