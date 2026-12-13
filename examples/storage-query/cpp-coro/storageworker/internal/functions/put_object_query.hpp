#pragma once
#include <exception>
#include <aws/core/utils/memory/stl/AWSStringStream.h>
#include <memory>
#include <stdexcept>
#include <string>
#include <utility>
#include <variant>

#include <boost/asio/awaitable.hpp>
#include <storageworker/internal/types/storage_request.hpp>
#include <storageworker/internal/types/storage_result.hpp>

#include <servicelib/runtime/common.hpp>
#include <servicelib/runtime/config/endpoint_types.hpp>
#include <servicelib/runtime/environment/environment.hpp>


#include <servicelib/dataquery/endpoint.hpp>
#include <servicelib/dataquery/s3/operations.hpp>

namespace storage_query::storage_worker::functions {

class PutObjectQuery {
 public:
  using State = std::string;
  using Context = servicelib::dataquery::StreamContext<
      storage_query::storage_worker::types::StorageRequest,
      storage_query::storage_worker::types::StorageResult, std::exception_ptr>;
  using Request = Aws::S3::Model::PutObjectRequest;

  boost::asio::awaitable<servicelib::dataquery::BeginRequest<State>> beginRequest(
      servicelib::MessageContext context, Context&) const {
    co_return servicelib::dataquery::BeginRequest<State>{std::move(context), {}, {}};
  }

  // Build the native operation request. The adapter owns the response lifetime
  // and performs no replay. GetObject returns a complete buffered object.
  boost::asio::awaitable<Request> buildRequest(servicelib::MessageContext, Context&, State& state, const storage_query::storage_worker::types::StorageRequest& value) const {
    state = value.requestId;
    Request request;
    request.SetBucket("query-example");
    request.SetKey(value.key.c_str());
    auto body = Aws::MakeShared<Aws::StringStream>("query-example");
    body->write(value.value.data(), static_cast<std::streamsize>(value.value.size()));
    body->seekg(0);
    request.SetBody(std::move(body));
    co_return request;
  }

  boost::asio::awaitable<void> handleResult(
      servicelib::MessageContext context, Context& sc, State& state, const Aws::S3::Model::PutObjectResult& result) const {
    co_await sc.collect(context, storage_query::storage_worker::types::StorageResult{state, "command", std::string(result.GetETag().c_str())});
    co_return;
  }

  // Map errors to the application's error type. Emit completion through StreamContext
  // only if the application needs it; there is no separate completion port.
  boost::asio::awaitable<void> endRequest(
      servicelib::MessageContext context, Context& sc, std::exception_ptr error, State* state) const {
    if (error) { co_await sc.collectError(context, error); co_return; }
    if (!state) throw std::logic_error("Successful Query has no request state");
    co_await sc.collect(context, storage_query::storage_worker::types::StorageResult{*state, "completed", {}});
    co_return;
  }
};

struct PutObjectQueryDependencies {};

inline boost::asio::awaitable<std::unique_ptr<PutObjectQuery>> MakePutObjectQuery(
    servicelib::Context context,
    const servicelib::config::QueryEndpointConfig& config,
    servicelib::IServiceEnvironment& environment,
    const PutObjectQueryDependencies*) {
  (void)context;
  (void)environment;
  (void)config;
  co_return std::make_unique<PutObjectQuery>();
}
}  // namespace storage_query::storage_worker::functions
