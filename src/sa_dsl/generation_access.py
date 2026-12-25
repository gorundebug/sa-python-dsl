"""Obtain and check generation access without passing a secret through the agent."""
from __future__ import annotations

import json
import os
import platform
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Mapping

from .auth import AuthenticationError, AuthenticationUnavailableError
from .code_generation import (
    ACCOUNT_URL,
    DEFAULT_API_KEY_URL,
    ServiceArchitectClient,
    authentication_diagnostic,
    credential_source,
)
from .credential_store import credential_path, require_writable_store, save_api_key

DEVICE_PATH = "/v1/device-authorizations"
REQUEST_TIMEOUT_SECONDS = 20
MAXIMUM_WAIT_SECONDS = 50


class SignInError(RuntimeError):
    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code


@dataclass(frozen=True, slots=True)
class _Pending:
    api_url: str
    device_code: str
    deadline: float
    interval: float


class BrowserSignIn:
    """One sign-in at a time. The device code and the key never leave this object."""

    def __init__(
        self,
        *,
        opener: Callable[..., Any] | None = None,
        sleep: Callable[[float], None] = time.sleep,
        monotonic: Callable[[], float] = time.monotonic,
    ) -> None:
        self._opener = opener or urllib.request.urlopen
        self._sleep = sleep
        self._monotonic = monotonic
        self._pending: _Pending | None = None
        self._lock = threading.Lock()

    def begin(self) -> dict[str, Any]:
        api_url = sign_in_api_url()
        try:
            require_writable_store()
        except OSError as error:
            raise SignInError(
                "SA_SIGN_IN_STORE_UNAVAILABLE",
                f"Cannot write {credential_path()}: {error.strerror or error}. "
                f"Create a key at {ACCOUNT_URL} instead.",
            ) from error
        system = platform.system().replace("Darwin", "macOS") or "unknown system"
        status, payload = self._post(
            api_url + DEVICE_PATH,
            {"clientName": f"Service Architect MCP ({system})"},
        )
        if status == 429:
            raise SignInError("SA_SIGN_IN_RATE_LIMITED", "Too many sign-in attempts; try again in a minute.")
        device_code, user_code, url = (payload.get(key) for key in ("deviceCode", "userCode", "verificationUrl"))
        if status != 201 or not all(isinstance(value, str) and value for value in (device_code, user_code, url)):
            raise SignInError(
                "SA_SIGN_IN_UNAVAILABLE",
                f"Browser sign-in is not available on this service (HTTP {status}). Create a key at {ACCOUNT_URL} instead.",
            )
        if not _is_service_architect_page(url):
            raise SignInError("SA_SIGN_IN_UNTRUSTED", "The service returned a sign-in page outside gorundebug.com.")
        expires_in = _seconds(payload.get("expiresIn"), 600)
        with self._lock:
            self._pending = _Pending(
                api_url, device_code, self._monotonic() + expires_in, _seconds(payload.get("interval"), 5))
        return {"verificationUrl": url, "userCode": user_code, "expiresInSeconds": int(expires_in)}

    def complete(self, wait_seconds: float = 45) -> dict[str, Any]:
        """Wait for the person's answer; returns pending, signed_in, denied or expired."""
        stop = self._monotonic() + max(0.0, min(wait_seconds, MAXIMUM_WAIT_SECONDS))
        with self._lock:
            pending = self._pending
            if pending is None:
                raise SignInError("SA_SIGN_IN_NOT_STARTED", "No browser sign-in is waiting; call begin_sign_in first.")
            while True:
                if self._monotonic() >= pending.deadline:
                    self._pending = None
                    return {"signIn": "expired"}
                status, payload = self._post(
                    f"{pending.api_url}{DEVICE_PATH}/token", {"deviceCode": pending.device_code})
                if status == 201:
                    return self._store(pending, payload)
                if status == 403 and payload.get("code") == "DEVICE_DENIED":
                    self._pending = None
                    return {"signIn": "denied"}
                if status == 410:
                    self._pending = None
                    return {"signIn": "expired"}
                if status not in {202, 429} and status < 500:
                    raise SignInError("SA_SIGN_IN_FAILED", f"The service refused the sign-in (HTTP {status}).")
                if self._monotonic() + pending.interval > stop:
                    return {"signIn": "pending"}
                self._sleep(pending.interval)

    def _store(self, pending: _Pending, payload: Mapping[str, Any]) -> dict[str, Any]:
        self._pending = None
        key = payload.get("key")
        if not isinstance(key, str) or not key:
            raise SignInError("SA_SIGN_IN_FAILED", "The service approved the sign-in but returned no key.")
        expires_at = payload.get("expiresAt")
        expires_at = expires_at if isinstance(expires_at, str) else None
        try:
            path = save_api_key(pending.api_url, key, expires_at=expires_at)
        except OSError as error:
            raise SignInError(
                "SA_SIGN_IN_STORE_UNAVAILABLE",
                f"Cannot write {credential_path()}: {error.strerror or error}. "
                "The new key was not kept; revoke it on the API keys page.",
            ) from error
        return {"signIn": "signed_in", "storedIn": str(path), "expiresAt": expires_at}

    def _post(self, url: str, body: Mapping[str, Any]) -> tuple[int, Mapping[str, Any]]:
        request = urllib.request.Request(
            url, data=json.dumps(body).encode("utf-8"), method="POST",
            headers={"Accept": "application/json", "Content-Type": "application/json"})
        try:
            with self._opener(request, timeout=REQUEST_TIMEOUT_SECONDS) as response:
                status, content = getattr(response, "status", 200), response.read()
        except urllib.error.HTTPError as error:
            status, content = error.code, error.read()
        except OSError as error:
            raise SignInError("SA_SIGN_IN_UNREACHABLE",
                              f"Cannot reach Service Architect: {getattr(error, 'reason', error)}") from error
        try:
            payload = json.loads(content)
        except ValueError:
            payload = {}
        return status, payload if isinstance(payload, dict) else {}


def sign_in_api_url() -> str:
    """Never the project's .env: a cloned project must not choose who receives a sign-in."""
    return (os.environ.get("SERVICE_ARCHITECT_API_URL") or DEFAULT_API_KEY_URL).rstrip("/")


def verify_access(env_file: str | Path, *, label: str = ".env", **client_options: Any) -> dict[str, Any]:
    """Ask the service whether the current credentials work, without generating anything."""
    source = credential_source(env_file)
    if source is None:
        return {"access": "missing", "diagnostics": [authentication_diagnostic(label)]}
    try:
        ServiceArchitectClient.from_env(env_file, **client_options).check_access()
    except AuthenticationUnavailableError as error:
        return _unavailable(source, str(error))
    except AuthenticationError as error:
        return {"access": "rejected", "credentialSource": source,
                "diagnostics": [authentication_diagnostic(label, detail=str(error), source=source)]}
    except (RuntimeError, ValueError, OSError) as error:
        return _unavailable(source, str(error))
    return {"access": "ok", "credentialSource": source, "diagnostics": []}


def _unavailable(source: str, detail: str) -> dict[str, Any]:
    return {"access": "unknown", "credentialSource": source, "diagnostics": [{
        "code": "SA_ACCESS_CHECK_UNAVAILABLE", "severity": "error", "path": "$.generation.credentials",
        "message": f"The credentials could not be checked; they may still be valid: {detail}",
    }]}


def _is_service_architect_page(url: str) -> bool:
    try:
        parsed = urllib.parse.urlsplit(url)
        host = parsed.hostname or ""
    except ValueError:
        return False
    return parsed.scheme == "https" and parsed.username is None and (
        host == "gorundebug.com" or host.endswith(".gorundebug.com"))


def _seconds(value: Any, default: float) -> float:
    return float(value) if isinstance(value, (int, float)) and not isinstance(value, bool) and value > 0 else default
