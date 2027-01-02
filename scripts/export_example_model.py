#!/usr/bin/env python3
"""Validate and export a typed canonical fixture for a selected runtime."""
from __future__ import annotations

import argparse
import inspect
from pathlib import Path
import sys

from sync_canonical_examples import DSL, fixture_project
from sa_dsl.runtime_contracts import CONTRACT_LANGUAGES


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("fixture", choices=[folder.name for folder in sorted((DSL / "examples").iterdir())
                                            if (folder / "project.py").is_file()])
    parser.add_argument("target", choices=CONTRACT_LANGUAGES)
    parser.add_argument("-o", "--output", type=Path, required=True)
    args = parser.parse_args()
    model = fixture_project(DSL / "examples" / args.fixture / "project.py")
    if not hasattr(model, "build_project") or not inspect.signature(model.build_project).parameters:
        parser.error("This fixture uses its existing dedicated export procedure")
    project = model.build_project(args.target)
    diagnostics = project.validate()
    if diagnostics:
        for diagnostic in diagnostics:
            print(diagnostic, file=sys.stderr)
        return 1
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(project.to_yaml(), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
