#pragma once

#include <exception>
#include "quote_json.hpp"
#include <memory>
#include <stdexcept>
#include <string>
#include <utility>
#include <variant>

#include <boost/asio/awaitable.hpp>
#include <handlers/quote_api/readquoteclientendpoint/requests.hpp>
#include <handlers/quote_api/readquoteclientendpoint/responses.hpp>
#include <quoteworker/internal/types/quote_message.hpp>

#include <servicelib/runtime/common.hpp>
#include <servicelib/runtime/config/endpoint_types.hpp>
#include <servicelib/runtime/environment/environment.hpp>
#include <servicelib/datasource/http/beast.hpp>


namespace quote_http::quote_worker::functions {

// User-owned HTTP mapping. servicelib owns request correlation, cancellation,
// metrics and graceful shutdown; this type only maps transport values.
struct ReadQuoteClientSource final {
  using State = std::monostate;
  using Request = handlers::quote_api::readquoteclientendpoint::Request;
  using Response = handlers::quote_api::readquoteclientendpoint::Response;


  boost::asio::awaitable<servicelib::BeginResult<State>> beginRequest(
      servicelib::MessageContext context, auto&,
      servicelib::datasource::http::HandlerData&) const {
    co_return servicelib::BeginResult<State>{std::move(context), {}};
  }

  boost::asio::awaitable<void> consumeMessage(
      servicelib::MessageContext context, auto& stream, State&,
      servicelib::datasource::http::HandlerData& data, auto resultContext) const {
    const auto marker = data.request.target.find("?request=");
    const auto id = marker == std::string::npos ? std::string{} : data.request.target.substr(marker + 9);
    types::QuoteMessage value{id, "quote " + id};
    if (!validQuoteId(value.id)) { data.response.status = 400; data.setResponseBody("invalid quote identifier"); throw std::invalid_argument("invalid quote identifier"); }
    resultContext.setResultCallback(value.id, [resultContext](servicelib::MessageContext, auto&, State&, const types::QuoteMessage& result, servicelib::datasource::http::HandlerData& response) mutable -> boost::asio::awaitable<bool> {
      response.setResponseBody(encodeQuote(result));
      resultContext.done();
      co_return true;
    });
    co_await stream.collect(std::move(context), std::move(value));
    co_return;
  }

  boost::asio::awaitable<std::string> getMessageId(
      servicelib::MessageContext, auto&, State&,
      const quote_http::quote_worker::types::QuoteMessage& value) const {
    co_return value.id;
  }

  boost::asio::awaitable<void> endRequest(
      servicelib::MessageContext, auto&, std::exception_ptr, State&,
      servicelib::datasource::http::HandlerData&) const { co_return; }
};

struct ReadQuoteClientSourceDependencies {};

inline boost::asio::awaitable<std::unique_ptr<ReadQuoteClientSource>> MakeReadQuoteClientSource(
    servicelib::Context context, const servicelib::config::HttpEndpointConfig& config,
    servicelib::IServiceEnvironment& environment, const ReadQuoteClientSourceDependencies* dependencies) {
  (void)context;
  (void)environment;
  (void)config;
  (void)dependencies;
  co_return std::make_unique<ReadQuoteClientSource>();
}

}  // namespace quote_http::quote_worker::functions
