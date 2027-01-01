"""CallGroup in the model: shape, round trip, limits and the generator document."""
import unittest

import yaml

from sa_dsl import CppCoro, CppUserver, Function, Golang, Project, Python, Rust, ServiceModule, TypeScript
from sa_dsl.browser import python_files_to_yaml
from sa_dsl.code_generation import to_api_document
from sa_dsl.importer import yaml_to_python_files


def fixture(language=None):
    project = Project("Prices")
    service = project.service("Worker", language=language or Golang(), module=ServiceModule("example.com/prices/worker"))
    text, number = project.string_type("Text"), project.int_type("Number")
    receive = project.custom_connector("Transport").endpoint("Receive", function=Function("Receive"))
    main = service.pipeline("main")
    received = main.input("Received", endpoint=receive, value_type=text)
    group = main.call_group("Ask Shops", source=received, value_type=text, call_mode="Parallel", timeout=1500,
                            function=Function("AskShops"))
    entries = []
    for name, argument in (("Shop A", text), ("Shop B", text), ("Shop C", number)):
        body = service.pipeline(name)
        entry = body.substream(name, value_type=argument)
        body.map(f"{name} price", source=entry, value_type=number, function=Function(f"{name[-1]}Price")) >> entry
        entries.append(entry)
    group.calls(*entries).requests(entries[1])
    return project, group, entries


class CallGroupTest(unittest.TestCase):
    def errors(self, change, language=None):
        project, group, entries = fixture(language)
        change(project, group, entries)
        return [(item.code, item.path.split(".")[-1]) for item in project.validate()]

    def test_valid_and_survives_yaml_python_yaml(self):
        project, *_ = fixture()
        self.assertEqual([], project.validate())
        rendered = project.to_yaml()
        document = yaml.safe_load(rendered)
        node = document["services"]["worker"]["pipelines"]["main"]["askShops"]
        self.assertEqual(("CallGroup", "Parallel", 1500, ["shopA", "shopB", "shopC"], ["shopB"]),
                         tuple(node[key] for key in ("type", "callMode", "timeout", "calls", "requests")))
        generated = yaml_to_python_files(rendered, "prices_architecture")
        self.assertEqual(document, yaml.safe_load(python_files_to_yaml(generated.files, generated.entrypoint)))

    def test_stop_early(self):
        project, group, _ = fixture()
        self.assertNotIn("stopEarly", project.to_yaml())
        group.properties["stopEarly"] = True
        self.assertEqual([], project.validate())
        rendered = project.to_yaml()
        generated = yaml_to_python_files(rendered, "prices_architecture")
        self.assertTrue(any("stop_early=True" in body for body in generated.files.values()))
        self.assertEqual(yaml.safe_load(rendered), yaml.safe_load(python_files_to_yaml(generated.files, generated.entrypoint)))
        streams = {item["name"]: item for item in to_api_document(project.to_document())["streams"]}
        self.assertIs(True, streams["Ask Shops"]["stopEarly"])

    def test_api_document(self):
        streams = {item["name"]: item for item in to_api_document(fixture()[0].to_document())["streams"]}
        group = streams["Ask Shops"]
        self.assertEqual(23, group["type"])
        self.assertEqual([streams[name]["id"] for name in ("Shop A", "Shop B", "Shop C")], group["idCalls"])
        self.assertEqual([streams["Shop B"]["id"]], group["idRequests"])

    def test_limits(self):
        required, value = "SG_SCHEMA_REQUIRED_FIELD", "SG_SCHEMA_VALUE_OUT_OF_RANGE"

        def no_calls(_, group, __):
            group.declared_calls.clear()
            group.declared_requests.clear()

        for name, change, expected in (
            ("calls", no_calls, (required, "calls")),
            ("no timeout", lambda _, group, __: group.properties.pop("timeout"), (required, "timeout")),
            ("timeout", lambda _, group, __: group.properties.update(timeout=0), (value, "timeout")),
            ("mode", lambda _, group, __: group.properties.update(callMode="Any"), (value, "callMode")),
            ("stop", lambda _, group, __: group.properties.update(stopEarly="yes"), ("SG_SEMANTIC_TYPE_MISMATCH", "stopEarly")),
            ("foreign stop", lambda _, __, entries: entries[0].source.properties.update(stopEarly=True),
             ("SG_SCHEMA_UNKNOWN_FIELD", "stopEarly")),
            ("request", lambda _, group, __: group.requests(group.source), ("SG_SEMANTIC_UNKNOWN_REFERENCE", "requests[1]")),
            ("target", lambda _, group, __: group.calls(group.source), ("SG_SEMANTIC_TYPE_MISMATCH", "calls[3]")),
            ("names", lambda _, __, entries: setattr(entries[1], "name", "ShopA"),
             ("SG_SEMANTIC_INVALID_IDENTIFIER", "calls[1]")),
            ("foreign", lambda _, group, entries: entries[0].source.requests(entries[1]),
             ("SG_SCHEMA_UNKNOWN_FIELD", "requests")),
        ):
            with self.subTest(name):
                self.assertIn(expected, self.errors(change))

    def test_all_languages_are_supported(self):
        for language in (Golang(), Python(), TypeScript(), Rust(), CppUserver(), CppCoro()):
            with self.subTest(language=language):
                self.assertEqual([], self.errors(lambda *_: None, language))


if __name__ == "__main__":
    unittest.main()
