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


namespace supplier_quotes::quote_worker::functions {

// User-owned callable. Its operator is checked by servicelib::StreamFunction
// when the generated stream graph binds it to an operator.
struct SecondaryOffer final {
  template <typename Output>
  void operator()(servicelib::MessageContext context,
                  servicelib::IStream& stream,
                  const supplier_quotes::quote_worker::types::Price& value,
                  Output&& out) const {
    (void)stream;
    std::forward<Output>(out).out(context, value - 1);
  }
};

struct SecondaryOfferDependencies {};

inline userver::engine::TaskWithResult<std::unique_ptr<SecondaryOffer>> MakeSecondaryOffer(
    servicelib::Context context, const servicelib::config::MapStreamConfig& config,
    servicelib::IServiceEnvironment& environment, const SecondaryOfferDependencies* dependencies) {
  return userver::utils::Async(
      "make-secondary_offer", [context = std::move(context), config, &environment, dependencies]() mutable {
        (void)context;
        (void)environment;
        (void)dependencies;
        (void)config;
        return std::make_unique<SecondaryOffer>();
      });
}

}  // namespace supplier_quotes::quote_worker::functions
