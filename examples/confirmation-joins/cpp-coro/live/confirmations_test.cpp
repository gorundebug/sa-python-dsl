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
#include "reconciliationworker/config/config.generated.hpp"
#include "reconciliationworker/internal/app/service.hpp"

namespace {
using namespace std::chrono_literals;
using confirmation_joins::reconciliation_worker::types::ConfirmationReference;
using confirmation_joins::reconciliation_worker::types::ConfirmationCount;
using confirmation_joins::reconciliation_worker::app::Service;
using Task = boost::asio::awaitable<void>;
using Entry = std::shared_ptr<servicelib::ISubStreamHandle<ConfirmationReference, ConfirmationCount>>;

Task check(Entry entry, ConfirmationReference value, std::vector<ConfirmationCount> expected) {
  std::vector<ConfirmationCount> answers;
  co_await entry->consume(servicelib::MessageContext(servicelib::Context{}.bounded(5s)),
      servicelib::Payload<ConfirmationReference>::make(value),
      std::make_shared<servicelib::SubStreamCollectorFunc<ConfirmationCount>>(
          [&answers, final_count = expected.back()](servicelib::MessageContext, const ConfirmationCount& result) -> boost::asio::awaitable<bool> {
            answers.push_back(result);
            co_return result == 0 || result == final_count;
          }));
  if (answers != expected) throw std::runtime_error("unexpected confirmation count");
}

Task checkConfirmations(Service& service) {
  for (int attempt = 0; attempt < 3; ++attempt) {
    const auto reference = std::to_string(std::chrono::steady_clock::now().time_since_epoch().count()) + "-" + std::to_string(attempt);
    co_await check(service.getBothConfirmationsSubStream(), reference + "-BothConfirmations", std::vector<ConfirmationCount>{2});
    co_await check(service.getOrderFirstSubStream(), reference + "-OrderFirst", std::vector<ConfirmationCount>{1, 2});
    co_await check(service.getPaymentFirstSubStream(), reference + "-PaymentFirst", std::vector<ConfirmationCount>{1, 2});
    co_await check(service.getAnyConfirmationSubStream(), reference + "-AnyConfirmation", std::vector<ConfirmationCount>{1, 2});
    co_await check(service.getAllConfirmationsSubStream(), reference + "-AllConfirmations", std::vector<ConfirmationCount>{3});
    co_await check(service.getDiskConfirmationsSubStream(), reference + "-DiskConfirmations", std::vector<ConfirmationCount>{3});
    co_await check(service.getRemoteConfirmationsSubStream(), reference + "-RemoteConfirmations", std::vector<ConfirmationCount>{3});
  }
}
}  // namespace

int main() {
  try {
    auto& logger = servicelib::logging::createLogsEngine(servicelib::logging::LogsEngineType::kBoost);
    auto& metrics = servicelib::metrics::NoopMetrics::instance();
    servicelib::config::ConfigLoader<confirmation_joins::reconciliation_worker::config::Config> loader(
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
      wait(checkConfirmations(*service));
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
