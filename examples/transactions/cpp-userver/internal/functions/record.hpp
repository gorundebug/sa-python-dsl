#pragma once

#include <memory>
#include <optional>
#include <stdexcept>
#include <utility>

#include <userver/engine/task/task_with_result.hpp>
#include <userver/utils/async.hpp>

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
  void operator()(servicelib::MessageContext context, servicelib::IStream&,
                  const types::TransferResult& value, Output&& out, ErrorOutput&&) const {
    // Without a result the caller could not decide.
    auto entry = types::TransferResult::failed("the journal gave no result");
    try {
      journal_->consume(
          context, servicelib::Payload<types::TransferResult>::make(value),
          std::make_shared<servicelib::SubStreamCollectorFunc<types::TransferResult>>(
              [&entry](servicelib::MessageContext, const types::TransferResult& result) {
                entry = result;
                return true;
              }));
    } catch (const std::exception&) {
      entry = types::TransferResult::failed(std::current_exception());
    }
    out.out(std::move(context), std::move(entry));
  }

 private:
  std::shared_ptr<Journal> journal_;
};

struct RecordDependencies {
  std::shared_ptr<Record::Journal> journal;
};

inline userver::engine::TaskWithResult<std::unique_ptr<Record>> MakeRecord(
    servicelib::Context, const servicelib::config::ProcessStreamConfig&,
    servicelib::IServiceEnvironment&, const RecordDependencies* dependencies) {
  auto journal = dependencies ? dependencies->journal : nullptr;
  return userver::utils::Async("make-record", [journal = std::move(journal)]() mutable {
    if (!journal) throw std::invalid_argument("Record requires journal");
    return std::make_unique<Record>(std::move(journal));
  });
}

}  // namespace transfers::transfer_worker::functions
