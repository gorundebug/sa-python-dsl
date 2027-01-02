#include <chrono>
#include <iostream>
#include <memory>
#include <stdexcept>
#include <vector>
#include <userver/components/minimal_component_list.hpp>
#include <userver/components/run.hpp>
#include <userver/testsuite/testsuite_support.hpp>
#include "quoteworker/internal/app/service.hpp"

namespace {
using namespace std::chrono_literals;
using supplier_quotes::quote_worker::types::Price;
using supplier_quotes::quote_worker::app::QuoteWorkerComponent;
using supplier_quotes::quote_worker::app::RuntimeConfigComponent;
using Entry = std::shared_ptr<servicelib::ISubStreamHandle<Price, Price>>;

void check(const Entry& entry, Price value, Price expected) {
  std::vector<Price> answers;
  entry->consume(servicelib::MessageContext(servicelib::Context{}.bounded(5s)),
                 servicelib::Payload<Price>::make(value),
                 std::make_shared<servicelib::SubStreamCollectorFunc<Price>>(
                     [&answers](servicelib::MessageContext, const Price& result) {
                       answers.push_back(result);
                       return true;
                     }));
  if (answers != std::vector<Price>{expected}) throw std::runtime_error("unexpected supplier quote");
}

class SupplierQuotes final : public userver::components::ComponentBase {
 public:
  static constexpr std::string_view kName = "supplier-quotes";
  SupplierQuotes(const userver::components::ComponentConfig& config,
                 const userver::components::ComponentContext& context)
      : ComponentBase(config, context) {
    auto& service = context.FindComponent<QuoteWorkerComponent>().service();
    check(service.getComparePricesSubStream(), 100, 99);
    check(service.getNegotiatePricesSubStream(), 100, 101);
    check(service.getFindAcceptablePriceSubStream(), 100, 99);
    check(service.getFindAcceptablePriceSubStream(), 1, 0);
    const std::vector<Price> references{12, 4, 8};
    std::vector<Price> expanded;
    service.getExpandQuoteReferencesSubStream()->consume(
        servicelib::MessageContext(servicelib::Context{}.bounded(5s)),
        servicelib::Payload<supplier_quotes::quote_worker::types::PriceReferences>::make(references),
        std::make_shared<servicelib::SubStreamCollectorFunc<Price>>(
            [&expanded, &references](servicelib::MessageContext, const Price& price) {
              expanded.push_back(price);
              return expanded.size() == references.size();
            }));
    if (expanded != references) throw std::runtime_error("unexpected expanded references");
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
    service-quote-worker: {}
    supplier-quotes: {}
)";
}  // namespace

int main() {
  try {
    userver::components::RunOnce(userver::components::InMemoryConfig{std::string(kConfig)},
        userver::components::MinimalComponentList()
            .Append<userver::components::TestsuiteSupport>()
            .Append<RuntimeConfigComponent>()
            .Append<QuoteWorkerComponent>()
            .Append<SupplierQuotes>());
    return 0;
  } catch (const std::exception& error) {
    std::cerr << error.what() << std::endl;
    return 1;
  }
}
