#pragma once

#include <chrono>
#include <cstddef>
#include <memory>
#include <stdexcept>
#include <tuple>
#include <utility>
#include <vector>

#include <boost/asio/awaitable.hpp>
#include <quoteworker/internal/types/price.hpp>

#include <servicelib/runtime/context.hpp>
#include <servicelib/runtime/common.hpp>
#include <servicelib/runtime/consumer.hpp>
#include <servicelib/runtime/base.hpp>
#include <servicelib/runtime/config/stream_types.hpp>
#include <servicelib/runtime/environment/environment.hpp>


namespace supplier_quotes::quote_worker::functions {

// User-owned callable. Its operator is checked by servicelib::StreamFunction
// when the generated stream graph binds it to an operator.
struct PrimaryOffer final {
  template <typename Output>
  boost::asio::awaitable<void> operator()(servicelib::MessageContext context,
                  servicelib::IStream& stream,
                  const supplier_quotes::quote_worker::types::Price& value,
                  Output&& out) const {
    (void)stream;
    co_await std::forward<Output>(out).out(context, value + 2);
    co_return;
  }
};

struct PrimaryOfferDependencies {};

inline boost::asio::awaitable<std::unique_ptr<PrimaryOffer>> MakePrimaryOffer(
    servicelib::Context context, const servicelib::config::MapStreamConfig& config,
    servicelib::IServiceEnvironment& environment, const PrimaryOfferDependencies* dependencies) {
  (void)context;
  (void)environment;
  (void)dependencies;
  (void)config;
  co_return std::make_unique<PrimaryOffer>();
}

}  // namespace supplier_quotes::quote_worker::functions
