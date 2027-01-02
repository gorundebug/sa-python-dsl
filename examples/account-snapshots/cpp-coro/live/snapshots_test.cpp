#include <chrono>
#include <string>
#include <future>
#include <iostream>
#include <memory>
#include <stdexcept>
#include <vector>
#include <boost/asio/co_spawn.hpp>
#include <boost/asio/use_future.hpp>
#include <servicelib/runtime/config/loader.hpp>
#include <servicelib/runtime/detail/coro_runtime.hpp>
#include <servicelib/runtime/logging/logging.hpp>
#include "snapshotworker/config/config.generated.hpp"
#include "snapshotworker/internal/app/service.hpp"

namespace {
using namespace std::chrono_literals;
using account_snapshots::snapshot_worker::types::AccountIdentifier;
using account_snapshots::snapshot_worker::types::BalanceSnapshot;
using account_snapshots::snapshot_worker::app::Service;
using Task = boost::asio::awaitable<void>;
using Entry = std::shared_ptr<servicelib::ITransactionHandle<AccountIdentifier, BalanceSnapshot>>;

Task check(Entry entry, AccountIdentifier account, std::string isolation) {
  std::vector<BalanceSnapshot> answers;
  co_await entry->consume(servicelib::MessageContext(servicelib::Context{}.bounded(10s)),
      servicelib::Payload<AccountIdentifier>::make(account),
      std::make_shared<servicelib::TransactionCollectorFunc<BalanceSnapshot>>(
          [&answers](servicelib::MessageContext, const BalanceSnapshot& result) -> boost::asio::awaitable<servicelib::TransactionDecision> {
            answers.push_back(result);
            co_return result.failure.empty() ? servicelib::TransactionDecision::kCommit : servicelib::TransactionDecision::kRollback;
          }));
  if (answers.size() != 1) throw std::runtime_error("expected one snapshot");
  const auto& result = answers.front();
  if (result.accountId != account || result.found != (account == "a") || result.balance != (account == "a" ? 125 : 0) || result.isolation != isolation || !result.readOnly || !result.failure.empty()) {
    throw std::runtime_error("unexpected account snapshot: " + result.failure);
  }
}

Task checkSnapshots(Service& service) {
  co_await check(service.getReadCommittedBalanceTransaction(), "a", "read committed");
  co_await check(service.getReadCommittedBalanceTransaction(), "a' OR 1=1 --", "read committed");
  co_await check(service.getRepeatableReadBalanceTransaction(), "a", "repeatable read");
  co_await check(service.getRepeatableReadBalanceTransaction(), "a' OR 1=1 --", "repeatable read");
}
}  // namespace

int main() {
  try {
    auto& logger = servicelib::logging::createLogsEngine(servicelib::logging::LogsEngineType::kBoost);
    auto& metrics = servicelib::metrics::NoopMetrics::instance();
    servicelib::config::ConfigLoader<account_snapshots::snapshot_worker::config::Config> loader(
        {.configPath = "config/config.yaml", .overridePath = "config/overrides.yaml"}, {}, logger, metrics, "");
    static_cast<void>(loader.Load());
    servicelib::async::CoroRuntime runtime({.workers = 4, .unhandledException = {}, .metrics = &metrics, .blockingWorkers = 4});
    runtime.start();
    const auto wait = [&runtime](Task task) {
      boost::asio::co_spawn(runtime.executor(), std::move(task), boost::asio::use_future).get();
    };
    auto service = std::make_shared<Service>(runtime.executor(), loader.GetConfig(), logger, metrics);
    service->setShutdownLifetime(service);
    std::exception_ptr failure;
    try {
      wait(service->start({}));
      wait(checkSnapshots(*service));
    } catch (...) {
      failure = std::current_exception();
    }
    wait(service->stop(servicelib::Context{}.bounded(5s)));
    wait(service->waitStopped(servicelib::Context{}.bounded(5s)));
    service.reset();
    runtime.stop();
    runtime.join();
    if (failure) std::rethrow_exception(failure);
    return 0;
  } catch (const std::exception& error) {
    std::cerr << error.what() << std::endl;
    return 1;
  }
}
