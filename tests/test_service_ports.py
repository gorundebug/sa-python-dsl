"""Services that Docker Compose would publish on the same port."""
from sa_dsl import Golang, GrpcServer, HttpServer, Project, ServiceModule
from sa_dsl.validation import project_warnings


def _warnings(*servers):
    project = Project("Shared Ports")
    for index, (http, grpc) in enumerate(servers):
        project.service(
            f"Service {index}", language=Golang(), module=ServiceModule(f"example.com/ports/service{index}"),
            http_server=None if http is None else HttpServer(port=http),
            grpc_server=None if grpc is None else GrpcServer(port=grpc),
        )
    assert project.validate() == []
    return [item for item in project_warnings(project) if item["code"] == "SA_SERVICE_PORT_SHARED"]


def test_default_port_of_a_second_service_is_reported_with_a_free_one():
    found, = _warnings((None, None), (None, 9201))
    assert found["severity"] == "warning"
    assert found["path"].endswith(".httpPort")
    assert "'Service 1'" in found["message"] and "'Service 0'" in found["message"]
    assert "http_server=HttpServer(port=8081)" in found["remediation"]


def test_suggested_ports_are_free_and_different():
    found = _warnings((8080, 9200), (8080, 9201), (8080, 9202), (8081, 9203))
    assert [item["details"]["suggestedPort"] for item in found] == [8082, 8083]


def test_http_and_grpc_ports_are_compared_with_each_other():
    found, = _warnings((8080, 9200), (9200, 9201))
    assert "HTTP port 9200" in found["message"] and "gRPC port" in found["message"]


def test_separate_and_disabled_ports_are_not_reported():
    assert _warnings((8080, 9200), (8081, 9201)) == []
    assert _warnings((8080, 0), (8081, 0), (0, 9200), (0, 9201)) == []
