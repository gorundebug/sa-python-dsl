import os
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import yaml

from sa_dsl import generation, generation_transaction
from sa_dsl.auth import AuthenticationError
from sa_dsl.code_generation import ACCOUNT_URL, SIGN_IN_URL, credential_values, has_credentials
from sa_dsl.doctor import diagnose_project
from sa_dsl.manifest import load_manifest


def project_workspace(root: Path, *, api_key: str | None = None) -> object:
    (root / "architecture.py").write_text(
        "from sa_dsl import Project\nproject = Project('Example')\n", encoding="utf-8")
    manifest = root / ".service-architect/project.yaml"
    manifest.parent.mkdir(parents=True)
    manifest.write_text(
        yaml.safe_dump(
            {
                "version": 1,
                "project": {"name": "Example"},
                "authoring": {"mode": "python", "entrypoint": "architecture:project"},
                "canonical": {"output": ".service-architect/build/architecture.yaml"},
                "generation": {"targets": ["go"]},
            },
            sort_keys=False,
        ),
        encoding="utf-8",
    )
    if api_key is not None:
        (root / ".env").write_text(f"SERVICE_ARCHITECT_API_KEY={api_key}\n", encoding="utf-8")
    return load_manifest(root)


def only_diagnostic(payload: dict) -> dict:
    diagnostics = payload["diagnostics"]
    assert len(diagnostics) == 1, diagnostics
    return diagnostics[0]


class GenerationCredentialsTest(unittest.TestCase):
    def test_absent_credentials_are_reported_before_the_model_is_evaluated(self) -> None:
        with tempfile.TemporaryDirectory(prefix="sa-credentials-") as temporary:
            manifest = project_workspace(Path(temporary))
            with patch.object(generation, "execute_project") as export:
                result = generation.generate_project_archive(manifest).to_payload()
            export.assert_not_called()
        diagnostic = only_diagnostic(result)
        self.assertEqual(result["status"], "failed")
        self.assertEqual(diagnostic["code"], "SA_AUTH_REQUIRED")
        self.assertEqual(diagnostic["accountUrl"], ACCOUNT_URL)
        self.assertEqual(diagnostic["credentialFile"], ".env")
        self.assertEqual(diagnostic["credentialKey"], "SERVICE_ARCHITECT_API_KEY")
        self.assertEqual(len(diagnostic["nextSteps"]), 3)
        self.assertIn("password", diagnostic["doNot"])
        self.assertIn("architecture-check", diagnostic["localOperations"])

    def test_rejected_credentials_report_the_same_code_instead_of_failing_the_tool(self) -> None:
        exported = SimpleNamespace(
            succeeded=True, rendered_yaml="services: {}\n", diagnostics=(), source_files=())

        class Rejecting:
            @staticmethod
            def from_env(*_args, **_kwargs):
                raise AuthenticationError("Incorrect username or password")

        with tempfile.TemporaryDirectory(prefix="sa-credentials-") as temporary:
            manifest = project_workspace(Path(temporary), api_key="expired")
            with patch.object(generation, "execute_project", return_value=exported), \
                 patch.object(generation, "ServiceArchitectClient", Rejecting):
                result = generation.generate_project_archive(manifest).to_payload()
        diagnostic = only_diagnostic(result)
        self.assertEqual(diagnostic["code"], "SA_AUTH_REQUIRED")
        self.assertEqual(diagnostic["accountUrl"], SIGN_IN_URL)
        self.assertIn("Incorrect username or password", diagnostic["message"])

    def test_preview_refuses_before_evaluating_the_model_too(self) -> None:
        with tempfile.TemporaryDirectory(prefix="sa-credentials-") as temporary:
            manifest = project_workspace(Path(temporary))
            with patch.object(generation_transaction, "execute_project") as export:
                result = generation_transaction.preview_generation_transaction(manifest)
            export.assert_not_called()
        self.assertEqual(only_diagnostic(result)["code"], "SA_AUTH_REQUIRED")

    def test_an_exported_key_counts_as_configured(self) -> None:
        with tempfile.TemporaryDirectory(prefix="sa-credentials-") as temporary:
            root = Path(temporary)
            project_workspace(root)
            self.assertFalse(has_credentials(credential_values(root / ".env")))
            with patch.dict(os.environ, {"SERVICE_ARCHITECT_API_KEY": "from-environment"}):
                self.assertTrue(has_credentials(credential_values(root / ".env")))
                credentials = next(
                    check for check in diagnose_project(root)["checks"] if check["id"] == "credentials")
            self.assertEqual(credentials["status"], "pass")

    def test_the_doctor_names_the_page_when_nothing_is_configured(self) -> None:
        with tempfile.TemporaryDirectory(prefix="sa-credentials-") as temporary:
            root = Path(temporary)
            project_workspace(root)
            credentials = next(
                check for check in diagnose_project(root)["checks"] if check["id"] == "credentials")
        self.assertEqual(credentials["status"], "warning")
        self.assertIn(ACCOUNT_URL, credentials["message"])


if __name__ == "__main__":
    unittest.main()
