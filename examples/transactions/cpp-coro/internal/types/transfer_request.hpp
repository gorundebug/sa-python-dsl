#pragma once

#include <cstdint>
#include <string>

namespace transfers::transfer_worker::types {

struct TransferRequest final {
  std::string requestId;
  std::string source;
  std::string destination;
  std::int64_t amount{};
};

}  // namespace transfers::transfer_worker::types
