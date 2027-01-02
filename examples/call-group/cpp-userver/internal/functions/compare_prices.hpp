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

#include "quoteworker/internal/functions/compare_prices.group.generated.hpp"


namespace supplier_quotes::quote_worker::functions {

// User-owned callable. Its operator is checked by servicelib::StreamFunction
// when the generated stream graph binds it to an operator.
struct ComparePrices final {

  template <typename Output>
  void results(servicelib::MessageContext context, const supplier_quotes::quote_worker::types::Price& value, const ComparePricesResults& results, Output&& out) const {
    (void)value;
    supplier_quotes::quote_worker::types::Price best = 0;
    for (const auto* offer : {&results.primary, &results.secondary}) {
      if (offer->ok() && offer->value && *offer->value > 0 && (best == 0 || *offer->value < best)) best = *offer->value;
    }
    std::forward<Output>(out).out(context, best);
  }
};

struct ComparePricesDependencies {};

inline userver::engine::TaskWithResult<std::unique_ptr<ComparePrices>> MakeComparePrices(
    servicelib::Context context, const servicelib::config::CallGroupStreamConfig& config,
    servicelib::IServiceEnvironment& environment, const ComparePricesDependencies* dependencies) {
  return userver::utils::Async(
      "make-compare_prices", [context = std::move(context), config, &environment, dependencies]() mutable {
        (void)context;
        (void)environment;
        (void)dependencies;
        (void)config;
        return std::make_unique<ComparePrices>();
      });
}

}  // namespace supplier_quotes::quote_worker::functions
