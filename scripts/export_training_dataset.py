#!/usr/bin/env python3
"""Export reproducible chat-format supervised fine-tuning data from the catalogue."""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import re
import sys

DSL = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(DSL / "src"))

from sa_dsl.canonical_examples import catalogue

SYSTEM = ("You are implementing a Service Architect project. Use typed Python for the architecture. "
          "Preserve generated business-function contracts, maker configuration, context propagation and typed dependencies. "
          "Return the complete requested source files using the specified SDK and existing project conventions.")


def compact(value) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def digest(value) -> str:
    return hashlib.sha256(compact(value).encode("utf-8")).hexdigest()


def file_answer(file: dict) -> str:
    return f"File: `{file['path']}`\n```\n{file['code'].rstrip()}\n```"


def message_pair(prompt: str, answer: str) -> dict:
    return {"messages": [{"role": "system", "content": SYSTEM},
                         {"role": "user", "content": prompt},
                         {"role": "assistant", "content": answer}]}


def family(item: dict) -> str:
    return "processorder" if item["project"] in {"goexample", "pyexample", "tsexample", "rustexample", "cppexample", "cppcoroexample"} else item["project"]


def identity(item: dict) -> str:
    model = item["model"]
    node = next(iter(model["node"].values()))
    function = (model.get("endpoint") or {}).get("functionName") or node.get("functionName") or item["name"]
    return "/".join((family(item), model.get("service", ""), item["operator"], function))


def group(item: dict) -> str:
    return item.get("pythonModelPath") or family(item)


def source_record(source: dict) -> dict:
    return {key: source[key] for key in ("path", "source", "sha256") if key in source}


def implementation_records(data: dict) -> list[dict]:
    records = []
    seen = set()
    for item in sorted(data["entries"], key=lambda value: value["id"]):
        implementation = item.get("implementation")
        if not implementation or implementation["truncated"] or item.get("kind") == "handler-fragment":
            continue
        key = (item["language"], implementation["sha256"])
        if key in seen:
            continue
        seen.add(key)
        model = item["model"]
        node = next(iter(model["node"].values()))
        description = item.get("behaviour") or (model.get("endpoint") or {}).get("functionDescription") or node.get("functionDescription") or item["name"]
        # The task includes architecture and type contracts, never the expected code.
        contract = {k: model[k] for k in ("service", "pipeline", "node", "producers", "consumers", "links", "endpoint", "types") if k in model}
        tests = [test for test in item.get("tests", []) if not test["truncated"] and test["sha256"] != implementation["sha256"]
                 and item.get("testScope") not in {"project", "package"}]
        files = [implementation, *tests]
        prompt = (f"Implement {item['name']} in the existing {family(item)} project for the {item['language']} SDK.\n"
                  f"Behaviour:\n{description}\n"
                  f"Operator: {item['operator']}; connector: {item.get('connector', 'none')}.\n"
                  f"Maker: {item.get('maker') or 'Use the maker defined by the generated function contract'}.\n"
                  f"Declared graph and types:\n{compact(contract)}\n"
                  "Return the complete implementation" + (" and its task-specific tests" if tests else "") + " in these files:\n"
                  + "\n".join(file["path"] for file in files))
        records.append({"kind": "implementation", "language": item["language"], "group": group(item),
                        "identity": identity(item), "sources": [source_record(file) for file in files],
                        "record": message_pair(prompt, "\n\n".join(file_answer(file) for file in files))})
    return records


def sdk_api_records(data: dict) -> list[dict]:
    records = []
    for item in data["entries"]:
        if item.get("kind") != "sdk-test":
            continue
        for test in item["tests"]:
            if test["truncated"]:
                continue
            patterns = (r"\bfunc (Test\w+)\(", r"\bdef (test_\w+)\(", r"\btest\(\s*[\"']([^\"']+)",
                        r"#\[test\]\s*fn (\w+)\(", r"\b(?:TEST|UTEST)\(\s*(\w+\s*,\s*\w+)")
            cases = [name for pattern in patterns for name in re.findall(pattern, test["code"])]
            prompt = (f"Implement the canonical SDK unit tests for {item['name']} in {item['language']}. "
                      f"Use the existing public SDK contracts and the SDK repository test conventions. "
                      f"Target file: {test['path']}. "
                      + ("Cover these test cases: " + "; ".join(cases) + ". " if cases else "")
                      + "Return the complete test source.")
            key = "sdk-api/" + item["name"]
            records.append({"kind": "sdk-api", "language": item["language"], "group": key, "identity": key,
                            "sources": [source_record(test)], "record": message_pair(prompt, file_answer(test))})
    return records


def architecture_records(data: dict) -> list[dict]:
    by_model = defaultdict(list)
    for item in data["entries"]:
        if item.get("pythonModelPath") and item.get("kind") != "handler-fragment":
            by_model[item["pythonModelPath"]].append(item)
    records = []
    for path, model in sorted(data["pythonModels"].items()):
        if model["truncated"] or not by_model[path]:
            continue
        entries = by_model[path]
        # The authored canonical model's default language is Go. Other projections
        # supply native implementation examples under their own SDK identities.
        baseline = [item for item in entries if item["language"] == "go"] or entries[:1]
        nodes, links, types, endpoints = {}, {}, {}, {}
        for item in baseline:
            view = item["model"]
            nodes.update(view["node"])
            nodes.update(view.get("producers", {}))
            nodes.update(view.get("consumers", {}))
            links.update(view.get("links", {}))
            types.update(view.get("types", {}))
            if endpoint := view.get("endpoint"):
                endpoints[next(iter(view["node"]))] = endpoint
        contract = {"nodes": nodes, "links": links, "types": types, "endpoints": endpoints}
        prompt = (f"Write the typed Service Architect Python architecture source for the existing {family(baseline[0])} project.\n"
                  f"Use its existing modules, types, services and pipeline names. Target file: {path}.\n"
                  f"Declared architecture, business requirements and edges:\n{compact(contract)}\n"
                  "Return the complete Python DSL file, preserving the process contracts.")
        records.append({"kind": "architecture", "language": "python-dsl", "group": path, "identity": path,
                        "sources": [source_record(model)], "record": message_pair(prompt, file_answer(model))})
    return records


def split_records(records: list[dict], validation_fraction: float, seed: str) -> tuple[list[dict], list[dict]]:
    if not 0 < validation_fraction < 1:
        raise ValueError("validation fraction must be between zero and one")
    # Group authored pipelines and every translation of a shared function so
    # one change cannot appear in both datasets under a different SDK.
    parents = {item["group"]: item["group"] for item in records}
    def root(value: str) -> str:
        while parents[value] != value:
            value = parents[value]
        return value
    identities = {}
    for item in records:
        keys = ["function:" + item["identity"], *("source:" + source["sha256"] for source in item["sources"])]
        for key in keys:
            previous = identities.setdefault(key, item["group"])
            first, second = sorted((root(previous), root(item["group"])))
            parents[second] = first
    groups = defaultdict(list)
    for item in records:
        groups[root(item["group"])].append(item)
    if len(groups) < 2:
        raise ValueError("At least two independent model groups are needed to split the dataset")
    ordered = sorted(groups, key=lambda group_name: digest([seed, group_name]))
    target = max(1, round(len(records) * validation_fraction))
    # Select whole groups with the closest available count, preserving the
    # seeded tie-breaking order. At most len(records) counts can be reached.
    choices = {0: ()}
    for name in ordered:
        for count, names in list(choices.items()):
            choices.setdefault(count + len(groups[name]), (*names, name))
    best = min((count for count in choices if 0 < count < len(records)),
               key=lambda count: (abs(count - target), count))
    validation_groups = set(choices[best])
    train, validation = [], []
    for name in ordered:
        destination = validation if name in validation_groups else train
        destination.extend(sorted(groups[name], key=lambda item: digest(item["record"])))
    return train, validation


def export(output: Path, validation_fraction: float = 0.15, seed: str = "service-architect-v1") -> dict:
    data = catalogue()
    records = implementation_records(data) + architecture_records(data) + sdk_api_records(data)
    unique = {digest(item["record"]): item for item in records}
    train, validation = split_records(list(unique.values()), validation_fraction, seed)
    output.mkdir(parents=True, exist_ok=True)
    manifest = {"schemaVersion": "1.0", "exampleVersion": data["version"], "seed": seed,
                "requestedValidationFraction": validation_fraction, "catalogSha256": digest(data), "splits": {}}
    provenance = []
    for name, split in (("train", train), ("validation", validation)):
        text = "".join(compact(item["record"]) + "\n" for item in split)
        path = output / f"{name}.jsonl"
        path.write_text(text, encoding="utf-8")
        manifest["splits"][name] = {"file": path.name, "records": len(split), "sha256": hashlib.sha256(text.encode()).hexdigest(),
                                    "byKind": dict(Counter(item["kind"] for item in split)),
                                    "byLanguage": dict(Counter(item["language"] for item in split))}
        provenance.extend({"split": name, "line": number, "recordSha256": digest(item["record"]),
                           "group": item["group"], "identity": item["identity"], "kind": item["kind"],
                           "language": item["language"], "sources": item["sources"]}
                          for number, item in enumerate(split, 1))
    (output / "provenance.jsonl").write_text("".join(compact(item) + "\n" for item in provenance), encoding="utf-8")
    (output / "manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return manifest


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=DSL / "dist/canonical-training")
    parser.add_argument("--validation-fraction", type=float, default=0.15)
    parser.add_argument("--seed", default="service-architect-v1")
    args = parser.parse_args()
    print(json.dumps(export(args.output, args.validation_fraction, args.seed), indent=2))


if __name__ == "__main__":
    main()
