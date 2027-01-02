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
struct CountConfirmationPair final {
  explicit CountConfirmationPair(servicelib::log::Logger& logger) : logger_(&logger) {}

  template <typename Output>
  boost::asio::awaitable<bool> operator()(servicelib::MessageContext context,
                  servicelib::IStream& stream,
                  confirmation_joins::reconciliation_worker::types::ConfirmationReference& key,
                  std::pair<std::vector<confirmation_joins::reconciliation_worker::types::ConfirmationReference>,
                            std::vector<confirmation_joins::reconciliation_worker::types::ConfirmationReference>>& values,
                  Output&& out, std::exception_ptr error) const {
    (void)stream; (void)key;
    if (error) {
      LogError(*logger_, "confirmation storage failed", error);
      co_await std::forward<Output>(out).out(context, 0);
      co_return true;
    }
    const auto count = static_cast<confirmation_joins::reconciliation_worker::types::ConfirmationCount>(!values.first.empty()) + static_cast<confirmation_joins::reconciliation_worker::types::ConfirmationCount>(!values.second.empty());
    co_await std::forward<Output>(out).out(context, count);
    co_return count == 2;
  }
 private:
  servicelib::log::Logger* logger_;
};

struct CountConfirmationPairDependencies {};

inline boost::asio::awaitable<std::unique_ptr<CountConfirmationPair>> MakeCountConfirmationPair(
    servicelib::Context context, const servicelib::config::JoinStreamConfig& config,
    servicelib::IServiceEnvironment& environment, const CountConfirmationPairDependencies* dependencies) {
  (void)context;
  (void)environment;
  (void)dependencies;
  (void)config;
  co_return std::make_unique<CountConfirmationPair>(environment.getLogger());
}

}  // namespace confirmation_joins::reconciliation_worker::functions
