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
#include <quoteworker/internal/types/price.hpp>

#include <servicelib/runtime/context.hpp>
#include <servicelib/runtime/common.hpp>
#include <servicelib/runtime/consumer.hpp>
#include <servicelib/runtime/base.hpp>
#include <servicelib/runtime/consumer.hpp>
#include <servicelib/runtime/config/stream_types.hpp>
#include <servicelib/runtime/environment/environment.hpp>

#include "quoteworker/internal/functions/find_acceptable_price.group.generated.hpp"


namespace supplier_quotes::quote_worker::functions {

// User-owned callable. Its operator is checked by servicelib::StreamFunction
// when the generated stream graph binds it to an operator.
struct FindAcceptablePrice final {

  bool done(servicelib::MessageContext context, const supplier_quotes::quote_worker::types::Price& value, const FindAcceptablePriceResults& results) const {
    (void)context;
    return (results.primary.ok() && results.primary.value && *results.primary.value > 0 && *results.primary.value <= value) ||
           (results.secondary.ok() && results.secondary.value && *results.secondary.value > 0 && *results.secondary.value <= value);
  }

  template <typename Output>
  void results(servicelib::MessageContext context, const supplier_quotes::quote_worker::types::Price& value, const FindAcceptablePriceResults& results, Output&& out) const {
    supplier_quotes::quote_worker::types::Price best = 0;
    for (const auto* offer : {&results.primary, &results.secondary}) {
      if (offer->ok() && offer->value && *offer->value > 0 && *offer->value <= value && (best == 0 || *offer->value < best)) best = *offer->value;
    }
    std::forward<Output>(out).out(context, best);
  }
};

struct FindAcceptablePriceDependencies {};

inline userver::engine::TaskWithResult<std::unique_ptr<FindAcceptablePrice>> MakeFindAcceptablePrice(
    servicelib::Context context, const servicelib::config::CallGroupStreamConfig& config,
    servicelib::IServiceEnvironment& environment, const FindAcceptablePriceDependencies* dependencies) {
  return userver::utils::Async(
      "make-find_acceptable_price", [context = std::move(context), config, &environment, dependencies]() mutable {
        (void)context;
        (void)environment;
        (void)dependencies;
        (void)config;
        return std::make_unique<FindAcceptablePrice>();
      });
}

}  // namespace supplier_quotes::quote_worker::functions
