#pragma once

#include <exception>
#include <memory>
#include <stdexcept>
#include <utility>
#include <variant>

#include <userver/engine/task/task_with_result.hpp>
#include <userver/utils/async.hpp>

#include <servicelib/dataquery/postgres/transaction.hpp>
#include <servicelib/runtime/common.hpp>
#include <servicelib/runtime/config/endpoint_types.hpp>
#include <servicelib/runtime/environment/environment.hpp>

#include <transferworker/internal/types/transfer_request.hpp>

namespace transfers::transfer_worker::functions {

// Refuses a transfer before a transaction is opened.
class TransferTransaction final {
 public:
  using State = std::monostate;
  using Context = servicelib::dataquery::TransactionContext;
  using Options = servicelib::dataquery::postgres::TransactionOptions;

  servicelib::dataquery::BeginRequest<State> beginRequest(servicelib::MessageContext context,
                                                          Context&,
                                                          const types::TransferRequest& value,
                                                          Options&) const {
    if (value.amount <= 0)
      throw std::invalid_argument("the amount of a transfer must be positive");
    return {std::move(context), {}, {}};
  }

  // Nothing to record: the caller receives the same outcome.
  void endRequest(servicelib::MessageContext, Context&, servicelib::TransactionOutcome,
                  std::exception_ptr, State*) const {}
};

struct TransferTransactionDependencies {};

inline userver::engine::TaskWithResult<std::unique_ptr<TransferTransaction>> MakeTransferTransaction(
    servicelib::Context, const servicelib::config::QueryEndpointConfig&, servicelib::IServiceEnvironment&,
    const TransferTransactionDependencies*) {
  return userver::utils::Async("make-transfer_transaction", [] { return std::make_unique<TransferTransaction>(); });
}

}  // namespace transfers::transfer_worker::functions
