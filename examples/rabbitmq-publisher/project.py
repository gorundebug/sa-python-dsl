"""Publish an event using TypeScript's supported RabbitMQ Sink."""
from sa_dsl import Function, LOCAL_MODULE, Project, ServiceModule, TypeScript
from sa_dsl.runtime_contracts import CONTRACT_VERSION


def build_project(target="typescript"):
    if target != "typescript":
        raise ValueError(f"Unsupported target: {target}")
    project = Project("RabbitMQ Publisher", module_version=CONTRACT_VERSION, repo_path="example.com/rabbitpublisher")
    event = project.struct_type("Event", transfer_by_value=True, description="ID string, Value string.")
    outcome = project.struct_type("PublicationOutcome", transfer_by_value=True, description="ID string, Accepted bool, Reason string.")
    module = project.module("event_api", module_path="example.com/rabbitpublisher/eventapi", golang_version="1.26.4")
    service = project.service("Event Processor", language=TypeScript(), module=ServiceModule("example.com/rabbitpublisher/eventprocessor"))
    http = project.http_connector("Event API", module=module, host="127.0.0.1", port=8080, use_dedicated_listener=False)
    trigger = http.post("Submit event endpoint", path="/event", function=Function("SubmitEvent", description="Decode an event and correlate the broker's publication outcome with the HTTP request."))
    rabbit = project.rabbitmq_connector("Events", servers=["amqp://rabbitmq:5672"], virtual_host="/")
    endpoint = rabbit.endpoint("Publish event", queue_name="example.processed", exchange_name="example.events", routing_key="processed", queue_type="quorum", exchange_type="direct", create_queue=True, create_exchange=True, create_binding=True, publisher_max_in_flight=16, function=Function("PublishEvent", module=LOCAL_MODULE, description="Send the event through native RabbitMQ publication and return broker acceptance through its callback."))
    pipeline = service.pipeline("Publish events")
    incoming = pipeline.input("Submit event", endpoint=trigger, value_type=event)
    normalized = pipeline.map("Normalize event", source=incoming, value_type=event, function=Function("NormalizeEvent", description="Preserve ID and trim and uppercase the value."))
    sent = pipeline.sink("Publish event", endpoint=endpoint, source=normalized, value_type=outcome)
    sent >> incoming
    return project


project = build_project()
