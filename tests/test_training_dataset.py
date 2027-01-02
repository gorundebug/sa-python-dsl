import hashlib
import json
from pathlib import Path

from scripts.export_training_dataset import digest, export
from sa_dsl.runtime_contracts import CONTRACT_LANGUAGES, CONTRACT_VERSION


def _rows(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


def test_training_dataset_is_reproducible_and_has_disjoint_source_groups(tmp_path):
    first, second = tmp_path / "first", tmp_path / "second"
    manifest = export(first)
    assert export(second) == manifest
    assert manifest["exampleVersion"] == CONTRACT_VERSION
    provenance = _rows(first / "provenance.jsonl")
    train, validation = {}, {}
    for name, info in manifest["splits"].items():
        path = first / info["file"]
        rows = _rows(path)
        assert path.read_bytes() == (second / info["file"]).read_bytes()
        assert hashlib.sha256(path.read_bytes()).hexdigest() == info["sha256"]
        assert info["records"] == len(rows)
        assert set(CONTRACT_LANGUAGES) <= set(info["byLanguage"])
        assert info["byKind"]["architecture"] > 0
        assert info["byKind"]["implementation"] > 0
        for number, (row, source) in enumerate(zip(rows, (item for item in provenance if item["split"] == name), strict=True), 1):
            assert source["line"] == number
            assert source["recordSha256"] == digest(row)
            assert [message["role"] for message in row["messages"]] == ["system", "user", "assistant"]
            assert all(message["content"] for message in row["messages"])
            assert source["sources"]
            assert all(item.get("sha256") for item in source["sources"])
            target = train if name == "train" else validation
            for key, values in (("groups", [source["group"]]), ("identities", [source["identity"]]),
                                ("records", [source["recordSha256"]]), ("sources", [item["sha256"] for item in source["sources"]])):
                target.setdefault(key, set()).update(values)
    assert all(not train[key] & validation[key] for key in train)
    assert sum(info["byKind"].get("sdk-api", 0) for info in manifest["splits"].values()) > 0
