#pragma once
#include "reconciliationworker/internal/functions/log_error.hpp"

#include <chrono>
#include <cstddef>
#include <memory>
#include <stdexcept>
#include <tuple>
#include <utility>
#include <vector>

#include <userver/engine/task/task_with_result.hpp>
#include <userver/utils/async.hpp>
#include <reconciliationworker/internal/types/confirmation_count.hpp>
#include <reconciliationworker/internal/types/confirmation_reference.hpp>

#include <servicelib/runtime/context.hpp>
#include <servicelib/runtime/common.hpp>
#include <servicelib/runtime/consumer.hpp>
#include <servicelib/runtime/base.hpp>
#include <servicelib/runtime/consumer.hpp>
#include <servicelib/runtime/config/stream_types.hpp>
#include <servicelib/runtime/environment/environment.hpp>


namespace confirmation_joins::reconciliation_worker::functions {

// User-owned callable. Its operator is checked by servicelib::StreamFunction
// when the generated stream graph binds it to an operator.
struct CountConfirmationPair final {
  explicit CountConfirmationPair(servicelib::log::Logger& logger) : logger_(&logger) {}

  template <typename Output>
  bool operator()(servicelib::MessageContext context,
                  servicelib::IStream& stream,
                  confirmation_joins::reconciliation_worker::types::ConfirmationReference& key,
                  std::pair<std::vector<confirmation_joins::reconciliation_worker::types::ConfirmationReference>,
                            std::vector<confirmation_joins::reconciliation_worker::types::ConfirmationReference>>& values,
                  Output&& out, std::exception_ptr error) const {
    (void)stream; (void)key;
    if (error) {
      LogError(*logger_, "confirmation storage failed", error);
      std::forward<Output>(out).out(context, 0);
      return true;
    }
    const auto count = static_cast<confirmation_joins::reconciliation_worker::types::ConfirmationCount>(!values.first.empty()) + static_cast<confirmation_joins::reconciliation_worker::types::ConfirmationCount>(!values.second.empty());
    std::forward<Output>(out).out(context, count);
    return count == 2;
  }
 private:
  servicelib::log::Logger* logger_;
};

struct CountConfirmationPairDependencies {};

inline userver::engine::TaskWithResult<std::unique_ptr<CountConfirmationPair>> MakeCountConfirmationPair(
    servicelib::Context context, const servicelib::config::JoinStreamConfig& config,
    servicelib::IServiceEnvironment& environment, const CountConfirmationPairDependencies* dependencies) {
  return userver::utils::Async(
      "make-count_confirmation_pair", [context = std::move(context), config, &environment, dependencies]() mutable {
        (void)context;
        (void)environment;
        (void)dependencies;
        (void)config;
        return std::make_unique<CountConfirmationPair>(environment.getLogger());
      });
}

}  // namespace confirmation_joins::reconciliation_worker::functions
