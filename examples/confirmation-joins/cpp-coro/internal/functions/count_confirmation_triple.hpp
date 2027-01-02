#pragma once
#include "reconciliationworker/internal/functions/log_error.hpp"

#include <chrono>
#include <cstddef>
#include <memory>
#include <stdexcept>
#include <tuple>
#include <utility>
#include <vector>

#include <boost/asio/awaitable.hpp>
#include <reconciliationworker/internal/types/confirmation_count.hpp>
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
struct CountConfirmationTriple final {
  explicit CountConfirmationTriple(servicelib::log::Logger& logger) : logger_(&logger) {}

  template <typename Values, typename Output>
  boost::asio::awaitable<bool> operator()(servicelib::MessageContext context,
                  servicelib::IStream& stream,
                  confirmation_joins::reconciliation_worker::types::ConfirmationReference& key,
                  Values& values,
                  Output&& out, std::exception_ptr error) const {
    (void)stream; (void)key;
    if (error) {
      LogError(*logger_, "confirmation storage failed", error);
      co_await std::forward<Output>(out).out(context, 0);
      co_return true;
    }
    if (std::get<0>(values).empty() || std::get<1>(values).empty() || std::get<2>(values).empty()) co_return false;
    co_await std::forward<Output>(out).out(context, 3);
    co_return true;
  }
 private:
  servicelib::log::Logger* logger_;
};

struct CountConfirmationTripleDependencies {};

inline boost::asio::awaitable<std::unique_ptr<CountConfirmationTriple>> MakeCountConfirmationTriple(
    servicelib::Context context, const servicelib::config::MultiJoinStreamConfig& config,
    servicelib::IServiceEnvironment& environment, const CountConfirmationTripleDependencies* dependencies) {
  (void)context;
  (void)environment;
  (void)dependencies;
  (void)config;
  co_return std::make_unique<CountConfirmationTriple>(environment.getLogger());
}

}  // namespace confirmation_joins::reconciliation_worker::functions
