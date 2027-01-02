#pragma once

#include <exception>
#include "quote_json.hpp"
#include <memory>
#include <stdexcept>
#include <string>
#include <utility>
#include <variant>

#include <userver/engine/task/task_with_result.hpp>
#include <userver/logging/log.hpp>
#include <userver/utils/async.hpp>
#include <handlers/quote_api/submitquoteendpoint/requests.hpp>
#include <handlers/quote_api/submitquoteendpoint/responses.hpp>
#include <quoteworker/internal/types/quote_message.hpp>

#include <servicelib/runtime/common.hpp>
#include <servicelib/runtime/config/endpoint_types.hpp>
#include <servicelib/runtime/environment/environment.hpp>
#include <servicelib/datasink/http/userver.hpp>


namespace quote_http::quote_worker::functions {

// User-owned HTTP mapping. servicelib owns request correlation, cancellation,
// metrics and graceful shutdown; this type only maps transport values.
struct SubmitQuoteSink final {
  std::string url;
  using State = std::monostate;


  servicelib::BeginResult<State> beginRequest(
      servicelib::MessageContext context, auto&) const {
    return {std::move(context), {}};
  }

  void consumeMessage(
      servicelib::MessageContext, auto&, State&, const quote_http::quote_worker::types::QuoteMessage& value,
      servicelib::datasink::http::Requester& requester) const {
    auto& request = requester.newRequest("POST", url, encodeQuote(value));
    request.headers[std::string{"Content-Type"}] = "application/json";
  }

  void handleResponse(
      servicelib::MessageContext context, auto& stream, State&,
      const servicelib::datasink::http::Response& response) const {
    if (static_cast<int>(response.status) != 200) throw std::runtime_error("unexpected HTTP status " + std::to_string(static_cast<int>(response.status)) + " for " + url);
    stream.collect(std::move(context), decodeQuote(response.body));
  }

  void endRequest(
      servicelib::MessageContext, auto&, std::exception_ptr error,
      State&) const noexcept {
    if (!error) return;
    try { std::rethrow_exception(error); }
    catch (const std::exception& failure) { LOG_ERROR() << "Quote request failed: " << failure.what(); }
    catch (...) { LOG_ERROR() << "Quote request failed"; }
  }
};

struct SubmitQuoteSinkDependencies {};

inline userver::engine::TaskWithResult<std::unique_ptr<SubmitQuoteSink>> MakeSubmitQuoteSink(
    servicelib::Context context, const servicelib::config::HttpEndpointConfig& config,
    servicelib::IServiceEnvironment& environment, const SubmitQuoteSinkDependencies* dependencies) {
  return userver::utils::Async(
      "make-submit_quote_sink", [context = std::move(context), &environment, &config, dependencies]() mutable {
        (void)context;
        (void)environment;
        (void)config;
        (void)dependencies;
        return std::make_unique<SubmitQuoteSink>(SubmitQuoteSink{config.Properties().String("base_url", "http://127.0.0.1:8080") + config.path});
      });
}

}  // namespace quote_http::quote_worker::functions
