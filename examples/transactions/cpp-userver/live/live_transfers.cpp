// Runs the generated service on a disposable PostgreSQL with schema.sql applied.
#include <atomic>
#include <chrono>
#include <cstdint>
#include <cstdlib>
#include <exception>
#include <iostream>
#include <memory>
#include <optional>
#include <stdexcept>
#include <string>
#include <string_view>
#include <tuple>
#include <utility>
#include <vector>

#include <userver/clients/dns/component.hpp>
#include <userver/components/minimal_component_list.hpp>
#include <userver/components/run.hpp>
#include <userver/storages/postgres/cluster.hpp>
#include <userver/storages/postgres/component.hpp>
#include <userver/testsuite/testsuite_support.hpp>
#include <userver/utils/async.hpp>

#include "transferworker/internal/app/service.hpp"

namespace {
using namespace std::chrono_literals;
using transfers::transfer_worker::app::RuntimeConfigComponent;
using transfers::transfer_worker::app::TransferWorkerComponent;
using transfers::transfer_worker::types::TransferKind;
using transfers::transfer_worker::types::TransferRequest;
using transfers::transfer_worker::types::TransferResult;
namespace pg = userver::storages::postgres;

template <typename T>
using Entry = std::shared_ptr<servicelib::ISubStreamHandle<T, TransferResult>>;
using State = std::tuple<std::int64_t, std::int64_t, std::int64_t>;

void check(bool condition, std::string_view message) {
  if (!condition) throw std::runtime_error("check failed: " + std::string(message));
}

template <typename T>
TransferResult ask(const Entry<T>& entry, T value) {
  std::vector<TransferResult> answers;
  entry->consume(servicelib::MessageContext(servicelib::Context{}.bounded(20s)),
                 servicelib::Payload<T>::make(std::move(value)),
                 std::make_shared<servicelib::SubStreamCollectorFunc<TransferResult>>(
                     [&answers](servicelib::MessageContext, const TransferResult& result) {
                       answers.push_back(result);
                       return true;
                     }));
  check(answers.size() == 1, "one answer");
  return answers.front();
}

class LiveTransfers final : public userver::components::ComponentBase {
 public:
  static constexpr std::string_view kName = "live-transfers";

  LiveTransfers(const userver::components::ComponentConfig& config,
                const userver::components::ComponentContext& context)
      : ComponentBase(config, context),
        money_(context.FindComponent<TransferWorkerComponent>().service().getTransferMoneySubStream()),
        journal_(context.FindComponent<TransferWorkerComponent>().service().getJournalSubStream()),
        cluster_(context.FindComponent<userver::components::Postgres>("postgres-observer")
                     .GetCluster()) {
    run();
  }

 private:
  const pg::CommandControl kLimits{10s, 9s};

  TransferResult transfer(const std::string& id, const std::string& from, const std::string& to,
                          std::int64_t amount) const {
    auto answer = ask(money_, TransferRequest{id, from, to, amount});
    check(answer.requestId == id, "the answer of " + id);
    return answer;
  }

  State state() const {
    return cluster_
        ->Execute(pg::ClusterHostType::kMaster, kLimits,
                  "SELECT (SELECT balance FROM accounts WHERE id = 'a'),"
                  "       (SELECT balance FROM accounts WHERE id = 'b'),"
                  "       (SELECT count(*) FROM journal)")
        .AsSingleRow<State>(pg::kRowTag);
  }

  // Repeats a transfer after every conflict.
  void client(int index, std::atomic<int>& conflicts) const {
    const bool forward = index % 2 == 0;
    for (int attempt = 0; attempt < 200; ++attempt) {
      const auto answer = transfer("client-" + std::to_string(index), forward ? "a" : "b",
                                   forward ? "b" : "a", 1);
      if (answer.kind == TransferKind::kCompleted) return;
      check(answer.detail.find("transaction conflict") != std::string::npos, answer.detail);
      ++conflicts;
    }
    throw std::runtime_error("the client never succeeded");
  }

  void run() const {
    cluster_->Execute(
        pg::ClusterHostType::kMaster, kLimits,
        "INSERT INTO accounts VALUES ('a', 100), ('b', 0), ('full', 9223372036854775807)");
    const auto first = transfer("one", "a", "b", 30);
    check(first.kind == TransferKind::kCompleted && first.balance == 70, first.detail);
    check(state() == State{70, 30, 1}, "the first transfer");

    // Refused before opening, by a handler, by missing data, by the store in
    // the middle of the body, and in a nested SubStream.
    struct Refusal final {
      std::string id, to;
      std::int64_t amount;
      std::string detail;
    };
    for (const auto& refusal : std::vector<Refusal>{{"zero", "b", 0, "must be positive"},
                                                    {"two", "b", 71, "insufficient funds"},
                                                    {"three", "nobody", 10, "does not exist"},
                                                    {"four", "full", 10, "out of range"},
                                                    {"one", "b", 10, "duplicate key"}}) {
      const auto answer = transfer(refusal.id, "a", refusal.to, refusal.amount);
      check(answer.kind == TransferKind::kFailed &&
                answer.detail.find(refusal.detail) != std::string::npos,
            refusal.detail + ": " + answer.detail);
      check(state() == State{70, 30, 1}, "nothing is left of: " + refusal.detail);
    }

    // Serializable transfers in both directions: a conflict is a failed result
    // that the client repeats, and no money appears or disappears.
    std::atomic<int> conflicts{0};
    std::vector<userver::engine::TaskWithResult<void>> clients;
    for (int index = 0; index < 8; ++index)
      clients.push_back(
          userver::utils::Async("client", [this, index, &conflicts] { client(index, conflicts); }));
    for (auto& task : clients) task.Get();
    check(conflicts > 0, "concurrent transfers conflict");
    check(state() == State{70, 30, 9}, "concurrent transfers");

    // Outside a transaction the same Statement has no connection to use.
    const auto outside = ask(journal_, TransferResult{});
    check(outside.detail.find("only inside a Transaction") != std::string::npos, outside.detail);
    check(state() == State{70, 30, 9}, "a statement outside");

    check(cluster_
                  ->Execute(pg::ClusterHostType::kMaster, kLimits,
                            "SELECT count(*) FROM pg_stat_activity WHERE datname = "
                            "current_database() AND state LIKE 'idle in transaction%'")
                  .AsSingleRow<std::int64_t>() == 0,
          "no transaction is open");
    std::cout << "live transfers passed, conflicts: " << conflicts << std::endl;
  }

  Entry<TransferRequest> money_;
  Entry<TransferResult> journal_;
  pg::ClusterPtr cluster_;
};

// The parts of the generated static_config.yaml that the graph needs.
constexpr std::string_view kConfig = R"(
components_manager:
  task_processors:
    main-task-processor: {worker_threads: 4}
    fs-task-processor: {worker_threads: 4}
  default_task_processor: main-task-processor
  components:
    logging:
      fs-task-processor: fs-task-processor
      loggers:
        default: {file_path: '@stderr', level: warning, overflow_behavior: discard}
    testsuite-support: {}
    dns-client: {fs-task-processor: fs-task-processor}
    postgres-accounts: &postgres
      dbconnection#env: ACCOUNTS_CONNECTION_STRING
      blocking_task_processor: fs-task-processor
      min_pool_size: 1
      max_pool_size: 4
      connlimit_mode: manual
    postgres-observer: *postgres
    servicelib-runtime:
      config-path: live/config.yaml
      fs-task-processor: fs-task-processor
    service-transfer-worker: {}
    live-transfers: {}
)";
}  // namespace

int main() {
  try {
    userver::components::RunOnce(
        userver::components::InMemoryConfig{std::string(kConfig)},
        userver::components::MinimalComponentList()
            .Append<userver::components::TestsuiteSupport>()
            .Append<userver::clients::dns::Component>()
            .Append<userver::components::Postgres>("postgres-accounts")
            .Append<userver::components::Postgres>("postgres-observer")
            .Append<RuntimeConfigComponent>()
            .Append<TransferWorkerComponent>()
            .Append<LiveTransfers>());
    return 0;
  } catch (const std::exception& error) {
    std::cerr << error.what() << std::endl;
    return 1;
  }
}
