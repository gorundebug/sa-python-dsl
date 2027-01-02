#pragma once

#include <exception>
#include "quote_json.hpp"
#include <memory>
#include <stdexcept>
#include <string>
#include <utility>
#include <variant>

#include <userver/engine/task/task_with_result.hpp>
#include <userver/utils/async.hpp>
#include <handlers/quote_api/submitquoteclientendpoint/requests.hpp>
#include <handlers/quote_api/submitquoteclientendpoint/responses.hpp>
#include <quoteworker/internal/types/quote_message.hpp>

#include <servicelib/runtime/common.hpp>
#include <servicelib/runtime/config/endpoint_types.hpp>
#include <servicelib/runtime/environment/environment.hpp>
#include <servicelib/datasource/http/userver.hpp>


namespace quote_http::quote_worker::functions {

// User-owned HTTP mapping. servicelib owns request correlation, cancellation,
// metrics and graceful shutdown; this type only maps transport values.
struct SubmitQuoteClientSource final {
  using State = std::monostate;
  using Request = handlers::quote_api::submitquoteclientendpoint::Request;
  using Response = handlers::quote_api::submitquoteclientendpoint::Response;


  servicelib::BeginResult<State> beginRequest(
      servicelib::MessageContext context, auto&,
      servicelib::datasource::http::HandlerData&) const {
    return {std::move(context), {}};
  }

  void consumeMessage(
      servicelib::MessageContext context, auto& stream, State&,
      servicelib::datasource::http::HandlerData& data, auto resultContext) const {
    auto value = decodeQuote(data.request.RequestBody());
    if (!validQuoteId(value.id)) { data.response.SetStatus(userver::server::http::HttpStatus::kBadRequest); data.setResponseBody("invalid quote identifier"); throw std::invalid_argument("invalid quote identifier"); }
    resultContext.setResultCallback(value.id, [resultContext](servicelib::MessageContext, auto&, State&, const types::QuoteMessage& result, servicelib::datasource::http::HandlerData& response) mutable {
      response.setResponseBody(encodeQuote(result));
      resultContext.done();
      return true;
    });
    stream.collect(std::move(context), std::move(value));
  }

  std::string getMessageId(
      servicelib::MessageContext, auto&, State&,
      const quote_http::quote_worker::types::QuoteMessage& value) const {
    return value.id;
  }

  void endRequest(
      servicelib::MessageContext, auto&, std::exception_ptr, State&,
      servicelib::datasource::http::HandlerData&) const noexcept {}
};

struct SubmitQuoteClientSourceDependencies {};

inline userver::engine::TaskWithResult<std::unique_ptr<SubmitQuoteClientSource>> MakeSubmitQuoteClientSource(
    servicelib::Context context, const servicelib::config::HttpEndpointConfig& config,
    servicelib::IServiceEnvironment& environment, const SubmitQuoteClientSourceDependencies* dependencies) {
  return userver::utils::Async(
      "make-submit_quote_client_source", [context = std::move(context), &environment, &config, dependencies]() mutable {
        (void)context;
        (void)environment;
        (void)config;
        (void)dependencies;
        return std::make_unique<SubmitQuoteClientSource>();
      });
}

}  // namespace quote_http::quote_worker::functions
