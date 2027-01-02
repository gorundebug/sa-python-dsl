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
#include <snapshotworker/internal/types/balance_snapshot.hpp>
#include <snapshotworker/internal/types/snapshot_failure.hpp>

#include <servicelib/runtime/context.hpp>
#include <servicelib/runtime/common.hpp>
#include <servicelib/runtime/consumer.hpp>
#include <servicelib/runtime/base.hpp>
#include <servicelib/runtime/consumer.hpp>
#include <servicelib/runtime/config/stream_types.hpp>
#include <servicelib/runtime/environment/environment.hpp>


namespace account_snapshots::snapshot_worker::functions {

// User-owned callable. Its operator is checked by servicelib::StreamFunction
// when the generated stream graph binds it to an operator.
struct SnapshotFailed final {
  template <typename Output>
  void operator()(servicelib::MessageContext context,
                  servicelib::IStream& stream,
                  const std::exception_ptr& value,
                  Output&& out) const {
    (void)stream;
    types::BalanceSnapshot result;
    try { std::rethrow_exception(value); }
    catch (const std::exception& error) { result.failure = error.what(); }
    out.out(std::move(context), std::move(result));
  }
};

struct SnapshotFailedDependencies {};

inline userver::engine::TaskWithResult<std::unique_ptr<SnapshotFailed>> MakeSnapshotFailed(
    servicelib::Context context, const servicelib::config::MapStreamConfig& config,
    servicelib::IServiceEnvironment& environment, const SnapshotFailedDependencies* dependencies) {
  return userver::utils::Async(
      "make-snapshot_failed", [context = std::move(context), config, &environment, dependencies]() mutable {
        (void)context;
        (void)environment;
        (void)dependencies;
        (void)config;
        return std::make_unique<SnapshotFailed>();
      });
}

}  // namespace account_snapshots::snapshot_worker::functions
