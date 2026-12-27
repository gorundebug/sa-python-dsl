#include "transferworker/internal/app/service.hpp"

#include <memory>
#include <utility>

#include "transferworker/internal/functions/record.hpp"
#include "transferworker/internal/functions/run_transfer.hpp"

namespace transfers::transfer_worker::app {

// Supplies the entries that business functions call.
void Service::customMakersInit(servicelib::Context) {
  makers_.run_transfer = [transfer = getTransferTransaction()](
                             servicelib::Context context,
                             const servicelib::config::ProcessStreamConfig& config,
                             servicelib::IServiceEnvironment& environment) {
    environment.registerSubStreamCall(*transfer);
    const functions::RunTransferDependencies dependencies{.transfer = transfer};
    return functions::MakeRunTransfer(std::move(context), config, environment, &dependencies);
  };
  makers_.record = [journal = getJournalSubStream()](
                       servicelib::Context context,
                       const servicelib::config::ProcessStreamConfig& config,
                       servicelib::IServiceEnvironment& environment) {
    environment.registerSubStreamCall(*journal);
    const functions::RecordDependencies dependencies{.journal = journal};
    return functions::MakeRecord(std::move(context), config, environment, &dependencies);
  };
}

void Service::customFunctionsInit(servicelib::Context) {}
void Service::serviceInit(servicelib::Context) {}
void Service::serviceStarted(servicelib::Context) {}
void Service::serviceStopping(servicelib::Context) noexcept {}

}  // namespace transfers::transfer_worker::app
