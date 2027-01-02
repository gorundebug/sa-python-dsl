#pragma once
#include <algorithm>
#include <stdexcept>
#include <string>
#include <userver/formats/json.hpp>
#include <quoteworker/internal/types/quote_message.hpp>

namespace quote_http::quote_worker::functions {
inline bool validQuoteId(const std::string& id) {
  return !id.empty() && std::all_of(id.begin(), id.end(), [](unsigned char ch) {
    return (ch >= 'a' && ch <= 'z') || (ch >= 'A' && ch <= 'Z') || (ch >= '0' && ch <= '9');
  });
}
inline types::QuoteMessage decodeQuote(const std::string& body) {
  const auto json = userver::formats::json::FromString(body);
  return {json["id"].As<std::string>(), json["text"].As<std::string>()};
}
inline std::string encodeQuote(const types::QuoteMessage& value) {
  userver::formats::json::ValueBuilder json;
  json["id"] = value.id;
  json["text"] = value.text;
  return userver::formats::json::ToString(json.ExtractValue());
}
} // namespace quote_http::quote_worker::functions
