#include <chrono>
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
#include "quoteworker/config/config.generated.hpp"
#include "quoteworker/internal/app/service.hpp"

namespace {
using namespace std::chrono_literals;
using supplier_quotes::quote_worker::types::Price;
using supplier_quotes::quote_worker::app::Service;
using Task = boost::asio::awaitable<void>;
using Entry = std::shared_ptr<servicelib::ISubStreamHandle<Price, Price>>;

Task check(Entry entry, Price value, Price expected) {
  std::vector<Price> answers;
  co_await entry->consume(servicelib::MessageContext(servicelib::Context{}.bounded(5s)),
      servicelib::Payload<Price>::make(value),
      std::make_shared<servicelib::SubStreamCollectorFunc<Price>>(
          [&answers](servicelib::MessageContext, const Price& result) -> boost::asio::awaitable<bool> {
            answers.push_back(result);
            co_return true;
          }));
  if (answers != std::vector<Price>{expected}) throw std::runtime_error("unexpected supplier quote");
}

Task checkQuotes(Service& service) {
  co_await check(service.getComparePricesSubStream(), 100, 99);
  co_await check(service.getNegotiatePricesSubStream(), 100, 101);
  co_await check(service.getFindAcceptablePriceSubStream(), 100, 99);
  co_await check(service.getFindAcceptablePriceSubStream(), 1, 0);
    const std::vector<Price> references{12, 4, 8};
    std::vector<Price> expanded;
    co_await service.getExpandQuoteReferencesSubStream()->consume(
        servicelib::MessageContext(servicelib::Context{}.bounded(5s)),
        servicelib::Payload<supplier_quotes::quote_worker::types::PriceReferences>::make(references),
        std::make_shared<servicelib::SubStreamCollectorFunc<Price>>(
            [&expanded, &references](servicelib::MessageContext, const Price& price) -> boost::asio::awaitable<bool> {
              expanded.push_back(price);
              co_return expanded.size() == references.size();
            }));
    if (expanded != references) throw std::runtime_error("unexpected expanded references");
}
}  // namespace

int main() {
  try {
    auto& logger = servicelib::logging::createLogsEngine(servicelib::logging::LogsEngineType::kBoost);
    auto& metrics = servicelib::metrics::NoopMetrics::instance();
    servicelib::config::ConfigLoader<supplier_quotes::quote_worker::config::Config> loader(
        {.configPath = "config/config.yaml", .overridePath = "config/overrides.yaml"}, {}, logger, metrics, "");
    static_cast<void>(loader.Load());
    servicelib::async::CoroRuntime runtime({.workers = 4, .unhandledException = {}, .metrics = &metrics});
    runtime.start();
    const auto wait = [&runtime](Task task) {
      boost::asio::co_spawn(runtime.executor(), std::move(task), boost::asio::use_future).get();
    };
    auto service = std::make_shared<Service>(runtime.executor(), loader.GetConfig(), logger, metrics);
    service->setShutdownLifetime(service);
    std::exception_ptr failure;
    try {
      wait(service->start({}));
      wait(checkQuotes(*service));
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
