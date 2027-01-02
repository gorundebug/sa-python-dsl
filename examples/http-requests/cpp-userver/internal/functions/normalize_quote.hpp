#pragma once

#include <chrono>
#include <algorithm>
#include <string>
#include <cstddef>
#include <memory>
#include <stdexcept>
#include <tuple>
#include <utility>
#include <vector>

#include <userver/engine/task/task_with_result.hpp>
#include <userver/utils/async.hpp>
#include <quoteworker/internal/types/quote_message.hpp>

#include <servicelib/runtime/context.hpp>
#include <servicelib/runtime/common.hpp>
#include <servicelib/runtime/consumer.hpp>
#include <servicelib/runtime/base.hpp>
#include <servicelib/runtime/consumer.hpp>
#include <servicelib/runtime/config/stream_types.hpp>
#include <servicelib/runtime/environment/environment.hpp>


namespace quote_http::quote_worker::functions {

// User-owned callable. Its operator is checked by servicelib::StreamFunction
// when the generated stream graph binds it to an operator.
struct NormalizeQuote final {
  std::string prefix;
  template <typename Output>
  void operator()(servicelib::MessageContext context,
                  servicelib::IStream& stream,
                  const quote_http::quote_worker::types::QuoteMessage& value,
                  Output&& out) const {
    (void)stream;
    auto result = value;
    const auto start = result.text.find_first_not_of(" \t\r\n");
    result.text = start == std::string::npos ? std::string{} : result.text.substr(start, result.text.find_last_not_of(" \t\r\n") - start + 1);
    std::transform(result.text.begin(), result.text.end(), result.text.begin(), [](unsigned char ch) { return static_cast<char>(ch >= 'a' && ch <= 'z' ? ch - 'a' + 'A' : ch); });
    result.text = prefix + result.text;
    out.out(std::move(context), std::move(result));
  }
};

struct NormalizeQuoteDependencies {};

inline userver::engine::TaskWithResult<std::unique_ptr<NormalizeQuote>> MakeNormalizeQuote(
    servicelib::Context context, const servicelib::config::MapStreamConfig& config,
    servicelib::IServiceEnvironment& environment, const NormalizeQuoteDependencies* dependencies) {
  return userver::utils::Async(
      "make-normalize_quote", [context = std::move(context), config, &environment, dependencies]() mutable {
        (void)context;
        (void)environment;
        (void)dependencies;
        (void)config;
        return std::make_unique<NormalizeQuote>(NormalizeQuote{config.Properties().String("prefix", "")});
      });
}

}  // namespace quote_http::quote_worker::functions
