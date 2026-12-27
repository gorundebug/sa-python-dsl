"""Transaction and Statement in the model: shape, round trip and capability."""
import json
import runpy
import unittest
from pathlib import Path
from unittest.mock import patch

import yaml

from sa_dsl import Function, Golang, Project, ServiceModule
from sa_dsl.browser import python_files_to_yaml
from sa_dsl.code_generation import to_api_document
from sa_dsl.connector_directions import direction_capabilities, supports_transactions
from sa_dsl.graph_view import view_graph
from sa_dsl.importer import yaml_to_python_files
from sa_dsl.transaction_guidance import availability, transactions


def fixture():
    """Debit and credit commit together; both errors reach the same result."""
    project = Project("Transfers")
    service = project.service("Worker", language=Golang(), module=ServiceModule("example.com/tx/worker"))
    text = project.string_type("Text")
    failure = project.error_type("Failure")
    storage = project.postgresql_bun_connector("Accounts")
    options = storage.transaction_endpoint("Transfer options", function=Function("TransferOptions"),
                                           isolation_level="Serializable", read_only=False)
    receive = project.custom_connector("Transport").endpoint("Receive", function=Function("Receive"))
    main = service.pipeline("main")
    received = main.input("Received", endpoint=receive, value_type=text)
    decide = main.process("Decide", source=received, value_type=text, function=Function("Decide"))

    body = service.pipeline("transfer")
    entry = body.transaction("Transfer", endpoint=options, value_type=text)
    debit = body.statement("Debit", source=entry, value_type=text, query_operation="Rows", function=Function("Debit"))
    credit = body.statement("Credit", source=debit, value_type=text, query_operation="Execute",
                            function=Function("Credit"))
    outcomes = [credit]
    for name, node in (("Debit", debit), ("Credit", credit)):
        error = body.error(f"{name} failed", source=node, value_type=failure)
        node.on_error(error)
        outcomes.append(body.map(f"{name} failure", source=error, value_type=text, function=Function(f"{name}Failure")))
    result = body.merge("Outcome", sources=outcomes)
    result >> entry
    decide.calls(entry)
    return project, service, storage, options, decide, entry, debit, credit, result


class TransactionModelTest(unittest.TestCase):
    def errors(self, change):
        values = fixture()
        change(*values)
        return [(item.code, item.path.rsplit(".", 1)[-1]) for item in values[0].validate()]

    def test_valid_and_survives_yaml_python_yaml(self):
        project, *_ = fixture()
        self.assertEqual([], project.validate())
        rendered = project.to_yaml()
        document = yaml.safe_load(rendered)
        endpoint = document["dataConnectors"]["accounts"]["endpoints"]["transferOptions"]
        self.assertEqual(("Transaction", "Serializable", False),
                         (endpoint["queryOperation"], endpoint["isolationLevel"], endpoint["readOnly"]))
        streams = document["services"]["worker"]["pipelines"]["transfer"]
        self.assertEqual(("Transaction", "outcome"), (streams["transfer"]["type"], streams["transfer"]["source"]))
        self.assertEqual(("Statement", "Rows"), (streams["debit"]["type"], streams["debit"]["queryOperation"]))
        generated = yaml_to_python_files(rendered, "transfers_architecture")
        self.assertEqual(document, yaml.safe_load(python_files_to_yaml(generated.files, generated.entrypoint)))

    def test_guidance_names_the_limitations_of_languages(self):
        limitations = transactions()["limitations"]
        self.assertIn("cannot interrupt", limitations["Rust"])
        self.assertIn("ReadCommitted", limitations["CppUserver"])
        self.assertIn("limitations", json.dumps(transactions()))

    def test_guidance_explains_the_decision_in_every_supported_language(self):
        languages = {target["name"] for target in direction_capabilities()["languages"]
                     if supports_transactions(target["name"])}
        self.assertEqual(languages, set(transactions()["decision"]) - {"rule"})

    def test_api_document(self):
        document = to_api_document(fixture()[0].to_document())
        streams = {stream["name"]: stream for stream in document["streams"]}
        self.assertEqual((21, 22), (streams["Transfer"]["type"], streams["Debit"]["type"]))
        self.assertEqual([streams["Transfer"]["id"]], streams["Decide"]["idCalls"])
        self.assertEqual("Execute", streams["Credit"]["queryOperation"])
        self.assertNotIn("idEndpoint", streams["Credit"])

    def test_graph_view_lists_the_entry_and_its_caller(self):
        document = fixture()[0].to_document()
        self.assertEqual(["decide"], view_graph(document, node="transfer")["declaredCallers"])

    def test_what_cannot_work_is_rejected(self):
        def another_connector(project, *values):
            values[4].endpoint = project.custom_connector("Other").endpoint("Other", function=Function("Other"))

        def query_on_transaction_endpoint(project, service, storage, options, *_):
            credit = service.pipelines["transfer"].streams["credit"]
            credit.type, credit.function, credit.endpoint = "Query", None, options
            del credit.properties["queryOperation"], credit.properties["functionName"]

        cases = {
            "no endpoint": (lambda *v: setattr(v[5], "endpoint", None), ("SG_SCHEMA_REQUIRED_FIELD", "endpoint")),
            "connector without transactions": (another_connector, ("SG_SCHEMA_VALUE_OUT_OF_RANGE", "endpoint")),
            "ordinary endpoint": (lambda *v: v[3].properties.update(queryOperation="Rows"),
                                  ("SG_SCHEMA_VALUE_OUT_OF_RANGE", "endpoint")),
            "isolation": (lambda *v: v[3].properties.update(isolationLevel="Strict"),
                          ("SG_SCHEMA_VALUE_OUT_OF_RANGE", "endpoint")),
            "read only": (lambda *v: v[3].properties.update(readOnly="yes"),
                          ("SG_SCHEMA_VALUE_OUT_OF_RANGE", "endpoint")),
            "query on it": (query_on_transaction_endpoint, ("SG_SCHEMA_VALUE_OUT_OF_RANGE", "endpoint")),
            "statement with endpoint": (lambda *v: setattr(v[6], "endpoint", v[3]),
                                        ("SG_SCHEMA_VALUE_OUT_OF_RANGE", "endpoint")),
            "statement operation": (lambda *v: v[6].properties.update(queryOperation="Transaction"),
                                    ("SG_SCHEMA_VALUE_OUT_OF_RANGE", "queryOperation")),
            "no result": (lambda *v: setattr(v[5], "source", None), ("SG_SEMANTIC_MISSING_SOURCE", "source")),
            "operation on another type": (lambda *v: v[4].properties.update(queryOperation="Rows"),
                                          ("SG_SCHEMA_UNKNOWN_FIELD", "queryOperation")),
        }
        for name, (change, expected) in cases.items():
            with self.subTest(name):
                self.assertIn(expected, self.errors(change))

    def test_the_graph_is_the_authors_business(self):
        # An unhandled statement error, and a statement outside any transaction, are both accepted.
        def unhandled(*values):
            values[6].error_stream = None
            pipeline = values[1].pipelines["transfer"]
            dropped = [pipeline.streams.pop(key) for key in ("debitFailed", "debitFailure")]
            values[8].sources = [item for item in values[8].sources if item not in dropped]

        self.assertEqual([], self.errors(unhandled))
        project, service, *_, decide, _, _, _, _ = fixture()
        text = project.types["text"]
        reusable = service.pipeline("reusable")
        entry = reusable.substream("Reusable", value_type=text)
        reusable.statement("Read", source=entry, value_type=text, query_operation="Rows",
                           function=Function("Read")) >> entry
        decide.calls(entry)
        self.assertEqual([], project.validate())

    def test_shared_endpoint_compares_arguments_not_results(self):
        project, service, _, options, _, entry, *_ = fixture()
        number = project.int_type("Number")
        second = service.pipeline("second")

        def another(name, argument, result):
            node = second.transaction(name, endpoint=options, value_type=argument)
            second.statement(f"{name} body", source=node, value_type=result, query_operation="Rows",
                             function=Function(f"{name}Body")) >> node

        another("Same argument", project.types["text"], number)
        self.assertEqual([], project.validate())
        another("Other argument", number, number)
        self.assertIn("SG_SEMANTIC_TYPE_MISMATCH", [item.code for item in project.validate()])

    def test_transaction_calling_itself_is_a_cycle(self):
        def change(*values):
            values[1].pipelines["transfer"].streams["debitFailure"].calls(values[5])

        self.assertIn("SG_SEMANTIC_INVALID_CYCLE", [code for code, _ in self.errors(change)])

    def test_endpoint_function_calling_its_transaction_is_a_cycle(self):
        self.assertIn("SG_SEMANTIC_INVALID_CYCLE", [code for code, _ in self.errors(lambda *v: v[3].calls(v[5]))])

    def test_a_workflow_cannot_open_a_transaction(self):
        for execution in ("Workflow", "Activity"):
            with self.subTest(execution):
                project, *_ = fixture()
                receive = project.connectors["transport"].endpoints["receive"]
                receive.properties["temporalExecutionType"] = execution
                refused = [item for item in project.validate()
                           if "cannot run in the Temporal Workflow 'Received'; call it from an Activity" in item.message]
                self.assertEqual(execution == "Workflow", bool(refused))


class TransactionCapabilityTest(unittest.TestCase):
    def test_a_pack_must_declare_transactions(self):
        with patch("sa_dsl.transaction_validation.supports_transactions", return_value=False):
            found = {(item.code, item.object_name) for item in fixture()[0].validate()}
        self.assertEqual({("SG_CAPABILITY_UNSUPPORTED_FEATURE", name) for name in ("Transfer", "Debit", "Credit")}, found)

    def test_the_example_is_valid_for_every_declared_language(self):
        root = Path(__file__).resolve().parents[1] / "examples/transactions"
        source = runpy.run_path(str(root / "project.py"))
        languages = set()
        for target in source["TARGETS"]:
            with self.subTest(target):
                project = source["build_project"](target)
                self.assertEqual([], project.validate())
                languages.add(next(iter(project.services.values())).programming_language)
                self.assertTrue((root / target).is_dir())
        declared = {item["name"] for item in direction_capabilities()["languages"] if supports_transactions(item["name"])}
        self.assertEqual(declared, languages)

    def test_agent_texts_name_exactly_the_declared_languages(self):
        self.assertTrue(availability().startswith("Supported by "))
        for item in direction_capabilities()["languages"]:
            refused = item["name"] in availability().partition("rejects it for ")[2].rstrip(".").split(", ")
            self.assertNotEqual(supports_transactions(item["name"]), refused, item["name"])


if __name__ == "__main__":
    unittest.main()
