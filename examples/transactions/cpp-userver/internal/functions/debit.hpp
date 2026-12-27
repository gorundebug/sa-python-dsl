#pragma once

#include <functional>
#include <memory>
#include <optional>
#include <stdexcept>
#include <utility>

#include <userver/engine/task/task_with_result.hpp>
#include <userver/utils/async.hpp>
#include <userver/storages/postgres/result_set.hpp>
#include <userver/storages/postgres/transaction.hpp>

#include <servicelib/dataquery/endpoint.hpp>
#include <servicelib/runtime/common.hpp>
#include <servicelib/runtime/config/stream_types.hpp>
#include <servicelib/runtime/environment/environment.hpp>

#include <transferworker/internal/types/transfer_request.hpp>
#include <transferworker/internal/types/transfer_result.hpp>

namespace transfers::transfer_worker::functions {

// Subtracts the amount when the balance allows it.
class Debit final {
 public:
  using State = std::optional<types::TransferRequest>;
  using Context =
      servicelib::dataquery::StreamContext<types::TransferRequest, types::TransferRequest,
                                           std::exception_ptr>;
  using Transaction = userver::storages::postgres::Transaction;
  using NativeResult = userver::storages::postgres::ResultSet;

  servicelib::dataquery::BeginRequest<State> beginRequest(servicelib::MessageContext context,
                                                          Context&) const {
    return {std::move(context), {}, {}};
  }

  std::function<NativeResult(Transaction&)> buildQuery(servicelib::MessageContext, Context&,
                                                       State& state,
                                                       const types::TransferRequest& value) const {
    state = value;
    return [&value](Transaction& transaction) {
      return transaction.Execute(
          "UPDATE accounts SET balance = balance - $1 WHERE id = $2 AND balance >= $1",
          value.amount, value.source);
    };
  }

  void handleResult(servicelib::MessageContext context, Context& sc, State& state,
                    const NativeResult& result) const {
    // Also covers an unknown source account.
    if (result.RowsAffected() == 0)
      throw std::runtime_error("the source account has insufficient funds");
    // A value collected here reaches Credit after Debit has freed the connection.
    sc.collect(std::move(context), *std::move(state));
  }

  void endRequest(servicelib::MessageContext context, Context& sc, std::exception_ptr error,
                  State*) const {
    if (error) sc.collectError(std::move(context), std::move(error));
  }
};

struct DebitDependencies {};

inline userver::engine::TaskWithResult<std::unique_ptr<Debit>> MakeDebit(
    servicelib::Context, const servicelib::config::StatementStreamConfig&, servicelib::IServiceEnvironment&,
    const DebitDependencies*) {
  return userver::utils::Async("make-debit", [] { return std::make_unique<Debit>(); });
}

}  // namespace transfers::transfer_worker::functions
