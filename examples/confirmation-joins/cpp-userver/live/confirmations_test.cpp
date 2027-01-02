#include <chrono>
#include <string>
#include <iostream>
#include <memory>
#include <stdexcept>
#include <vector>
#include <userver/components/minimal_component_list.hpp>
#include <userver/components/run.hpp>
#include <userver/testsuite/testsuite_support.hpp>
#include "reconciliationworker/internal/app/service.hpp"

namespace {
using namespace std::chrono_literals;
using confirmation_joins::reconciliation_worker::types::ConfirmationReference;
using confirmation_joins::reconciliation_worker::types::ConfirmationCount;
using confirmation_joins::reconciliation_worker::app::ReconciliationWorkerComponent;
using confirmation_joins::reconciliation_worker::app::RuntimeConfigComponent;
using Entry = std::shared_ptr<servicelib::ISubStreamHandle<ConfirmationReference, ConfirmationCount>>;

void check(const Entry& entry, ConfirmationReference value, std::vector<ConfirmationCount> expected) {
  std::vector<ConfirmationCount> answers;
  entry->consume(servicelib::MessageContext(servicelib::Context{}.bounded(5s)),
                 servicelib::Payload<ConfirmationReference>::make(value),
                 std::make_shared<servicelib::SubStreamCollectorFunc<ConfirmationCount>>(
                     [&answers, final_count = expected.back()](servicelib::MessageContext, const ConfirmationCount& result) {
                       answers.push_back(result);
                       return result == 0 || result == final_count;
                     }));
  if (answers != expected) throw std::runtime_error("unexpected confirmation count");
}

class ConfirmationJoins final : public userver::components::ComponentBase {
 public:
  static constexpr std::string_view kName = "confirmation-joins";
  ConfirmationJoins(const userver::components::ComponentConfig& config,
                 const userver::components::ComponentContext& context)
      : ComponentBase(config, context) {
    auto& service = context.FindComponent<ReconciliationWorkerComponent>().service();
    for (int attempt = 0; attempt < 3; ++attempt) {
      const auto reference = std::to_string(std::chrono::steady_clock::now().time_since_epoch().count()) + "-" + std::to_string(attempt);
      check(service.getBothConfirmationsSubStream(), reference + "-BothConfirmations", std::vector<ConfirmationCount>{2});
      check(service.getOrderFirstSubStream(), reference + "-OrderFirst", std::vector<ConfirmationCount>{1, 2});
      check(service.getPaymentFirstSubStream(), reference + "-PaymentFirst", std::vector<ConfirmationCount>{1, 2});
      check(service.getAnyConfirmationSubStream(), reference + "-AnyConfirmation", std::vector<ConfirmationCount>{1, 2});
      check(service.getAllConfirmationsSubStream(), reference + "-AllConfirmations", std::vector<ConfirmationCount>{3});
      check(service.getDiskConfirmationsSubStream(), reference + "-DiskConfirmations", std::vector<ConfirmationCount>{3});
      check(service.getRemoteConfirmationsSubStream(), reference + "-RemoteConfirmations", std::vector<ConfirmationCount>{3});
    }
  }
};

constexpr std::string_view kConfig = R"(
components_manager:
  task_processors:
    main-task-processor: {worker_threads: 4}
    fs-task-processor: {worker_threads: 2}
  default_task_processor: main-task-processor
  components:
    logging:
      fs-task-processor: fs-task-processor
      loggers:
        default: {file_path: '@stderr', level: warning, overflow_behavior: discard}
    testsuite-support: {}
    servicelib-runtime:
      config-path: live/config.yaml
      fs-task-processor: fs-task-processor
    service-reconciliation-worker: {}
    confirmation-joins: {}
)";
}  // namespace

int main() {
  try {
    userver::components::RunOnce(userver::components::InMemoryConfig{std::string(kConfig)},
        userver::components::MinimalComponentList()
            .Append<userver::components::TestsuiteSupport>()
            .Append<RuntimeConfigComponent>()
            .Append<ReconciliationWorkerComponent>()
            .Append<ConfirmationJoins>());
    return 0;
  } catch (const std::exception& error) {
    std::cerr << error.what() << std::endl;
    return 1;
  }
}
