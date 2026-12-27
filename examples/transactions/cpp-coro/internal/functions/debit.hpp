#pragma once

#include <memory>
#include <optional>
#include <stdexcept>
#include <string>
#include <string_view>
#include <utility>

#include <boost/asio/awaitable.hpp>
#include <libpq-fe.h>

#include <servicelib/dataquery/endpoint.hpp>
#include <servicelib/dataquery/postgres/connection.hpp>
#include <servicelib/runtime/common.hpp>
#include <servicelib/runtime/config/stream_types.hpp>
#include <servicelib/runtime/environment/environment.hpp>

#include <transferworker/internal/types/transfer_request.hpp>

namespace transfers::transfer_worker::functions {

// Subtracts the amount when the balance allows it.
class Debit final {
 public:
  using State = std::optional<types::TransferRequest>;
  using Context =
      servicelib::dataquery::StreamContext<types::TransferRequest, types::TransferRequest,
                                           std::exception_ptr>;

  boost::asio::awaitable<servicelib::dataquery::BeginRequest<State>> beginRequest(
      servicelib::MessageContext context, Context&) const {
    co_return servicelib::dataquery::BeginRequest<State>{std::move(context), {}, {}};
  }

  boost::asio::awaitable<servicelib::dataquery::postgres::Statement> buildQuery(
      servicelib::MessageContext, Context&, State& state,
      const types::TransferRequest& value) const {
    state = value;
    co_return servicelib::dataquery::postgres::Statement{
        "UPDATE accounts SET balance = balance - $1 WHERE id = $2 AND balance >= $1",
        {{std::to_string(value.amount), 20, 0}, {value.source, 25, 0}}};  // int8, text
  }

  boost::asio::awaitable<void> handleResult(servicelib::MessageContext context, Context& sc,
                                            State& state, PGresult& result) const {
    // Also covers an unknown source account.
    if (std::string_view(PQcmdTuples(&result)) == "0")
      throw std::runtime_error("the source account has insufficient funds");
    // A value collected here reaches Credit after Debit has freed the connection.
    co_await sc.collect(std::move(context), *std::move(state));
  }

  boost::asio::awaitable<void> endRequest(servicelib::MessageContext context, Context& sc,
                                          std::exception_ptr error, State*) const {
    if (error) co_await sc.collectError(std::move(context), std::move(error));
  }
};

struct DebitDependencies {};

inline boost::asio::awaitable<std::unique_ptr<Debit>> MakeDebit(
    servicelib::Context, const servicelib::config::StatementStreamConfig&, servicelib::IServiceEnvironment&,
    const DebitDependencies*) {
  co_return std::make_unique<Debit>();
}

}  // namespace transfers::transfer_worker::functions
