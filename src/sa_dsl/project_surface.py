from __future__ import annotations

from typing import Any, Mapping


# Ownership is read from the generated integrity manifest; the common command
# set was compared across all six language packs. Placement conventions and the
# single-setup-path rule are review guidance.
PROJECT_SURFACE: Mapping[str, Any] = {
    "purpose": "Add project-specific build, delivery and environment work through the generated project's own extension points, and configure every environment through one setup path.",
    "ownership": {
        "rule": "The file name is the ownership boundary. A name containing `generated` belongs to the generator and is replaced on merge; everything else is yours. The generated integrity manifest lists the protected files exactly, and SA-GENERATED-001 enforces it.",
        "yours": [
            "the root Makefile, which the generator emits containing only an include of its own makefile",
            "the service file in the generated app package, holding the phase hooks",
            "the non-generated Compose files",
            "the service configuration shape and the environment values file",
            "any further file you add that is not named generated",
        ],
        "generated": [
            "the generated makefiles, including the per-language and dependency-proxy fragments",
            "the generated Compose files",
            "the generated sources, configuration types, scripts and the architecture checker",
        ],
        "howToCheck": "Read the integrity manifest rather than guessing: a path listed there is generator-owned, and editing it is reported as a violation instead of surviving the next merge.",
    },
    "makeSurface": {
        "rule": "Project-specific work is added to the root Makefile, not to a new script stack. The generated makefile is included from it and exposes its extension points as variables.",
        "variables": "The generated makefile declares per-language target lists, among them the build, test, lint, fmt, gen, clean, tools, docker build, docker dev build and integration target lists, and defines its other settings with conditional assignment.",
        "pattern": "Set or override a target list before including the generated makefile, then add your own targets after it. Overriding the docker build list with a project target is how a project substitutes its own runtime image build while leaving the generated compile and test targets untouched.",
        "bundleHook": "The bundle build additionally includes an optional project makefile fragment from the bundle directory, if present.",
        "discovery": "Run the help target before adding anything. Sixty-seven targets are identical across all six language packs, so a target you need most likely exists.",
    },
    "commands": {
        "note": "These exist in every language pack. Use them rather than reimplementing their work.",
        "develop": ["all", "init", "build", "test", "lint", "lint-fix", "fmt", "gen", "clean", "tools", "ci", "help"],
        "verify": ["architecture-check", "integration-test", "merge-check", "merge-validate"],
        "merge": ["merge"],
        "compose": ["run", "docker-build", "docker-build-local", "docker-build-dev", "docker-bundle-build", "docker-up", "docker-up-dev", "docker-start", "docker-down", "docker-restart", "docker-clean"],
        "kubernetes": ["kubernetes-up", "kubernetes-build", "kubernetes-deploy", "kubernetes-services-up", "kubernetes-status", "kubernetes-test", "kubernetes-down", "kubernetes-clean"],
        "dependencies": ["dependency-cache-up", "dependency-cache-status", "dependency-cache-env", "dependency-cache-docker-env", "dependency-cache-docker-build", "dependency-cache-refresh", "dependency-cache-down", "dependency-cache-clean"],
        "observability": ["grafana-dashboards"],
        "perService": "Debug, git push and git delete targets are generated per service and per module, so their names follow the project's own content.",
    },
    "environments": {
        "rule": "Production, staging and test share one setup path and differ only in values. Do not create a separate script, compose stack or deployment path per environment.",
        "mechanism": [
            "The generator emits the configuration shape for every configurable value of the model, with a substitution placeholder per value.",
            "A values file supplies the actual values for one environment.",
            "The service start function takes both paths, which the generated entry point defaults to the project layout.",
            "The environment itself is one of those values, and the generated service file already selects the telemetry engines from it.",
        ],
        "consequence": "The same binary, the same commands and the same manifests serve every environment. A setup that passed in test and failed in production is then a difference in values, which is readable, rather than a difference in paths, which is not.",
        "testEnvironments": "A scenario owns its fixture data and its assertions, and takes its environment from the same build and deployment implementation. It does not carry its own build, image or chart.",
    },
    "antiPatterns": [
        "A new shell script that repeats what a generated target already does.",
        "A separate setup path per environment, which is the defect this surface exists to prevent.",
        "Editing a generated makefile or Compose file instead of setting the variable it exposes.",
        "A substitute service binary built specifically for acceptance.",
        "Assuming a target does not exist without running the help target.",
        "Bypassing a broken standard entrypoint and presenting an alternate deployment as its acceptance.",
    ],
    "reviewQuestions": [
        "Does any added script duplicate a generated target?",
        "Do production, staging and test differ in anything other than their values file?",
        "Was any generated file edited where a variable or hook was available?",
        "Do ordinary runs, local runs and acceptance share one build implementation and one artifact contract?",
        "After a merge, do the project's own targets and hooks still exist?",
    ],
    "relatedResources": [
        "servicegen://semantics/service-composition",
        "servicegen://authoring/implementation-guidelines",
        "servicegen://authoring/change-gates",
        "servicegen://authoring/architecture-rules",
        "servicegen://authoring/review-checklist",
    ],
    "verification": {
        "enforced": [
            "Generated-file ownership, through the integrity manifest and SA-GENERATED-001 and SA-GENERATED-002.",
        ],
        "notEnforced": [
            "Whether added work went through a make extension point or a parallel script.",
            "Whether environments share one setup path.",
        ],
    },
}
