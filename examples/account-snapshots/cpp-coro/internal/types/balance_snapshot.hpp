#pragma once

#include <cstddef>
#include <cstdint>
#include <string>
#include <unordered_map>
#include <vector>

#include <boost/json.hpp>

namespace account_snapshots::snapshot_worker::types {

struct BalanceSnapshot final {
  std::string accountId;
  bool found{};
  std::int64_t balance{};
  std::string isolation;
  bool readOnly{};
  std::string failure;
};

}  // namespace account_snapshots::snapshot_worker::types
