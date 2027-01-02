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
#include <servicelib/runtime/config/stream_types.hpp>

#include <functional>
#include <servicelib/dataquery/endpoint.hpp>
#include <userver/storages/postgres/transaction.hpp>
#include <userver/storages/postgres/portal.hpp>
#include <userver/storages/postgres/result_set.hpp>

namespace account_snapshots::snapshot_worker::functions {

class ReadBalance {
 public:
  using State = std::monostate;
  using Context = servicelib::dataquery::StreamContext<account_snapshots::snapshot_worker::types::AccountIdentifier, account_snapshots::snapshot_worker::types::BalanceSnapshot, std::exception_ptr>;
  using Transaction = userver::storages::postgres::Transaction;
  using NativeResult = userver::storages::postgres::Portal;

  servicelib::dataquery::BeginRequest<State> beginRequest(
      servicelib::MessageContext context, Context&) const {
    return {std::move(context), {}, {}};
  }

  // Return a callable using Transaction::MakePortal with typed parameters.
  // The Transaction owns the connection and its end: no Commit or Rollback here.
  std::function<NativeResult(Transaction&)> buildQuery(
      servicelib::MessageContext, Context&, State&, const account_snapshots::snapshot_worker::types::AccountIdentifier& account) const {
    return [account](Transaction& tx) { return tx.MakePortal("SELECT requested.id AS account_id, account.id IS NOT NULL AS found, COALESCE(account.balance, 0) AS balance, current_setting('transaction_isolation') AS isolation, current_setting('transaction_read_only') = 'on' AS read_only FROM (SELECT $1::text AS id) requested LEFT JOIN accounts account ON account.id = requested.id", account); };
  }

  void handleRow(
      servicelib::MessageContext context, Context& sc, State&, const userver::storages::postgres::Row& row
) const {
    sc.collect(std::move(context), types::BalanceSnapshot{
        .accountId = row["account_id"].As<std::string>(), .found = row["found"].As<bool>(),
        .balance = row["balance"].As<std::int64_t>(), .isolation = row["isolation"].As<std::string>(),
        .readOnly = row["read_only"].As<bool>(), .failure = {}});
  }

  // Map errors to the application's error type. Emit completion through Context::collect
  // only if the application needs it; there is no separate completion port.
  void endRequest(
      servicelib::MessageContext context, Context& sc, std::exception_ptr error, State*) const {
    if (error) sc.collectError(std::move(context), std::move(error));
  }
};

struct ReadBalanceDependencies {};

inline userver::engine::TaskWithResult<std::unique_ptr<ReadBalance>> MakeReadBalance(
    servicelib::Context context, const servicelib::config::StatementStreamConfig& config,
    servicelib::IServiceEnvironment& environment, const ReadBalanceDependencies* dependencies) {
  return userver::utils::Async(
      "make-read_balance", [context = std::move(context), &environment, &config, dependencies]() mutable {
        (void)context;
        (void)environment;
        (void)config;
        (void)dependencies;
        return std::make_unique<ReadBalance>();
      });
}
}  // namespace account_snapshots::snapshot_worker::functions
