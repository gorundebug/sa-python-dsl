#pragma once

#include <chrono>
#include <cstddef>
#include <memory>
#include <stdexcept>
#include <tuple>
#include <utility>
#include <vector>

#include <userver/engine/task/task_with_result.hpp>
#include <userver/utils/async.hpp>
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
struct CorrelateConfirmation final {
  template <typename Output>
  void operator()(servicelib::MessageContext context,
                  servicelib::IStream& stream,
                  const confirmation_joins::reconciliation_worker::types::ConfirmationReference& value,
                  Output&& out) const {
    (void)stream;
    std::forward<Output>(out).out(context, servicelib::make_key_value(value, value));
  }
};

struct CorrelateConfirmationDependencies {};

inline userver::engine::TaskWithResult<std::unique_ptr<CorrelateConfirmation>> MakeCorrelateConfirmation(
    servicelib::Context context, const servicelib::config::KeyByStreamConfig& config,
    servicelib::IServiceEnvironment& environment, const CorrelateConfirmationDependencies* dependencies) {
  return userver::utils::Async(
      "make-correlate_confirmation", [context = std::move(context), config, &environment, dependencies]() mutable {
        (void)context;
        (void)environment;
        (void)dependencies;
        (void)config;
        return std::make_unique<CorrelateConfirmation>();
      });
}

}  // namespace confirmation_joins::reconciliation_worker::functions
