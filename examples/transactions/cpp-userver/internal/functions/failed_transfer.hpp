#pragma once

#include <memory>
#include <exception>
#include <utility>

#include <userver/engine/task/task_with_result.hpp>
#include <userver/utils/async.hpp>

#include <servicelib/runtime/base.hpp>
#include <servicelib/runtime/common.hpp>
#include <servicelib/runtime/config/stream_types.hpp>
#include <servicelib/runtime/environment/environment.hpp>

#include <transferworker/internal/types/transfer_result.hpp>

namespace transfers::transfer_worker::functions {

// Brings an error to the result, where the caller decides.
struct FailedTransfer final {
  template <typename Output>
  void operator()(servicelib::MessageContext context, servicelib::IStream&,
                  const std::exception_ptr& value, Output&& out) const {
    out.out(std::move(context), types::TransferResult::failed(value));
  }
};

struct FailedTransferDependencies {};

inline userver::engine::TaskWithResult<std::unique_ptr<FailedTransfer>> MakeFailedTransfer(
    servicelib::Context, const servicelib::config::MapStreamConfig&, servicelib::IServiceEnvironment&,
    const FailedTransferDependencies*) {
  return userver::utils::Async("make-failed_transfer", [] { return std::make_unique<FailedTransfer>(); });
}

}  // namespace transfers::transfer_worker::functions
