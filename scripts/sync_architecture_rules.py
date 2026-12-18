"""Synchronize read-only MCP and skill views from the servicegen rule catalog."""
from __future__ import annotations

import argparse
import json
from pathlib import Path


DSL = Path(__file__).resolve().parents[1]
DEFAULT_SOURCE = DSL.parent / "servicegen/internal/codegenerator/templates/architecture-analysis/assets/architecture-rules.json"
CATALOG = DSL / "src/sa_dsl/architecture_rules.generated.json"
SKILL = DSL / "plugins/service-architect/skills/service-architect-implementation/references/architecture-rules.md"


def markdown(document: dict) -> str:
    lines = ["# Service Architect architecture rules", "", f"Catalog version `{document['version']}`.", "",
             "Generated from the shared servicegen rule catalog. Rule status comes from the generated architecture checker.",
             "A passing static check establishes only the checked condition. `review_required` and `unverified` require further review or runtime evidence.", ""]
    for rule in document["rules"]:
        lines.extend([f"## {rule['id']} – {rule['title']}", "", f"Check: `{rule['check']}`. Severity: `{rule['severity']}`.", "",
                      rule["requirement"], "", f"Verification: `{rule['verificationMode']}`. {rule['coverage']}", "", rule["remediation"], ""])
    lines.extend(["## Guidance section rule IDs", ""])
    for group, sections in document.get("groups", {}).items():
        lines.extend([f"### {group}", ""])
        lines.extend(f"- `{section}` — {', '.join(ids)}" for section, ids in sections.items())
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=DEFAULT_SOURCE)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    if args.check and args.source == DEFAULT_SOURCE and not args.source.is_file():
        # A standalone DSL checkout can verify its two local views. The
        # coordinated release also runs this against the sibling generator.
        print("Checking local rule views; canonical servicegen checkout is unavailable")
        args.source = CATALOG
    data = args.source.read_bytes()
    document = json.loads(data)
    ids = [rule["id"] for rule in document["rules"]]
    if len(set(ids)) != len(ids):
        raise SystemExit("The architecture rule catalog has duplicate rule IDs")
    for group, sections in document.get("groups", {}).items():
        for section, referenced in sections.items():
            if set(referenced) - set(ids):
                raise SystemExit(f"Unknown rule IDs in {group}.{section}")
    for path, content in ((CATALOG, data), (SKILL, markdown(document).encode())):
        if args.check:
            if not path.is_file() or path.read_bytes() != content:
                raise SystemExit(f"Stale architecture rule view: {path}")
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(content)


if __name__ == "__main__":
    main()
