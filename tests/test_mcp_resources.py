import json
import tempfile
import unittest
from pathlib import Path

import yaml

from sa_dsl.mcp_resources import catalog_resource
from sa_dsl.mcp_server import (
    configure_workspace,
    workspace_capabilities_resource,
    workspace_dsl_resource,
    workspace_source_resource,
)


class McpResourcesTest(unittest.TestCase):
    def test_default_grpc_port_leaves_the_prometheus_port_free(self) -> None:
        from sa_dsl import Golang, Project, ServiceModule

        project = Project("Ports")
        service = project.service("Api", language=Golang(version="1.26.4"),
                                  module=ServiceModule("example.com/api"))
        self.assertEqual(9200, service.properties["grpcPort"])
        ports = json.loads(catalog_resource("semantics", "project-surface"))["ports"]
        self.assertIn("8080 and 9200", ports["rule"])
        self.assertIn("PROMETHEUS_PORT", ports["hostPorts"])

    def test_substream_languages_and_workflow_limits_are_explicit(self) -> None:
        resource = json.loads(catalog_resource("semantics", "substreams"))
        self.assertEqual(
            {"GoLang", "Python", "TypeScript", "Rust", "CppCoro", "CppUserver"},
            set(resource["languages"]),
        )
        self.assertEqual({"GoLang", "Python", "TypeScript"}, set(resource["workflowLanguages"]))

    def test_query_discovery_resolves_real_endpoint_signatures(self) -> None:
        from sa_dsl.architecture_objects import describe_architecture_object
        resource = json.loads(catalog_resource("semantics", "query"))
        self.assertEqual(["Rows", "Execute"], resource["operations"]["PostgreSQL"])
        self.assertIn("no separate completion port", " ".join(resource["lifecycle"]))
        self.assertIn("zero results, not an empty or sentinel", " ".join(resource["lifecycle"]))
        self.assertIn("an Error branch alone is not a reply", " ".join(resource["lifecycle"]))
        self.assertIn("pgx through database/sql", " ".join(resource["infrastructure"]))
        self.assertIn("servicelib::dataquery::StreamContext", " ".join(resource["authoring"]))
        self.assertIn("in progress", resource["availability"])
        for uri in resource["apiResources"]:
            api = json.loads(catalog_resource("authoring", uri.removeprefix("servicegen://authoring/")))
            self.assertIn("signature", api)
        for profile in ("postgresql_bun", "postgresql_kysely", "postgresql_sqlalchemy",
                        "postgresql_sqlx", "postgresql_userver", "postgresql_libpq", "s3_aws", "s3_userver"):
            guide = describe_architecture_object(profile + "-endpoint")
            self.assertEqual("servicegen://semantics/query", guide["semanticsResource"])
        self.assertIn("Query", json.loads(catalog_resource("semantics", "operators"))["operators"])

    def test_catalog_resources_are_focused_and_versioned(self) -> None:
        operators = json.loads(catalog_resource("semantics", "operators"))
        self.assertEqual("1.0", operators["schemaVersion"])
        self.assertIn("MultiJoin", operators["operators"])
        missing = json.loads(catalog_resource("semantics", "missing"))
        self.assertEqual("not_found", missing["status"])
        self.assertEqual("servicegen://semantics/index", missing["indexResource"])

    def test_http_grpc_resources_are_discoverable(self) -> None:
        for category in ("semantics", "examples"):
            index = json.loads(catalog_resource(category, "index"))
            self.assertIn(f"servicegen://{category}/http-grpc", index["resources"])
            resource = json.loads(catalog_resource(category, "http-grpc"))
            self.assertNotIn("status", resource)

    def test_broker_guidance_is_shared_and_direction_aware(self) -> None:
        transports = json.loads(catalog_resource("semantics", "transports"))
        authoring = json.loads(catalog_resource("semantics", "boundaries"))
        profiles = transports["brokerProfiles"]
        expected = {
            "NATS": ("no durable storage", "request/reply", "last value"),
            "JetStream": ("durable pull", "FILE", "one replica", "Done never ACKs"),
            "Pulsar": ("KeyShared", "no cumulative ACK", "batching is disabled"),
            "RedisStreams": ("no Cluster", "Sentinel", "does not fence", "userver"),
            "RabbitMQ": ("Sink only (publication)", "Input is rejected", "AMQP 1.0"),
        }
        self.assertEqual(set(expected), set(profiles))
        for broker, phrases in expected.items():
            self.assertEqual(profiles[broker], authoring[broker])
            for phrase in phrases:
                self.assertIn(phrase, profiles[broker])
        self.assertNotIn("saturation closes the connection", profiles["RabbitMQ"])

    def test_workspace_resources_do_not_execute_python(self) -> None:
        with tempfile.TemporaryDirectory(prefix="sa-resource-") as temporary:
            workspace = Path(temporary)
            marker = workspace / "executed.marker"
            (workspace / "architecture.py").write_text(
                "from pathlib import Path\nPath('executed.marker').write_text('executed')\n",
                encoding="utf-8",
            )
            manifest = workspace / ".service-architect/project.yaml"
            manifest.parent.mkdir(parents=True)
            manifest.write_text(yaml.safe_dump({
                "version": 1,
                "project": {"name": "Resources"},
                "authoring": {"mode": "python", "entrypoint": "architecture:project"},
                "canonical": {"output": ".service-architect/build/architecture.yaml"},
                "generation": {"targets": ["go"]},
            }, sort_keys=False), encoding="utf-8")
            canonical = workspace / ".service-architect/build/architecture.yaml"
            canonical.parent.mkdir()
            canonical.write_text("settings:\n  name: Resources\n", encoding="utf-8")
            configure_workspace(workspace)

            source = json.loads(workspace_source_resource())
            rendered = workspace_dsl_resource()

            self.assertEqual("Resources", source["project"]["name"])
            self.assertIn("name: Resources", rendered)
            self.assertFalse(marker.exists())

            capabilities = json.loads(workspace_capabilities_resource())
            self.assertEqual("unavailable", capabilities["status"])
            self.assertFalse(marker.exists())


if __name__ == "__main__":
    unittest.main()
