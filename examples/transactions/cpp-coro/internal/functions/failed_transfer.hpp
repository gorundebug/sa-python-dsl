#pragma once

#include <exception>
#include <memory>
#include <utility>

#include <boost/asio/awaitable.hpp>

#include <servicelib/dataquery/postgres/connection.hpp>
#include <servicelib/runtime/base.hpp>
#include <servicelib/runtime/common.hpp>
#include <servicelib/runtime/config/stream_types.hpp>
#include <servicelib/runtime/environment/environment.hpp>

#include <transferworker/internal/types/transfer_result.hpp>

namespace transfers::transfer_worker::functions {

// Brings an error to the result, where the caller decides.
struct FailedTransfer final {
  template <typename Output>
  boost::asio::awaitable<void> operator()(servicelib::MessageContext context, servicelib::IStream&,
                                          const std::exception_ptr& value, Output&& out) const {
    auto result = types::TransferResult::failed(value);
    try {
      std::rethrow_exception(value);
    } catch (const servicelib::dataquery::postgres::Error& error) {
      result.detail += ": SQLSTATE " + error.sqlState;
    } catch (const std::exception&) {
    }
    co_await out.out(std::move(context), std::move(result));
  }
};

struct FailedTransferDependencies {};

inline boost::asio::awaitable<std::unique_ptr<FailedTransfer>> MakeFailedTransfer(
    servicelib::Context, const servicelib::config::MapStreamConfig&, servicelib::IServiceEnvironment&,
    const FailedTransferDependencies*) {
  co_return std::make_unique<FailedTransfer>();
}

}  // namespace transfers::transfer_worker::functions
