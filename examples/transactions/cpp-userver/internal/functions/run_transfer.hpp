#pragma once

#include <memory>
#include <optional>
#include <stdexcept>
#include <utility>

#include <userver/engine/task/task_with_result.hpp>
#include <userver/utils/async.hpp>

#include <servicelib/runtime/base.hpp>
#include <servicelib/runtime/common.hpp>
#include <servicelib/runtime/config/stream_types.hpp>
#include <servicelib/runtime/environment/environment.hpp>
#include <servicelib/runtime/transaction.hpp>

#include <transferworker/internal/types/transfer_request.hpp>
#include <transferworker/internal/types/transfer_result.hpp>

namespace transfers::transfer_worker::functions {

// Decides how the transaction ends and answers after it has ended.
class RunTransfer final {
 public:
  using Transfer = servicelib::ITransaction<types::TransferRequest, types::TransferResult>;

  explicit RunTransfer(std::shared_ptr<Transfer> transfer) : transfer_(std::move(transfer)) {}

  template <typename Output, typename ErrorOutput>
  void operator()(servicelib::MessageContext context, servicelib::IStream&,
                  const types::TransferRequest& value, Output&& out, ErrorOutput&&) const {
    using Decision = servicelib::TransactionDecision;
    types::TransferResult answer;
    try {
      transfer_->consume(
          context, servicelib::Payload<types::TransferRequest>::make(value),
          std::make_shared<servicelib::TransactionCollectorFunc<types::TransferResult>>(
              [&answer](servicelib::MessageContext, const types::TransferResult& result) {
                answer = result;
                return result.kind == types::TransferKind::kCompleted ? Decision::kCommit
                                                                      : Decision::kRollback;
              }));
    } catch (const std::exception&) {
      // A completed result is not an answer here: the commit did not happen or
      // is not confirmed.
      answer = types::TransferResult::failed(std::current_exception());
    }
    answer.requestId = value.requestId;
    out.out(std::move(context), std::move(answer));
  }

 private:
  std::shared_ptr<Transfer> transfer_;
};

struct RunTransferDependencies {
  std::shared_ptr<RunTransfer::Transfer> transfer;
};

inline userver::engine::TaskWithResult<std::unique_ptr<RunTransfer>> MakeRunTransfer(
    servicelib::Context, const servicelib::config::ProcessStreamConfig&,
    servicelib::IServiceEnvironment&, const RunTransferDependencies* dependencies) {
  auto transfer = dependencies ? dependencies->transfer : nullptr;
  return userver::utils::Async("make-run_transfer", [transfer = std::move(transfer)]() mutable {
    if (!transfer) throw std::invalid_argument("RunTransfer requires transfer");
    return std::make_unique<RunTransfer>(std::move(transfer));
  });
}

}  // namespace transfers::transfer_worker::functions
