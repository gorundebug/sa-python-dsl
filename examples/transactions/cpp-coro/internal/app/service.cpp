#include "transferworker/internal/app/service.hpp"

#include <memory>
#include <utility>

#include "transferworker/internal/functions/record.hpp"
#include "transferworker/internal/functions/run_transfer.hpp"

namespace transfers::transfer_worker::app {

// Supplies the entries that business functions call. The makers are coroutines:
// their captures stay in makers_, which outlives them.
boost::asio::awaitable<void> Service::customMakersInit(servicelib::Context) {
  makers_.run_transfer = [transfer = getTransferTransaction()](
                             servicelib::Context context,
                             const servicelib::config::ProcessStreamConfig& config,
                             servicelib::IServiceEnvironment& environment)
      -> boost::asio::awaitable<std::unique_ptr<functions::RunTransfer>> {
    environment.registerSubStreamCall(*transfer);
    const functions::RunTransferDependencies dependencies{.transfer = transfer};
    co_return co_await functions::MakeRunTransfer(std::move(context), config, environment,
                                                  &dependencies);
  };
  makers_.record = [journal = getJournalSubStream()](
                       servicelib::Context context,
                       const servicelib::config::ProcessStreamConfig& config,
                       servicelib::IServiceEnvironment& environment)
      -> boost::asio::awaitable<std::unique_ptr<functions::Record>> {
    environment.registerSubStreamCall(*journal);
    const functions::RecordDependencies dependencies{.journal = journal};
    co_return co_await functions::MakeRecord(std::move(context), config, environment,
                                             &dependencies);
  };
  co_return;
}

boost::asio::awaitable<void> Service::customFunctionsInit(servicelib::Context) { co_return; }
boost::asio::awaitable<void> Service::serviceInit(servicelib::Context) { co_return; }
boost::asio::awaitable<void> Service::serviceStarted(servicelib::Context) { co_return; }
boost::asio::awaitable<void> Service::serviceStopping(servicelib::Context) { co_return; }

}  // namespace transfers::transfer_worker::app
