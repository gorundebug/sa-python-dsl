"""Transfer sequences of measurements through each native gRPC streaming mode."""
from sa_dsl import CppCoro, CppUserver, Function, Golang, Project, Python, Rust, ServiceModule, TypeScript
from sa_dsl.runtime_contracts import CONTRACT_VERSION

TARGETS = {"go": lambda: Golang(version="1.26.4"), "python": Python, "typescript": TypeScript,
           "rust": Rust, "cpp-userver": CppUserver, "cpp-coro": CppCoro}


def build_project(target="go"):
    project = Project("Measurement Streams", module_version=CONTRACT_VERSION, repo_path="example.com/measurementstreams")
    batch = project.struct_type("Measurement", transfer_by_value=True,
        description="ID string; Count int32; Index int32; Value int32. ID correlates the invocation, Count is the number of readings (1–32), Index identifies a reading, and Value is a reading or the sum of readings.")
    module = project.module("measurement_api", module_path="example.com/measurementstreams/measurementapi", golang_version="1.26.4")
    service = project.service("Measurement Worker", language=TARGETS[target](), module=ServiceModule("example.com/measurementstreams/measurementworker"))
    api = project.grpc_connector("Measurement API", module=module, address="dns:///127.0.0.1:9200", connections_count=1)
    modes = (("Upload", api.client_streaming_method, "Sum uploaded readings and return one aggregate."),
             ("Download", api.server_streaming_method, "Return one reading for each requested sequence position."),
             ("Exchange", api.bidirectional_streaming_method, "Return the processed reading corresponding to each received reading."))
    for name, method, description in modes:
        endpoint = method(name + " measurements", method_name=name, function=Function(name + "Measurements", description=description))
        server = service.pipeline(name + " measurements")
        incoming = server.input(name + " input", endpoint=endpoint, value_type=batch)
        checked = server.map(name + " reading", source=incoming, value_type=batch,
            function=Function("CalibrateReading", description="Increase a measurement by one, preserving correlation and count."))
        checked >> incoming
        trigger = api.unary_method(name + " client request", method_name=name + "Batch", function=Function(name + "Batch",
            description="Request a sequence of readings through the streaming client and return the aggregate result."))
        client = service.pipeline(name + " client")
        entry = client.input(name + " batch input", endpoint=trigger, value_type=batch)
        sink = client.sink(name + " streaming call", endpoint=endpoint, source=entry, value_type=batch)
        sink >> entry
    return project


project = build_project()
