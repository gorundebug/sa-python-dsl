#pragma once

#include <exception>
#include <string>
#include <string_view>

#include <servicelib/runtime/environment/log/log.hpp>

namespace confirmation_joins::reconciliation_worker::functions {

// The text of an error followed by the errors that caused it.
inline std::string ErrorText(const std::exception_ptr& error) {
  try {
    std::rethrow_exception(error);
  } catch (const std::exception& exception) {
    std::string text = exception.what();
    const auto* nested = dynamic_cast<const std::nested_exception*>(&exception);
    if (nested != nullptr && nested->nested_ptr()) {
      text += ": " + ErrorText(nested->nested_ptr());
    }
    return text;
  } catch (...) {
    return "unknown error";
  }
}

inline void LogError(servicelib::log::Logger& logger, std::string_view message,
                     const std::exception_ptr& error) {
  logger.error(message, {servicelib::log::Field::Err(ErrorText(error))});
}

}  // namespace confirmation_joins::reconciliation_worker::functions
