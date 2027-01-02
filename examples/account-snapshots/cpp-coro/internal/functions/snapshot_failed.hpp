#pragma once

#include <chrono>
#include <cstddef>
#include <memory>
#include <stdexcept>
#include <tuple>
#include <utility>
#include <vector>

#include <boost/asio/awaitable.hpp>
#include <snapshotworker/internal/types/balance_snapshot.hpp>
#include <snapshotworker/internal/types/snapshot_failure.hpp>

#include <servicelib/runtime/context.hpp>
#include <servicelib/runtime/common.hpp>
#include <servicelib/runtime/consumer.hpp>
#include <servicelib/runtime/base.hpp>
#include <servicelib/runtime/config/stream_types.hpp>
#include <servicelib/runtime/environment/environment.hpp>


namespace account_snapshots::snapshot_worker::functions {

// User-owned callable. Its operator is checked by servicelib::StreamFunction
// when the generated stream graph binds it to an operator.
struct SnapshotFailed final {
  template <typename Output>
  boost::asio::awaitable<void> operator()(servicelib::MessageContext context,
                  servicelib::IStream& stream,
                  const std::exception_ptr& value,
                  Output&& out) const {
    (void)stream;
    types::BalanceSnapshot result;
    try { std::rethrow_exception(value); }
    catch (const std::exception& error) { result.failure = error.what(); }
    co_await out.out(std::move(context), std::move(result));
    co_return;
  }
};

struct SnapshotFailedDependencies {};

inline boost::asio::awaitable<std::unique_ptr<SnapshotFailed>> MakeSnapshotFailed(
    servicelib::Context context, const servicelib::config::MapStreamConfig& config,
    servicelib::IServiceEnvironment& environment, const SnapshotFailedDependencies* dependencies) {
  (void)context;
  (void)environment;
  (void)dependencies;
  (void)config;
  co_return std::make_unique<SnapshotFailed>();
}

}  // namespace account_snapshots::snapshot_worker::functions
