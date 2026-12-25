"""The API key obtained by browser sign-in, kept per person and outside every project."""
from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path
from typing import Any


def credential_path() -> Path:
    base = os.environ.get("XDG_CONFIG_HOME")
    return (Path(base) if base else Path.home() / ".config") / "service-architect" / "credentials.json"


def stored_api_key(api_url: str) -> str | None:
    """Return the key only for the service that issued it.

    A project may select another API URL in its own .env, so a key must never
    follow the project to a server that did not issue it.
    """
    entry = _read().get(_service(api_url))
    key = entry.get("key") if isinstance(entry, dict) else None
    return key if isinstance(key, str) and key else None


def save_api_key(api_url: str, key: str, *, expires_at: str | None = None) -> Path:
    keys = _read()
    keys[_service(api_url)] = {"key": key, **({"expiresAt": expires_at} if expires_at else {})}
    _write(keys)
    return credential_path()


def require_writable_store() -> None:
    """Fail before a one-time key is issued rather than after."""
    _write(_read())


def _service(api_url: str) -> str:
    return api_url.rstrip("/")


def _read() -> dict[str, Any]:
    try:
        document = json.loads(credential_path().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    keys = document.get("keys") if isinstance(document, dict) else None
    return keys if isinstance(keys, dict) else {}


def _write(keys: dict[str, Any]) -> None:
    path = credential_path()
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    # mkstemp creates the file readable by its owner only, before it has content.
    descriptor, temporary = tempfile.mkstemp(prefix=".credentials-", dir=path.parent)
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8") as handle:
            json.dump({"version": 1, "keys": keys}, handle, indent=2)
        os.replace(temporary, path)
    except BaseException:
        Path(temporary).unlink(missing_ok=True)
        raise
