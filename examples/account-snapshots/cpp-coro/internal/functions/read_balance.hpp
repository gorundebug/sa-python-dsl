#pragma once
#include <exception>
#include <memory>
#include <stdexcept>
#include <string>
#include <string_view>
#include <utility>
#include <variant>

#include <boost/asio/awaitable.hpp>
#include <snapshotworker/internal/types/account_identifier.hpp>
#include <snapshotworker/internal/types/balance_snapshot.hpp>

#include <servicelib/runtime/common.hpp>
#include <servicelib/runtime/config/endpoint_types.hpp>
#include <servicelib/runtime/environment/environment.hpp>
#include <servicelib/runtime/config/stream_types.hpp>

#include <libpq-fe.h>
#include <servicelib/dataquery/endpoint.hpp>
#include <servicelib/dataquery/postgres/connection.hpp>

namespace account_snapshots::snapshot_worker::functions {

class ReadBalance {
 public:
  using State = std::monostate;
  using Context = servicelib::dataquery::StreamContext<account_snapshots::snapshot_worker::types::AccountIdentifier, account_snapshots::snapshot_worker::types::BalanceSnapshot, std::exception_ptr>;
  boost::asio::awaitable<servicelib::dataquery::BeginRequest<State>> beginRequest(
      servicelib::MessageContext context, Context&) const {
    co_return servicelib::dataquery::BeginRequest<State>{std::move(context), {}, {}};
  }

  // Construct parameterized SQL in code; values are bound separately.
  // The Transaction owns the connection and its end: no COMMIT or ROLLBACK here.
  boost::asio::awaitable<servicelib::dataquery::postgres::Statement> buildQuery(
      servicelib::MessageContext, Context&, State&, const account_snapshots::snapshot_worker::types::AccountIdentifier& account) const {
    co_return servicelib::dataquery::postgres::Statement{"SELECT requested.id AS account_id, account.id IS NOT NULL AS found, COALESCE(account.balance, 0) AS balance, current_setting('transaction_isolation') AS isolation, current_setting('transaction_read_only') = 'on' AS read_only FROM (SELECT $1::text AS id) requested LEFT JOIN accounts account ON account.id = requested.id", {{account, 25, 0}}};
  }

  boost::asio::awaitable<void> handleRow(
      servicelib::MessageContext context, Context& sc, State&, const PGresult& row
) const {
    co_await sc.collect(std::move(context), types::BalanceSnapshot{
        .accountId = PQgetvalue(&row, 0, 0), .found = std::string_view(PQgetvalue(&row, 0, 1)) == "t",
        .balance = std::stoll(PQgetvalue(&row, 0, 2)), .isolation = PQgetvalue(&row, 0, 3),
        .readOnly = std::string_view(PQgetvalue(&row, 0, 4)) == "t", .failure = {}});
    co_return;
  }

  // Map errors to the application's error type. Emit completion through Context::collect
  // only if the application needs it; there is no separate completion port.
  boost::asio::awaitable<void> endRequest(
      servicelib::MessageContext context, Context& sc, std::exception_ptr error, State*) const {
    if (error) co_await sc.collectError(std::move(context), std::move(error));
    co_return;
  }
};

struct ReadBalanceDependencies {};

inline boost::asio::awaitable<std::unique_ptr<ReadBalance>> MakeReadBalance(
    servicelib::Context context, const servicelib::config::StatementStreamConfig& config,
    servicelib::IServiceEnvironment& environment, const ReadBalanceDependencies* dependencies) {
  (void)context;
  (void)environment;
  (void)config;
  (void)dependencies;
  co_return std::make_unique<ReadBalance>();
}
}  // namespace account_snapshots::snapshot_worker::functions
