#pragma once

#include <exception>
#include <memory>
#include <stdexcept>
#include <utility>
#include <variant>

#include <boost/asio/awaitable.hpp>

#include <servicelib/dataquery/postgres/transaction.hpp>
#include <servicelib/runtime/common.hpp>
#include <servicelib/runtime/config/endpoint_types.hpp>
#include <servicelib/runtime/environment/environment.hpp>

#include <transferworker/internal/types/transfer_request.hpp>

namespace transfers::transfer_worker::functions {

// Refuses a transfer before a transaction is opened.
class TransferTransaction final {
 public:
  using State = std::monostate;
  using Context = servicelib::dataquery::TransactionContext;
  using Options = servicelib::dataquery::postgres::TransactionOptions;

  boost::asio::awaitable<servicelib::dataquery::BeginRequest<State>> beginRequest(
      servicelib::MessageContext context, Context&, const types::TransferRequest& value,
      Options&) const {
    if (value.amount <= 0)
      throw std::invalid_argument("the amount of a transfer must be positive");
    co_return servicelib::dataquery::BeginRequest<State>{std::move(context), {}, {}};
  }

  // Nothing to record: the caller receives the same outcome.
  boost::asio::awaitable<void> endRequest(servicelib::MessageContext, Context&,
                                          servicelib::TransactionOutcome, std::exception_ptr,
                                          State*) const {
    co_return;
  }
};

struct TransferTransactionDependencies {};

inline boost::asio::awaitable<std::unique_ptr<TransferTransaction>> MakeTransferTransaction(
    servicelib::Context, const servicelib::config::QueryEndpointConfig&, servicelib::IServiceEnvironment&,
    const TransferTransactionDependencies*) {
  co_return std::make_unique<TransferTransaction>();
}

}  // namespace transfers::transfer_worker::functions
