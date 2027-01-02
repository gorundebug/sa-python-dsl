#pragma once

#include <cstddef>
#include <cstdint>
#include <string>
#include <unordered_map>
#include <vector>

#include <boost/json.hpp>

namespace quote_http::quote_worker::types {

struct QuoteMessage final {
  std::string id;
  std::string text;
};

}  // namespace quote_http::quote_worker::types
