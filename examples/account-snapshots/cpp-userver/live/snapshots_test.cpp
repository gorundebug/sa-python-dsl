#include <chrono>
#include <string>
#include <iostream>
#include <memory>
#include <stdexcept>
#include <vector>
#include <userver/components/minimal_component_list.hpp>
#include <userver/components/run.hpp>
#include <userver/testsuite/testsuite_support.hpp>
#include <userver/clients/dns/component.hpp>
#include <userver/storages/postgres/component.hpp>
#include "snapshotworker/internal/app/service.hpp"

namespace {
using namespace std::chrono_literals;
using account_snapshots::snapshot_worker::types::AccountIdentifier;
using account_snapshots::snapshot_worker::types::BalanceSnapshot;
using account_snapshots::snapshot_worker::app::SnapshotWorkerComponent;
using account_snapshots::snapshot_worker::app::RuntimeConfigComponent;
using Entry = std::shared_ptr<servicelib::ITransactionHandle<AccountIdentifier, BalanceSnapshot>>;

void check(Entry entry, AccountIdentifier account, std::string isolation) {
  std::vector<BalanceSnapshot> answers;
  entry->consume(servicelib::MessageContext(servicelib::Context{}.bounded(10s)),
      servicelib::Payload<AccountIdentifier>::make(account),
      std::make_shared<servicelib::TransactionCollectorFunc<BalanceSnapshot>>(
          [&answers](servicelib::MessageContext, const BalanceSnapshot& result) {
            answers.push_back(result);
            return result.failure.empty() ? servicelib::TransactionDecision::kCommit : servicelib::TransactionDecision::kRollback;
          }));
  if (answers.size() != 1) throw std::runtime_error("expected one snapshot");
  const auto& result = answers.front();
  if (result.accountId != account || result.found != (account == "a") || result.balance != (account == "a" ? 125 : 0) || result.isolation != isolation || !result.readOnly || !result.failure.empty()) {
    throw std::runtime_error("unexpected account snapshot: " + result.failure);
  }
}

class AccountSnapshots final : public userver::components::ComponentBase {
 public:
  static constexpr std::string_view kName = "account-snapshots";
  AccountSnapshots(const userver::components::ComponentConfig& config,
                 const userver::components::ComponentContext& context)
      : ComponentBase(config, context) {
    auto& service = context.FindComponent<SnapshotWorkerComponent>().service();
    check(service.getReadCommittedBalanceTransaction(), "a", "read committed");
    check(service.getReadCommittedBalanceTransaction(), "a' OR 1=1 --", "read committed");
    check(service.getRepeatableReadBalanceTransaction(), "a", "repeatable read");
    check(service.getRepeatableReadBalanceTransaction(), "a' OR 1=1 --", "repeatable read");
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
    dns-client: {fs-task-processor: fs-task-processor}
    postgres-accounts:
      dbconnection#env: ACCOUNTS_CONNECTION_STRING
      blocking_task_processor: fs-task-processor
      min_pool_size: 1
      max_pool_size: 4
      connlimit_mode: manual
    servicelib-runtime:
      config-path: live/config.yaml
      fs-task-processor: fs-task-processor
    service-snapshot-worker: {}
    account-snapshots: {}
)";
}  // namespace

int main() {
  try {
    userver::components::RunOnce(userver::components::InMemoryConfig{std::string(kConfig)},
        userver::components::MinimalComponentList()
            .Append<userver::components::TestsuiteSupport>()
            .Append<userver::clients::dns::Component>()
            .Append<userver::components::Postgres>("postgres-accounts")
            .Append<RuntimeConfigComponent>()
            .Append<SnapshotWorkerComponent>()
            .Append<AccountSnapshots>());
    return 0;
  } catch (const std::exception& error) {
    std::cerr << error.what() << std::endl;
    return 1;
  }
}
