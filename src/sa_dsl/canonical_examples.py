"""Deterministic lookup over the packaged, release-aligned example catalogue."""
from __future__ import annotations

import json
import re
from functools import lru_cache
from importlib.resources import files
from typing import Any

from .runtime_contracts import contract_language


def normalized(value: str) -> str:
    return re.sub(r"[^a-z0-9]", "", value.casefold())


def connector_family(value: str) -> str:
    key = normalized(value)
    if key.startswith("postgresql"):
        return "postgresql"
    if key.startswith("s3"):
        return "s3"
    if key.startswith("rabbitmq"):
        return "rabbitmq"
    if key in {"natscore", "nats"}:
        return "nats"
    if key in {"natsjetstream", "jetstream"}:
        return "jetstream"
    if key in {"apachepulsar", "pulsar"}:
        return "pulsar"
    return key


@lru_cache(maxsize=1)
def catalogue() -> dict[str, Any]:
    return json.loads(files("sa_dsl").joinpath("canonical_examples.generated.json").read_text(encoding="utf-8"))


def select_examples(language: str, operator: str | None = None, connector: str | None = None,
                    feature: str | None = None, limit: int = 2, operation: str | None = None, *,
                    example: str | None = None, detail: str = "summary") -> dict[str, Any]:
    """One example in full and the names of the others, unless every match is wanted."""
    if example is not None:
        found = find_examples(language)
        item = next((item for item in catalogue()["entries"]
                     if item["id"] == example and item["language"] == found["language"]), None)
        if item is None:
            raise ValueError(f"Unknown {found['language']} example {example!r}; use an id from otherExamples")
        return {"version": found["version"], "language": found["language"], "total": 1, "examples": [_complete(item)]}
    result = find_examples(language, operator, connector, feature, limit, operation)
    if detail == "full" or not result["examples"]:
        return result
    others = find_examples(language, operator, connector, feature, 5, operation)["examples"][1:]
    # The coverage lists every value of every filter; it helps only when nothing matched.
    return {**{key: value for key, value in result.items() if key != "coverage"},
            "detail": "summary", "examples": result["examples"][:1], "remaining": result["total"] - 1,
            "otherExamples": [{key: item[key] for key in ("id", "project", "operator", "features")} for item in others],
            "more": "If this example is not enough, read one of otherExamples with example=<id>."}


def _complete(item: dict[str, Any]) -> dict[str, Any]:
    path = item.get("pythonModelPath")
    return {**item, **({"pythonModel": catalogue()["pythonModels"][path]} if path else {})}


def find_examples(language: str, operator: str | None = None, connector: str | None = None,
                  feature: str | None = None, limit: int = 2, operation: str | None = None) -> dict[str, Any]:
    lang = contract_language(language)
    if lang is None:
        raise ValueError(f"Unknown SDK language {language!r}; use go, python, typescript, rust, cpp-userver or cpp-coro")
    if not 1 <= limit <= 5:
        raise ValueError("limit must be 1..5")
    data = catalogue()
    entries = [item for item in data["entries"] if item["language"] == lang]
    coverage = {
        "operators": sorted({item["operator"] for item in entries if item["operator"]}),
        "connectors": sorted({item["connector"] for item in entries if item.get("connector")}),
        "features": sorted({tag for item in entries for tag in item["features"]}),
    }
    if not any((operator, connector, feature, operation)):
        return {"version": data["version"], "language": lang, "coverage": coverage, "total": len(entries), "examples": []}
    matches = [item for item in entries
               if (not operator or normalized(item["operator"]) == normalized(operator))
               and (not connector or connector_family(item.get("connector", "")) == connector_family(connector)
                    and (normalized(connector) in {connector_family(connector), "natscore", "natsjetstream", "apachepulsar", "rabbitmqamqp10"}
                         or normalized(item.get("connector", "")) == normalized(connector)))
               and (not feature or any(normalized(tag) == normalized(feature) for tag in item["features"]))
               and (not operation or normalized(item.get("queryOperation", "")) == normalized(operation))]
    matches.sort(key=lambda item: (not bool(item.get("implementation")), not bool(item.get("tests")),
                                  item["project"], item["name"], item["id"]))
    examples = [_complete(item) for item in matches[:limit]]
    return {"version": data["version"], "language": lang, "total": len(matches), "examples": examples,
            "remaining": max(0, len(matches) - limit), "coverage": coverage,
            "notice": "Examples are source excerpts from the named canonical project. Feature tags identify concrete code/model evidence, not proof of correctness. A missing match does not establish that the SDK lacks the feature."}
