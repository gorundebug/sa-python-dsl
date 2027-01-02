#pragma once
#include <exception>
#include <memory>
#include <stdexcept>
#include <string>
#include <utility>
#include <variant>

#include <boost/asio/awaitable.hpp>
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
  boost::asio::awaitable<servicelib::dataquery::BeginRequest<State>> beginRequest(
      servicelib::MessageContext context, Context&, const account_snapshots::snapshot_worker::types::AccountIdentifier& account, Options&) const {
    if (account.empty()) throw std::invalid_argument("account identifier is required");
    co_return servicelib::dataquery::BeginRequest<State>{std::move(context), {}, {}};
  }

  // Runs after COMMIT or ROLLBACK. The caller receives the same outcome from
  // consume, so record it here only when the endpoint itself needs it.
  boost::asio::awaitable<void> endRequest(
      servicelib::MessageContext, Context&, servicelib::TransactionOutcome outcome,
      std::exception_ptr error, State*) const {
    (void)outcome;
    (void)error;
    co_return;
  }
};

struct BeginSnapshotTransactionDependencies {};

inline boost::asio::awaitable<std::unique_ptr<BeginSnapshotTransaction>> MakeBeginSnapshotTransaction(
    servicelib::Context context, const servicelib::config::QueryEndpointConfig& config,
    servicelib::IServiceEnvironment& environment, const BeginSnapshotTransactionDependencies* dependencies) {
  (void)context;
  (void)environment;
  (void)config;
  (void)dependencies;
  co_return std::make_unique<BeginSnapshotTransaction>();
}
}  // namespace account_snapshots::snapshot_worker::functions
