// Runs the generated service on a disposable PostgreSQL with schema.sql applied.
#include <atomic>
#include <chrono>
#include <cstdint>
#include <cstdlib>
#include <exception>
#include <future>
#include <iostream>
#include <memory>
#include <stdexcept>
#include <string>
#include <string_view>
#include <utility>
#include <vector>

#include <boost/asio/co_spawn.hpp>
#include <boost/asio/use_future.hpp>

#include <servicelib/dataquery/postgres/connect.hpp>
#include <servicelib/runtime/config/loader.hpp>
#include <servicelib/runtime/detail/coro_runtime.hpp>
#include <servicelib/runtime/logging/logging.hpp>

#include "transferworker/config/config.generated.hpp"
#include "transferworker/internal/app/service.hpp"

namespace {
using namespace std::chrono_literals;
using transfers::transfer_worker::app::Service;
using transfers::transfer_worker::types::TransferKind;
using transfers::transfer_worker::types::TransferRequest;
using transfers::transfer_worker::types::TransferResult;
namespace pg = servicelib::dataquery::postgres;

template <typename T = void>
using Task = boost::asio::awaitable<T>;
template <typename T>
using Entry = std::shared_ptr<servicelib::ISubStreamHandle<T, TransferResult>>;

void check(bool condition, const std::string& message) {
  if (!condition) throw std::runtime_error("check failed: " + message);
}

servicelib::Context limited() { return servicelib::Context{}.bounded(20s); }
servicelib::MessageContext message() { return servicelib::MessageContext(limited()); }

template <typename T>
Task<TransferResult> ask(Entry<T> entry, T value) {
  std::vector<TransferResult> answers;
  co_await entry->consume(
      message(), servicelib::Payload<T>::make(std::move(value)),
      std::make_shared<servicelib::SubStreamCollectorFunc<TransferResult>>(
          [&answers](servicelib::MessageContext, const TransferResult& result) -> Task<bool> {
            answers.push_back(result);
            co_return true;
          }));
  check(answers.size() == 1, "one answer");
  co_return answers.front();
}

class LiveTransfers final {
 public:
  LiveTransfers(Service& service, std::string dsn, boost::asio::any_io_executor executor)
      : money_(service.getTransferMoneySubStream()),
        journal_(service.getJournalSubStream()),
        dsn_(std::move(dsn)),
        executor_(std::move(executor)) {}

  Task<> run() {
    observer_ = co_await pg::connect(message(), dsn_, 5s);
    co_await query("INSERT INTO accounts VALUES ('a', 100), ('b', 0), ('full', 9223372036854775807)",
                   false);
    const auto first = co_await transfer("one", "a", "b", 30);
    check(first.kind == TransferKind::kCompleted && first.balance == 70, first.detail);
    check(co_await state() == "70 30 1", "the first transfer");

    // Refused before opening, by a handler, by missing data, by the store in
    // the middle of the body, and in a nested SubStream.
    struct Refusal final {
      std::string id, to;
      std::int64_t amount;
      std::string detail;
    };
    const std::vector<Refusal> refusals{{"zero", "b", 0, "must be positive"},
                                        {"two", "b", 71, "insufficient funds"},
                                        {"three", "nobody", 10, "does not exist"},
                                        {"four", "full", 10, "SQLSTATE 22003"},
                                        {"one", "b", 10, "SQLSTATE 23505"}};
    for (const auto& refusal : refusals) {
      const auto answer = co_await transfer(refusal.id, "a", refusal.to, refusal.amount);
      check(answer.kind == TransferKind::kFailed &&
                answer.detail.find(refusal.detail) != std::string::npos,
            refusal.detail + ": " + answer.detail);
      check(co_await state() == "70 30 1", "nothing is left of: " + refusal.detail);
    }

    // Serializable transfers in both directions: a conflict is a failed result
    // that the client repeats, and no money appears or disappears.
    std::atomic<int> conflicts{0};
    std::vector<std::future<void>> clients;
    for (int index = 0; index < 8; ++index)
      clients.push_back(
          boost::asio::co_spawn(executor_, client(index, conflicts), boost::asio::use_future));
    // This coroutine blocks one of the workers; the clients use the others.
    for (auto& finished : clients) finished.get();
    check(conflicts > 0, "concurrent transfers conflict");
    check(co_await state() == "70 30 9", "concurrent transfers");

    // Outside a transaction the same Statement has no connection to use.
    const auto outside = co_await ask(journal_, TransferResult{});
    check(outside.detail.find("only inside a Transaction") != std::string::npos, outside.detail);
    check(co_await state() == "70 30 9", "a statement outside");

    check(co_await query("SELECT count(*) FROM pg_stat_activity WHERE datname = current_database()"
                         " AND state LIKE 'idle in transaction%'") == "0",
          "no transaction is open");
    std::cout << "live transfers passed, conflicts: " << conflicts << std::endl;
  }

 private:
  Task<TransferResult> transfer(std::string id, std::string from, std::string to,
                                std::int64_t amount) {
    auto answer = co_await ask(money_, TransferRequest{id, from, to, amount});
    check(answer.requestId == id, "the answer of " + id);
    co_return answer;
  }

  // The first column of the last row.
  Task<std::string> query(std::string sql, bool rows = true) {
    std::string value;
    auto receive = [&value](PGresult& result) -> Task<> {
      if (PQntuples(&result) > 0) value = PQgetvalue(&result, 0, 0);
      co_return;
    };
    const pg::Statement statement{std::move(sql), {}};
    co_await observer_->query(message(), statement, rows, pg::Readiness{}, receive);
    co_return value;
  }

  // Both balances and the number of journal entries.
  Task<std::string> state() {
    return query(
        "SELECT concat_ws(' ', (SELECT balance FROM accounts WHERE id = 'a'),"
        "                      (SELECT balance FROM accounts WHERE id = 'b'),"
        "                      (SELECT count(*) FROM journal))");
  }

  // Repeats a transfer after every conflict.
  Task<> client(int index, std::atomic<int>& conflicts) {
    const bool forward = index % 2 == 0;
    for (int attempt = 0; attempt < 200; ++attempt) {
      const auto answer = co_await transfer("client-" + std::to_string(index), forward ? "a" : "b",
                                            forward ? "b" : "a", 1);
      if (answer.kind == TransferKind::kCompleted) co_return;
      check(answer.detail.find("transaction conflict") != std::string::npos, answer.detail);
      ++conflicts;
    }
    throw std::runtime_error("the client never succeeded");
  }

  Entry<TransferRequest> money_;
  Entry<TransferResult> journal_;
  std::string dsn_;
  boost::asio::any_io_executor executor_;
  std::unique_ptr<pg::Connection> observer_;
};
}  // namespace

int main() {
  try {
    auto& logger =
        servicelib::logging::createLogsEngine(servicelib::logging::LogsEngineType::kBoost);
    auto& metrics = servicelib::metrics::NoopMetrics::instance();
    // The connection string comes from ACCOUNTS_CONNECTION_STRING.
    servicelib::config::ConfigLoader<transfers::transfer_worker::config::Config> loader(
        {.configPath = "config/config.yaml", .overridePath = "config/overrides.yaml"}, {}, logger,
        metrics, "");
    static_cast<void>(loader.Load());
    const auto config = loader.GetConfig();
    servicelib::async::CoroRuntime runtime(
        {.workers = 4, .unhandledException = {}, .metrics = &metrics});
    runtime.start();
    const auto wait = [&runtime](Task<> task) {
      boost::asio::co_spawn(runtime.executor(), std::move(task), boost::asio::use_future).get();
    };

    // A bounded shutdown needs shared ownership, as in the generated main.
    auto service = std::make_shared<Service>(runtime.executor(), config, logger, metrics);
    service->setShutdownLifetime(service);
    std::exception_ptr failure;
    try {
      wait(service->start({}));
      LiveTransfers live(*service, config->dataConnectors.accounts.connectionString,
                         runtime.executor());
      wait(live.run());
    } catch (...) {
      failure = std::current_exception();
    }
    wait(service->stop(limited()));
    wait(service->waitStopped(limited()));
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
