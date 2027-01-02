#pragma once
#include <algorithm>
#include <stdexcept>
#include <string>
#include <boost/json.hpp>
#include <quoteworker/internal/types/quote_message.hpp>

namespace quote_http::quote_worker::functions {
inline bool validQuoteId(const std::string& id) {
  return !id.empty() && std::all_of(id.begin(), id.end(), [](unsigned char ch) {
    return (ch >= 'a' && ch <= 'z') || (ch >= 'A' && ch <= 'Z') || (ch >= '0' && ch <= '9');
  });
}
inline types::QuoteMessage decodeQuote(const std::string& body) {
  const auto json = boost::json::parse(body).as_object();
  return {std::string(json.at("id").as_string()), std::string(json.at("text").as_string())};
}
inline std::string encodeQuote(const types::QuoteMessage& value) {
  return boost::json::serialize(boost::json::object{{"id", value.id}, {"text", value.text}});
}
} // namespace quote_http::quote_worker::functions
