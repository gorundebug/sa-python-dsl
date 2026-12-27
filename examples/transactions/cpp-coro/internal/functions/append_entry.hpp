#pragma once

#include <memory>
#include <optional>
#include <string>
#include <utility>

#include <boost/asio/awaitable.hpp>
#include <libpq-fe.h>

#include <servicelib/dataquery/endpoint.hpp>
#include <servicelib/dataquery/postgres/connection.hpp>
#include <servicelib/runtime/common.hpp>
#include <servicelib/runtime/config/stream_types.hpp>
#include <servicelib/runtime/environment/environment.hpp>

#include <transferworker/internal/types/transfer_result.hpp>

namespace transfers::transfer_worker::functions {

// Records a transfer. The primary key rejects a repeated request.
class AppendEntry final {
 public:
  using State = std::optional<types::TransferResult>;
  using Context = servicelib::dataquery::StreamContext<types::TransferResult, types::TransferResult,
                                                       std::exception_ptr>;

  boost::asio::awaitable<servicelib::dataquery::BeginRequest<State>> beginRequest(
      servicelib::MessageContext context, Context&) const {
    co_return servicelib::dataquery::BeginRequest<State>{std::move(context), {}, {}};
  }

  boost::asio::awaitable<servicelib::dataquery::postgres::Statement> buildQuery(
      servicelib::MessageContext, Context&, State& state,
      const types::TransferResult& value) const {
    state = value;
    co_return servicelib::dataquery::postgres::Statement{
        "INSERT INTO journal (request_id, source_balance) VALUES ($1, $2)",
        {{value.requestId, 25, 0}, {std::to_string(value.balance), 20, 0}}};  // text, int8
  }

  boost::asio::awaitable<void> handleResult(servicelib::MessageContext context, Context& sc,
                                            State& state, PGresult&) const {
    co_await sc.collect(std::move(context), *std::move(state));
  }

  boost::asio::awaitable<void> endRequest(servicelib::MessageContext context, Context& sc,
                                          std::exception_ptr error, State*) const {
    if (error) co_await sc.collectError(std::move(context), std::move(error));
  }
};

struct AppendEntryDependencies {};

inline boost::asio::awaitable<std::unique_ptr<AppendEntry>> MakeAppendEntry(
    servicelib::Context, const servicelib::config::StatementStreamConfig&, servicelib::IServiceEnvironment&,
    const AppendEntryDependencies*) {
  co_return std::make_unique<AppendEntry>();
}

}  // namespace transfers::transfer_worker::functions
