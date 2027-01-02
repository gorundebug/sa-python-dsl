#pragma once
#include <cstdint>
#include <string>

namespace measurement_streams::measurement_worker::types {
struct Measurement final {
  std::string id;
  std::int32_t count{};
  std::int32_t index{};
  std::int32_t value{};
};
}
