"""Exercise native gRPC streaming methods and the generated streaming Sink pipelines."""
import concurrent.futures

import grpc
from google.protobuf import descriptor_pb2, descriptor_pool, message_factory

# Each authored RPC request/response uses this wire shape. Use the actual RPC
# names through grpc.Channel so every test reaches the generated service.
document = descriptor_pb2.FileDescriptorProto(name="measurement_probe.proto", syntax="proto3")
message = document.message_type.add(name="Measurement")
for number, (name, kind) in enumerate((("id", 9), ("count", 5), ("index", 5), ("value", 5)), 1):
    message.field.add(name=name, number=number, type=kind, label=1)
pool = descriptor_pool.DescriptorPool()
pool.Add(document)
Measurement = message_factory.GetMessageClass(pool.FindMessageTypeByName("Measurement"))

with grpc.insecure_channel("measurementworker:9200") as channel:
    grpc.channel_ready_future(channel).result(timeout=60)
    prefix = "/measurementapi.MeasurementApi/"
    serialize, deserialize = Measurement.SerializeToString, Measurement.FromString
    upload = channel.stream_unary(prefix + "Upload", request_serializer=serialize, response_deserializer=deserialize)
    download = channel.unary_stream(prefix + "Download", request_serializer=serialize, response_deserializer=deserialize)
    exchange = channel.stream_stream(prefix + "Exchange", request_serializer=serialize, response_deserializer=deserialize)

    def verify(count):
        def readings(identity):
            return (Measurement(id=identity, count=count, index=index, value=index) for index in range(1, count + 1))

        total = sum(index + 1 for index in range(1, count + 1))
        identity = f"upload-{count}"
        assert upload(readings(identity), timeout=15) == Measurement(id=identity, count=count, value=total)
        identity = f"download-{count}"
        expected = [Measurement(id=identity, count=count, index=index, value=index + 1) for index in range(1, count + 1)]
        assert list(download(Measurement(id=identity, count=count), timeout=15)) == expected
        identity = f"exchange-{count}"
        assert list(exchange(readings(identity), timeout=15)) == [Measurement(id=identity, count=count, index=i, value=i+1) for i in range(1, count+1)]
        for method in ("UploadBatch", "DownloadBatch", "ExchangeBatch"):
            rpc = channel.unary_unary(prefix + method, request_serializer=serialize, response_deserializer=deserialize)
            identity = f"{method}-{count}"
            try:
                result = rpc(Measurement(id=identity, count=count), timeout=15)
            except grpc.RpcError as error:
                raise AssertionError(f"{method} failed for count {count}: {error}") from error
            assert result == Measurement(id=identity, count=count, value=total), (method, result)

    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as executor:
        list(executor.map(verify, [3, 5]))
print("client-streaming, server-streaming and bidirectional gRPC Input/Sink verified")
