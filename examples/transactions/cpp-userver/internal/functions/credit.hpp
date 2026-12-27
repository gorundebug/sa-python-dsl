#pragma once

#include <functional>
#include <memory>
#include <stdexcept>
#include <string>
#include <utility>

#include <userver/engine/task/task_with_result.hpp>
#include <userver/utils/async.hpp>
#include <userver/storages/postgres/portal.hpp>
#include <userver/storages/postgres/result_set.hpp>
#include <userver/storages/postgres/transaction.hpp>

#include <servicelib/dataquery/endpoint.hpp>
#include <servicelib/runtime/common.hpp>
#include <servicelib/runtime/config/stream_types.hpp>
#include <servicelib/runtime/environment/environment.hpp>

#include <transferworker/internal/types/transfer_request.hpp>
#include <transferworker/internal/types/transfer_result.hpp>

namespace transfers::transfer_worker::functions {

// Adds the amount and reads the balance of the source account.
class Credit final {
 public:
  struct State final {
    std::string requestId;
    bool found{false};
  };
  using Context = servicelib::dataquery::StreamContext<types::TransferRequest, types::TransferResult,
                                                       std::exception_ptr>;
  using Transaction = userver::storages::postgres::Transaction;
  using NativeResult = userver::storages::postgres::Portal;

  servicelib::dataquery::BeginRequest<State> beginRequest(servicelib::MessageContext context,
                                                          Context&) const {
    return {std::move(context), {}, {}};
  }

  std::function<NativeResult(Transaction&)> buildQuery(servicelib::MessageContext, Context&,
                                                       State& state,
                                                       const types::TransferRequest& value) const {
    state.requestId = value.requestId;
    return [&value](Transaction& transaction) {
      return transaction.MakePortal(
          "WITH credited AS ("
          "  UPDATE accounts SET balance = balance + $1 WHERE id = $2 RETURNING id"
          ") SELECT source.balance FROM credited, accounts AS source WHERE source.id = $3",
          value.amount, value.destination, value.source);
    };
  }

  void handleRow(servicelib::MessageContext context, Context& sc, State& state,
                 const userver::storages::postgres::Row& row) const {
    state.found = true;
    sc.collect(std::move(context), types::TransferResult{.requestId = state.requestId,
                                                         .kind = types::TransferKind::kCompleted,
                                                         .balance = row["balance"].As<std::int64_t>(),
                                                         .detail = {}});
  }

  // The debit is rolled back by the caller, who receives this error as a result.
  void endRequest(servicelib::MessageContext context, Context& sc, std::exception_ptr error,
                  State* state) const {
    if (!error && !state->found)
      error = std::make_exception_ptr(
          std::runtime_error("the destination account does not exist"));
    if (error) sc.collectError(std::move(context), std::move(error));
  }
};

struct CreditDependencies {};

inline userver::engine::TaskWithResult<std::unique_ptr<Credit>> MakeCredit(
    servicelib::Context, const servicelib::config::StatementStreamConfig&, servicelib::IServiceEnvironment&,
    const CreditDependencies*) {
  return userver::utils::Async("make-credit", [] { return std::make_unique<Credit>(); });
}

}  // namespace transfers::transfer_worker::functions
