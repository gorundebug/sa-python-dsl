#pragma once

#include <exception>
#include <memory>
#include <stdexcept>
#include <string>
#include <utility>

#include <boost/asio/awaitable.hpp>
#include <libpq-fe.h>

#include <servicelib/dataquery/endpoint.hpp>
#include <servicelib/dataquery/postgres/connection.hpp>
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

  boost::asio::awaitable<servicelib::dataquery::BeginRequest<State>> beginRequest(
      servicelib::MessageContext context, Context&) const {
    co_return servicelib::dataquery::BeginRequest<State>{std::move(context), {}, {}};
  }

  boost::asio::awaitable<servicelib::dataquery::postgres::Statement> buildQuery(
      servicelib::MessageContext, Context&, State& state,
      const types::TransferRequest& value) const {
    state.requestId = value.requestId;
    co_return servicelib::dataquery::postgres::Statement{
        "WITH credited AS ("
        "  UPDATE accounts SET balance = balance + $1 WHERE id = $2 RETURNING id"
        ") SELECT source.balance FROM credited, accounts AS source WHERE source.id = $3",
        {{std::to_string(value.amount), 20, 0},  // int8, text, text
         {value.destination, 25, 0},
         {value.source, 25, 0}}};
  }

  boost::asio::awaitable<void> handleRow(servicelib::MessageContext context, Context& sc,
                                         State& state, PGresult& row) const {
    state.found = true;
    co_await sc.collect(std::move(context),
                        types::TransferResult{.requestId = state.requestId,
                                              .kind = types::TransferKind::kCompleted,
                                              .balance = std::stoll(PQgetvalue(&row, 0, 0)),
                                              .detail = {}});
  }

  // The debit is rolled back by the caller, who receives this error as a result.
  boost::asio::awaitable<void> endRequest(servicelib::MessageContext context, Context& sc,
                                          std::exception_ptr error, State* state) const {
    if (!error && !state->found)
      error = std::make_exception_ptr(
          std::runtime_error("the destination account does not exist"));
    if (error) co_await sc.collectError(std::move(context), std::move(error));
  }
};

struct CreditDependencies {};

inline boost::asio::awaitable<std::unique_ptr<Credit>> MakeCredit(
    servicelib::Context, const servicelib::config::StatementStreamConfig&, servicelib::IServiceEnvironment&,
    const CreditDependencies*) {
  co_return std::make_unique<Credit>();
}

}  // namespace transfers::transfer_worker::functions
