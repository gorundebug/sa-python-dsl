#pragma once
#include <exception>
#include <memory>
#include <stdexcept>
#include <string>
#include <utility>
#include <variant>

#include <userver/engine/task/task_with_result.hpp>
#include <userver/utils/async.hpp>
#include <snapshotworker/internal/types/account_identifier.hpp>
#include <snapshotworker/internal/types/balance_snapshot.hpp>

#include <servicelib/runtime/common.hpp>
#include <servicelib/runtime/config/endpoint_types.hpp>
#include <servicelib/runtime/environment/environment.hpp>

#include <servicelib/dataquery/postgres/transaction.hpp>

namespace account_snapshots::snapshot_worker::functions {

class BeginSnapshotTransaction {
 public:
  using State = std::monostate;
  using Context = servicelib::dataquery::TransactionContext;
  using Options = servicelib::dataquery::postgres::TransactionOptions;

  // Runs before BEGIN. Return a context with a deadline to limit this call and
  // change options when it needs another isolation level. An error starts nothing.
  servicelib::dataquery::BeginRequest<State> beginRequest(
      servicelib::MessageContext context, Context&, const account_snapshots::snapshot_worker::types::AccountIdentifier& account, Options&) const {
    if (account.empty()) throw std::invalid_argument("account identifier is required");
    return {std::move(context), {}, {}};
  }

  // Runs after COMMIT or ROLLBACK. The caller receives the same outcome from
  // consume, so record it here only when the endpoint itself needs it.
  void endRequest(
      servicelib::MessageContext, Context&, servicelib::TransactionOutcome outcome,
      std::exception_ptr error, State*) const {
    (void)outcome;
    (void)error;
  }
};

struct BeginSnapshotTransactionDependencies {};

inline userver::engine::TaskWithResult<std::unique_ptr<BeginSnapshotTransaction>> MakeBeginSnapshotTransaction(
    servicelib::Context context, const servicelib::config::QueryEndpointConfig& config,
    servicelib::IServiceEnvironment& environment, const BeginSnapshotTransactionDependencies* dependencies) {
  return userver::utils::Async(
      "make-begin_snapshot_transaction", [context = std::move(context), &environment, &config, dependencies]() mutable {
        (void)context;
        (void)environment;
        (void)config;
        (void)dependencies;
        return std::make_unique<BeginSnapshotTransaction>();
      });
}
}  // namespace account_snapshots::snapshot_worker::functions
