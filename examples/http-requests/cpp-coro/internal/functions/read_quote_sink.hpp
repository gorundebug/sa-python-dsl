#pragma once

#include <exception>
#include "quote_json.hpp"
#include <memory>
#include <stdexcept>
#include <string>
#include <utility>
#include <variant>

#include <boost/asio/awaitable.hpp>
#include <handlers/quote_api/readquoteendpoint/requests.hpp>
#include <handlers/quote_api/readquoteendpoint/responses.hpp>
#include <quoteworker/internal/types/quote_message.hpp>

#include <servicelib/runtime/common.hpp>
#include <servicelib/runtime/config/endpoint_types.hpp>
#include <servicelib/runtime/environment/environment.hpp>
#include <servicelib/datasink/http/beast.hpp>


namespace quote_http::quote_worker::functions {

// User-owned HTTP mapping. servicelib owns request correlation, cancellation,
// metrics and graceful shutdown; this type only maps transport values.
struct ReadQuoteSink final {
  std::string url;
  using State = std::monostate;


  boost::asio::awaitable<servicelib::BeginResult<State>> beginRequest(
      servicelib::MessageContext context, auto&) const {
    co_return servicelib::BeginResult<State>{std::move(context), {}};
  }

  boost::asio::awaitable<void> consumeMessage(
      servicelib::MessageContext, auto&, State&, const quote_http::quote_worker::types::QuoteMessage& value,
      servicelib::datasink::http::Requester& requester) const {
    if (!validQuoteId(value.id)) throw std::invalid_argument("invalid quote identifier");
    requester.newRequest("GET", url + "?request=" + value.id);
    co_return;
  }

  boost::asio::awaitable<void> handleResponse(
      servicelib::MessageContext context, auto& stream, State&,
      const servicelib::datasink::http::Response& response) const {
    if (static_cast<int>(response.status) != 200) throw std::runtime_error("unexpected HTTP status");
    co_await stream.collect(std::move(context), decodeQuote(response.body));
    co_return;
  }

  boost::asio::awaitable<void> endRequest(
      servicelib::MessageContext, auto&, std::exception_ptr,
      State&) const { co_return; }
};

struct ReadQuoteSinkDependencies {};

inline boost::asio::awaitable<std::unique_ptr<ReadQuoteSink>> MakeReadQuoteSink(
    servicelib::Context context, const servicelib::config::HttpEndpointConfig& config,
    servicelib::IServiceEnvironment& environment, const ReadQuoteSinkDependencies* dependencies) {
  (void)context;
  (void)environment;
  (void)config;
  (void)dependencies;
  co_return std::make_unique<ReadQuoteSink>(ReadQuoteSink{config.Properties().String("base_url", "http://127.0.0.1:8080") + config.path});
}

}  // namespace quote_http::quote_worker::functions
