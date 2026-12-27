#pragma once

#include <functional>
#include <memory>
#include <optional>
#include <utility>

#include <userver/engine/task/task_with_result.hpp>
#include <userver/utils/async.hpp>
#include <userver/storages/postgres/result_set.hpp>
#include <userver/storages/postgres/transaction.hpp>

#include <servicelib/dataquery/endpoint.hpp>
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
  using Transaction = userver::storages::postgres::Transaction;
  using NativeResult = userver::storages::postgres::ResultSet;

  servicelib::dataquery::BeginRequest<State> beginRequest(servicelib::MessageContext context,
                                                          Context&) const {
    return {std::move(context), {}, {}};
  }

  std::function<NativeResult(Transaction&)> buildQuery(servicelib::MessageContext, Context&,
                                                       State& state,
                                                       const types::TransferResult& value) const {
    state = value;
    return [&value](Transaction& transaction) {
      return transaction.Execute(
          "INSERT INTO journal (request_id, source_balance) VALUES ($1, $2)", value.requestId,
          value.balance);
    };
  }

  void handleResult(servicelib::MessageContext context, Context& sc, State& state,
                    const NativeResult&) const {
    sc.collect(std::move(context), *std::move(state));
  }

  void endRequest(servicelib::MessageContext context, Context& sc, std::exception_ptr error,
                  State*) const {
    if (error) sc.collectError(std::move(context), std::move(error));
  }
};

struct AppendEntryDependencies {};

inline userver::engine::TaskWithResult<std::unique_ptr<AppendEntry>> MakeAppendEntry(
    servicelib::Context, const servicelib::config::StatementStreamConfig&, servicelib::IServiceEnvironment&,
    const AppendEntryDependencies*) {
  return userver::utils::Async("make-append_entry", [] { return std::make_unique<AppendEntry>(); });
}

}  // namespace transfers::transfer_worker::functions
