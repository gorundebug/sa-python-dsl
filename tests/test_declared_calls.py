import unittest

import yaml

from sa_dsl import Function, Golang, Project, ServiceModule
from sa_dsl.browser import python_files_to_yaml
from sa_dsl.code_generation import to_api_document
from sa_dsl.graph_view import view_graph
from sa_dsl.importer import yaml_to_python_files
from sa_dsl.validation import project_warnings


def entry_pipeline(service, text, name):
    pipeline = service.pipeline(name.lower())
    entry = pipeline.substream(name, value_type=text)
    body = pipeline.map(f"Body {name}", source=entry, value_type=text, function=Function(f"Body{name}"))
    body >> entry
    return entry, body


def fixture():
    project = Project("Declared Calls")
    service = project.service("Worker", language=Golang(), module=ServiceModule("example.com/calls/worker"))
    text = project.string_type("Text")
    endpoint = project.custom_connector("Transport").endpoint("Receive", function=Function("Receive"))
    main = service.pipeline("main")
    received = main.input("Received", endpoint=endpoint, value_type=text)
    decide = main.map("Decide", source=received, value_type=text, function=Function("Decide"))
    lookup, body = entry_pipeline(service, text, "Lookup")
    return project, service, text, endpoint, received, decide, lookup, body


class DeclaredCallsTest(unittest.TestCase):
    def test_declaration_survives_yaml_python_yaml(self):
        project, _, _, endpoint, _, decide, lookup, _ = fixture()
        decide.calls(lookup)
        endpoint.calls(lookup)
        self.assertEqual([], project.validate())
        rendered = project.to_yaml()
        document = yaml.safe_load(rendered)
        self.assertEqual(["lookup"], document["services"]["worker"]["pipelines"]["main"]["decide"]["calls"])
        self.assertEqual(["lookup"], document["dataConnectors"]["transport"]["endpoints"]["receive"]["calls"])
        generated = yaml_to_python_files(rendered, "calls_architecture")
        self.assertEqual(document, yaml.safe_load(python_files_to_yaml(generated.files, generated.entrypoint)))

    def test_api_document_carries_stream_ids(self):
        project, _, _, endpoint, _, decide, lookup, _ = fixture()
        decide.calls(lookup)
        endpoint.calls(lookup)
        document = to_api_document(project.to_document())
        ids = {stream["name"]: stream for stream in document["streams"]}
        self.assertEqual([ids["Lookup"]["id"]], ids["Decide"]["idCalls"])
        self.assertEqual([ids["Lookup"]["id"]], document["endpoints"][0]["idCalls"])
        self.assertNotIn("idCalls", ids["Received"])

    def test_graph_view_names_the_callers(self):
        project, _, _, endpoint, _, decide, lookup, _ = fixture()
        decide.calls(lookup)
        endpoint.calls(lookup)
        document = project.to_document()
        self.assertEqual(["decide", "endpoint receive"], view_graph(document, node="lookup")["declaredCallers"])
        self.assertEqual({"decide": ["lookup"]},
                         view_graph(document, service="worker")["pipelines"]["main"]["declaredCalls"])

    def test_nothing_declared_nothing_reported(self):
        project, *_ = fixture()
        self.assertEqual([], project.validate())
        self.assertEqual([], project_warnings(project))
        self.assertNotIn("calls:", project.to_yaml())

    def test_contradictions_are_reported(self):
        def codes(change):
            project, service, text, endpoint, received, decide, lookup, body = values = fixture()
            change(*values)
            return [(item.code, item.path) for item in project.validate()]

        caller = "$.services.worker.pipelines.main.decide.calls"
        cases = {
            "not a SubStream": (lambda *v: v[5].calls(v[7]), "SG_SEMANTIC_TYPE_MISMATCH", caller + "[0]"),
            "twice": (lambda *v: v[5].calls(v[6], v[6]), "SG_SEMANTIC_DUPLICATE_IDENTITY", caller + "[1]"),
            "no function": (lambda *v: v[4].calls(v[6]), "SG_SCHEMA_UNKNOWN_FIELD",
                            "$.services.worker.pipelines.main.received.calls"),
            "foreign project": (lambda *v: v[5].calls(fixture()[6]), "SG_SEMANTIC_UNKNOWN_REFERENCE", caller + "[0]"),
        }
        for name, (change, code, path) in cases.items():
            with self.subTest(name):
                self.assertEqual([(code, path)], codes(change))

    def test_another_service_is_rejected(self):
        project, _, text, endpoint, _, decide, _, _ = fixture()
        other = project.service("Other", language=Golang(), module=ServiceModule("example.com/calls/other"))
        foreign, _ = entry_pipeline(other, text, "Foreign")
        decide.calls(foreign)
        endpoint.calls(foreign)
        self.assertEqual(["different-service"] * 2, [item.details.get("reason") for item in project.validate()
                                                       if item.code == "SG_SEMANTIC_UNKNOWN_REFERENCE"])
        # The endpoint may name an entry of any service that uses it.
        decide.declared_calls.clear()
        other.pipeline("receive").input("Also Received", endpoint=endpoint, value_type=text)
        self.assertNotIn("different-service", [item.details.get("reason") for item in project.validate()])

    def test_cycle_through_calls_is_reported(self):
        project, service, text, _, _, decide, lookup, body = fixture()
        second, second_body = entry_pipeline(service, text, "Second")
        decide.calls(lookup)
        body.calls(second)
        self.assertEqual([], project.validate())
        second_body.calls(lookup)
        found, = project.validate()
        self.assertEqual("SG_SEMANTIC_INVALID_CYCLE", found.code)
        self.assertIn("Lookup -> Second -> Lookup", found.message)

    def test_entry_without_caller_is_a_warning_in_a_declaring_service(self):
        project, service, text, _, _, decide, lookup, _ = fixture()
        entry_pipeline(service, text, "Unused")
        self.assertEqual([], project_warnings(project))
        decide.calls(lookup)
        self.assertEqual([], project.validate())
        found, = project_warnings(project)
        self.assertEqual(("SA_SUBSTREAM_WITHOUT_CALLER", "warning"), (found["code"], found["severity"]))
        self.assertIn("unused", found["path"])

    def test_shared_pool_is_a_warning(self):
        project, _, _, _, received, decide, lookup, body = fixture()
        shared, other = project.pool("Shared", executors_count=1), project.pool("Separate", executors_count=1)
        received.task_pool_call(decide, pool=shared)
        decide.calls(lookup)
        lookup.task_pool_call(body, pool=other)
        self.assertEqual([], project.validate())
        self.assertEqual([], project_warnings(project))
        next(iter(link for link in lookup.service.links.values() if link.source is lookup)).properties["poolName"] = "Shared"
        found, = project_warnings(project)
        self.assertEqual("SA_SUBSTREAM_POOL_DEADLOCK", found["code"])
        self.assertEqual({"caller": "decide", "pool": "Shared"}, found["details"])


if __name__ == "__main__":
    unittest.main()
