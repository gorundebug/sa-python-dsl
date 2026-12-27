#pragma once

#include <cstdint>
#include <exception>
#include <string>
#include <utility>

namespace transfers::transfer_worker::types {

enum class TransferKind { kCompleted, kFailed };

struct TransferResult final {
  std::string requestId;
  TransferKind kind{TransferKind::kFailed};
  std::int64_t balance{};
  std::string detail;

  static TransferResult failed(std::string detail) {
    return {.requestId = {}, .kind = TransferKind::kFailed, .balance = 0, .detail = std::move(detail)};
  }

  static TransferResult failed(const std::exception_ptr& error) {
    try {
      std::rethrow_exception(error);
    } catch (const std::exception& cause) {
      return failed(cause.what());
    }
  }
};

}  // namespace transfers::transfer_worker::types
