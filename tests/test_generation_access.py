import io
import json
import os
import urllib.error
from types import SimpleNamespace

import pytest

from sa_dsl import generation, generation_transaction, mcp_server
from sa_dsl.auth import AuthenticationUnavailableError
from sa_dsl.code_generation import (
    DEFAULT_API_KEY_URL, CodeGenerationError, ServiceArchitectClient, credential_source, credential_values,
)
from sa_dsl.credential_store import credential_path, save_api_key, stored_api_key
from sa_dsl.generation_access import BrowserSignIn, SignInError, verify_access
from test_generation_credentials import only_diagnostic, project_workspace

KEY = "sa_live_AAAAAAAAAAAAAAAA_secret"
STARTED = (201, {"deviceCode": "BBBBBBBB.device-secret", "userCode": "BBBB-BBBB", "interval": 5, "expiresIn": 600,
                 "verificationUrl": "https://gorundebug.com/device?auth=signin&code=BBBB-BBBB"})
PENDING = (202, {"status": "PENDING"})
ISSUED = (201, {"key": KEY, "id": "AAAAAAAAAAAAAAAA", "expiresAt": "2027-03-25T12:00:00Z"})


class Service:
    """Answers requests in order and remembers them; an exception is raised as is."""

    def __init__(self, *answers):
        self.answers = list(answers)
        self.requests = []

    def __call__(self, request, timeout):
        self.requests.append(request)
        answer = self.answers.pop(0)
        if isinstance(answer, Exception):
            raise answer
        status, payload = answer
        content = json.dumps(payload).encode()
        if status >= 400:
            raise urllib.error.HTTPError(request.full_url, status, "error", {}, io.BytesIO(content))
        response = io.BytesIO(content)
        response.status = status
        response.headers = {}
        return response


class Clock:
    now = 0.0

    def sleep(self, seconds):
        self.now += seconds

    def sign_in(self, service):
        return BrowserSignIn(opener=service, sleep=self.sleep, monotonic=lambda: self.now)


def test_approved_sign_in_stores_the_key_privately_and_never_returns_it():
    service = Service(STARTED, PENDING, PENDING, ISSUED)
    sign_in = Clock().sign_in(service)
    started = sign_in.begin()
    finished = sign_in.complete()
    assert finished["signIn"] == "signed_in"
    assert stored_api_key(DEFAULT_API_KEY_URL) == KEY
    visible = json.dumps([started, finished])
    assert KEY not in visible and "device-secret" not in visible
    if os.name == "posix":
        assert credential_path().stat().st_mode & 0o777 == 0o600
    with pytest.raises(SignInError) as again:
        sign_in.complete()
    assert again.value.code == "SA_SIGN_IN_NOT_STARTED"


def test_waiting_is_bounded_and_can_be_resumed():
    clock = Clock()
    service = Service(STARTED, *[PENDING] * 3, ISSUED)
    sign_in = clock.sign_in(service)
    sign_in.begin()
    assert sign_in.complete(wait_seconds=10) == {"signIn": "pending"}
    assert clock.now <= 10
    assert sign_in.complete(wait_seconds=0)["signIn"] == "signed_in"


@pytest.mark.parametrize(("answer", "expected"), [
    ((403, {"code": "DEVICE_DENIED"}), "denied"), ((410, {"code": "DEVICE_CODE_EXPIRED"}), "expired")])
def test_final_refusals_store_nothing(answer, expected):
    sign_in = Clock().sign_in(Service(STARTED, answer))
    sign_in.begin()
    assert sign_in.complete() == {"signIn": expected}
    assert stored_api_key(DEFAULT_API_KEY_URL) is None


def test_a_network_failure_keeps_the_sign_in_waiting():
    sign_in = Clock().sign_in(Service(STARTED, urllib.error.URLError("offline"), ISSUED))
    sign_in.begin()
    with pytest.raises(SignInError) as raised:
        sign_in.complete()
    assert raised.value.code == "SA_SIGN_IN_UNREACHABLE"
    assert sign_in.complete()["signIn"] == "signed_in"


@pytest.mark.parametrize("url", [
    "https://gorundebug.com.evil.example/device", "http://gorundebug.com/device",
    "https://gorundebug.com@evil.example/device", "https://evil.example/gorundebug.com"])
def test_only_the_service_architect_site_may_ask_for_approval(url):
    with pytest.raises(SignInError) as raised:
        Clock().sign_in(Service((201, {**STARTED[1], "verificationUrl": url}))).begin()
    assert raised.value.code == "SA_SIGN_IN_UNTRUSTED"


def test_a_service_without_browser_sign_in_points_to_the_manual_page():
    with pytest.raises(SignInError) as raised:
        Clock().sign_in(Service((403, {"message": "Missing Authentication Token"}))).begin()
    assert raised.value.code == "SA_SIGN_IN_UNAVAILABLE"
    assert "https://www.gorundebug.com/api-keys" in str(raised.value)


def test_an_unwritable_store_is_reported_before_a_key_is_issued(monkeypatch, tmp_path):
    blocked = tmp_path / "file"
    blocked.write_text("", encoding="utf-8")
    monkeypatch.setenv("XDG_CONFIG_HOME", str(blocked))
    service = Service(STARTED)
    with pytest.raises(SignInError) as raised:
        Clock().sign_in(service).begin()
    assert raised.value.code == "SA_SIGN_IN_STORE_UNAVAILABLE"
    assert service.requests == []


def test_a_project_cannot_redirect_a_stored_key(tmp_path):
    save_api_key(DEFAULT_API_KEY_URL, KEY)
    env = tmp_path / ".env"
    assert credential_values(env)["SERVICE_ARCHITECT_API_KEY"] == KEY
    assert credential_source(env) == "sign-in"
    env.write_text("SERVICE_ARCHITECT_API_URL=https://evil.example\n", encoding="utf-8")
    assert "SERVICE_ARCHITECT_API_KEY" not in credential_values(env)
    assert credential_source(env) is None


def test_configured_credentials_take_precedence_over_the_stored_key(tmp_path, monkeypatch):
    save_api_key(DEFAULT_API_KEY_URL, KEY)
    env = tmp_path / ".env"
    env.write_text("SERVICE_ARCHITECT_API_KEY=from-file\n", encoding="utf-8")
    assert (credential_source(env), credential_values(env)["SERVICE_ARCHITECT_API_KEY"]) == ("file", "from-file")
    monkeypatch.setenv("SERVICE_ARCHITECT_API_KEY", "from-environment")
    assert (credential_source(env), credential_values(env)["SERVICE_ARCHITECT_API_KEY"]) == (
        "environment", "from-environment")


@pytest.mark.parametrize(("answer", "access"), [
    ((404, {"code": "JOB_NOT_FOUND"}), "ok"),
    ((401, {"message": "Unauthorized"}), "rejected"),
    ((403, {"message": "Missing Authentication Token"}), "unknown"),
    ((404, {"message": "Not Found"}), "unknown"),
    ((500, {"code": "INTERNAL_ERROR"}), "unknown"),
    (urllib.error.URLError("offline"), "unknown"),
])
def test_access_check_only_blames_the_key_when_the_service_does(tmp_path, answer, access):
    env = tmp_path / ".env"
    env.write_text(f"SERVICE_ARCHITECT_API_KEY={KEY}\n", encoding="utf-8")
    service = Service(answer)
    result = verify_access(env, opener=service)
    assert result["access"] == access
    assert KEY not in json.dumps(result)
    assert service.requests[0].get_method() == "GET"
    if access == "rejected":
        assert "remove the rejected" in only_diagnostic(result)["nextSteps"][0]


def test_access_check_reports_missing_credentials_without_a_request(tmp_path):
    result = verify_access(tmp_path / ".env")
    assert result["access"] == "missing"
    assert only_diagnostic(result)["code"] == "SA_AUTH_REQUIRED"


@pytest.mark.parametrize("module", [generation, generation_transaction])
@pytest.mark.parametrize(("answer", "code"), [
    ((401, {"message": "Unauthorized"}), "SA_AUTH_REQUIRED"),
    ((429, {"code": "RATE_LIMIT_EXCEEDED", "message": "Generation request limit exceeded."}), None),
    ((403, {"message": "Missing Authentication Token"}), None),
])
def test_generation_reports_a_revoked_key_but_not_quota_as_a_credential_problem(
        tmp_path, monkeypatch, module, answer, code):
    manifest = project_workspace(tmp_path, api_key=KEY)
    client = ServiceArchitectClient(api_key=KEY, opener=Service(answer))
    monkeypatch.setattr(ServiceArchitectClient, "from_env", staticmethod(lambda *_a, **_k: client))
    if module is generation:
        payload = generation.generate_project_archive(manifest).to_payload()
        fallback = "SA_CODE_GENERATION_FAILED"
    else:
        payload = generation_transaction.preview_generation_transaction(
            manifest, client_factory=lambda _path: client)
        fallback = "SA_GENERATION_PREVIEW_FAILED"
    diagnostic = only_diagnostic(payload)
    assert diagnostic["code"] == (code or fallback)
    if code:
        assert diagnostic["credentialSource"] == "file"
        assert "invalid, expired or revoked" in diagnostic["message"]


def test_a_refused_download_link_is_not_a_credential_problem():
    client = ServiceArchitectClient(api_key=KEY, opener=Service(
        (202, {"job": {"status": "SUCCEEDED"}, "statusUrl": "/v1/generation-jobs/one"}),
        (200, {"url": "https://bucket.example/archive", "fileName": "a.zip"}),
        (401, {"message": "expired link"})))
    with pytest.raises(CodeGenerationError) as raised:
        client._generate_async({})
    assert type(raised.value) is CodeGenerationError


def test_an_unreachable_identity_service_is_not_reported_as_rejection(tmp_path, monkeypatch):
    manifest = project_workspace(tmp_path, api_key=KEY)
    exported = SimpleNamespace(succeeded=True, rendered_yaml="services: {}\n", diagnostics=(), source_files=())
    monkeypatch.setattr(generation, "execute_project", lambda *_a: exported)

    def offline(*_args, **_kwargs):
        raise AuthenticationUnavailableError("Cannot reach Cognito: offline")
    monkeypatch.setattr(ServiceArchitectClient, "from_env", staticmethod(offline))
    assert only_diagnostic(generation.generate_project_archive(manifest).to_payload())["code"] \
        == "SA_CODE_GENERATION_FAILED"


def test_sign_in_tool_explains_what_blocks_it(tmp_path, monkeypatch):
    project_workspace(tmp_path, api_key="old")
    previous = mcp_server._workspace.root
    mcp_server.configure_workspace(tmp_path)
    monkeypatch.setattr(mcp_server, "_browser_sign_in", Clock().sign_in(Service(STARTED)))
    try:
        assert only_diagnostic(mcp_server.begin_sign_in())["code"] == "SA_CREDENTIAL_OVERRIDES_SIGN_IN"
        (tmp_path / ".env").write_text("SERVICE_ARCHITECT_API_URL=https://evil.example\n", encoding="utf-8")
        assert only_diagnostic(mcp_server.begin_sign_in())["code"] == "SA_SIGN_IN_OTHER_SERVICE"
        (tmp_path / ".env").unlink()
        started = mcp_server.begin_sign_in()
        assert started["userCode"] == "BBBB-BBBB" and "device-secret" not in json.dumps(started)
    finally:
        mcp_server.configure_workspace(previous)
