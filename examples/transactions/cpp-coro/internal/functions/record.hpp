#pragma once

#include <exception>
#include <memory>
#include <stdexcept>
#include <utility>

#include <boost/asio/awaitable.hpp>

#include <servicelib/runtime/base.hpp>
#include <servicelib/runtime/common.hpp>
#include <servicelib/runtime/config/stream_types.hpp>
#include <servicelib/runtime/environment/environment.hpp>

#include <transferworker/internal/types/transfer_result.hpp>

namespace transfers::transfer_worker::functions {

// Calls Journal. The context carries the transaction, so Journal joins it.
class Record final {
 public:
  using Journal = servicelib::ISubStream<types::TransferResult, types::TransferResult>;

  explicit Record(std::shared_ptr<Journal> journal) : journal_(std::move(journal)) {}

  template <typename Output, typename ErrorOutput>
  boost::asio::awaitable<void> operator()(servicelib::MessageContext context, servicelib::IStream&,
                                          const types::TransferResult& value, Output&& out,
                                          ErrorOutput&&) const {
    // Without a result the caller could not decide.
    auto entry = types::TransferResult::failed("the journal gave no result");
    try {
      co_await journal_->consume(
          context, servicelib::Payload<types::TransferResult>::make(value),
          std::make_shared<servicelib::SubStreamCollectorFunc<types::TransferResult>>(
              [&entry](servicelib::MessageContext, const types::TransferResult& result)
                  -> boost::asio::awaitable<bool> {
                entry = result;
                co_return true;
              }));
    } catch (const std::exception&) {
      entry = types::TransferResult::failed(std::current_exception());
    }
    co_await out.out(std::move(context), std::move(entry));
  }

 private:
  std::shared_ptr<Journal> journal_;
};

struct RecordDependencies {
  std::shared_ptr<Record::Journal> journal;
};

inline boost::asio::awaitable<std::unique_ptr<Record>> MakeRecord(
    servicelib::Context, const servicelib::config::ProcessStreamConfig&,
    servicelib::IServiceEnvironment&, const RecordDependencies* dependencies) {
  if (!dependencies || !dependencies->journal)
    throw std::invalid_argument("Record requires journal");
  co_return std::make_unique<Record>(dependencies->journal);
}

}  // namespace transfers::transfer_worker::functions
