#pragma once

#include <exception>
#include <memory>
#include <stdexcept>
#include <utility>

#include <boost/asio/awaitable.hpp>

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
  boost::asio::awaitable<void> operator()(servicelib::MessageContext context, servicelib::IStream&,
                                          const types::TransferRequest& value, Output&& out,
                                          ErrorOutput&&) const {
    using Decision = servicelib::TransactionDecision;
    types::TransferResult answer;
    try {
      co_await transfer_->consume(
          context, servicelib::Payload<types::TransferRequest>::make(value),
          std::make_shared<servicelib::TransactionCollectorFunc<types::TransferResult>>(
              [&answer](servicelib::MessageContext, const types::TransferResult& result)
                  -> boost::asio::awaitable<Decision> {
                answer = result;
                co_return result.kind == types::TransferKind::kCompleted ? Decision::kCommit
                                                                         : Decision::kRollback;
              }));
    } catch (const std::exception&) {
      // A completed result is not an answer here: the commit did not happen or
      // is not confirmed.
      answer = types::TransferResult::failed(std::current_exception());
    }
    answer.requestId = value.requestId;
    co_await out.out(std::move(context), std::move(answer));
  }

 private:
  std::shared_ptr<Transfer> transfer_;
};

struct RunTransferDependencies {
  std::shared_ptr<RunTransfer::Transfer> transfer;
};

inline boost::asio::awaitable<std::unique_ptr<RunTransfer>> MakeRunTransfer(
    servicelib::Context, const servicelib::config::ProcessStreamConfig&,
    servicelib::IServiceEnvironment&, const RunTransferDependencies* dependencies) {
  if (!dependencies || !dependencies->transfer)
    throw std::invalid_argument("RunTransfer requires transfer");
  co_return std::make_unique<RunTransfer>(dependencies->transfer);
}

}  // namespace transfers::transfer_worker::functions
