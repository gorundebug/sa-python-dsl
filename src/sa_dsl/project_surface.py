from __future__ import annotations

from typing import Any, Mapping


# Ownership is read from the generated integrity manifest; the common command
# set was compared across all six language packs. Placement conventions and the
# single-setup-path rule are review guidance.
PROJECT_SURFACE: Mapping[str, Any] = {
    "purpose": "Add project-specific build, delivery and environment work through the generated project's own extension points, and configure every environment through one setup path.",
    "ownership": {
        "rule": "The file name is the ownership boundary. A name containing `generated` belongs to the generator and is replaced on merge. Other files are yours to edit, but a merge also replaces those listed in scripts/merge-overwrite.txt, among them the Dockerfiles the generator provides, unless you keep them as described in keepOnMerge. The generated integrity manifest lists the protected files exactly, and SA-GENERATED-001 enforces it.",
        "keepOnMerge": "Replacing these files is the intended default: they stay in step with the generator and nobody has to carry them over. Canonical example projects rely on it, so add no exceptions there; a lasting change to them belongs in the generator templates. Only in an application project where you deliberately changed a listed file, before the next merge make scripts/merge_file.sh exit with code 10 for each listed file you changed, for example `case \"$1\" in Dockerfile.python) exit 10 ;; esac` before its final exit. That script is yours and is never overwritten. Editing merge-overwrite.txt does not help: a merge uses the incoming list. Run `make merge-check ARCHIVE=...` first: OVR marks a file that would be replaced. The root Makefile and files you add under a new name are not touched.",
        "yours": [
            "the root Makefile, which the generator emits containing only an include of its own makefile",
            "the service file in the generated app package, holding the phase hooks",
            "the non-generated Compose files",
            "the Dockerfiles without `generated` in the name, and any you add",
            "the service configuration shape and the environment values file",
            "any further file you add that is not named generated",
            "the go.mod of a Go service or module, once it exists",
            "AGENTS.md and CLAUDE.md in the project root: the working rules for coding agents, with the checks that must run before work is finished",
        ],
        "generated": [
            "the generated makefiles, including the per-language and dependency-proxy fragments",
            "the generated Compose files",
            "the generated sources, configuration types, scripts and the architecture checker",
        ],
        "goModules": "A merge keeps an existing go.mod and does not add what the changed model needs. When an existing Go service starts using another contract module or transport, add the missing `require` lines to its go.mod before the first build. The new module has the project version already used there for the other local modules; take the versions of its libraries, such as gRPC, from the go.mod of the new module. go.work is replaced by the merge and already points to the local modules. In Python, TypeScript and Rust the merge replaces the dependency manifests of services.",
        "howToCheck": "Read the integrity manifest rather than guessing: a path listed there is generator-owned, and editing it is reported as a violation instead of surviving the next merge.",
    },
    "makeSurface": {
        "rule": "Project-specific work is added to the root Makefile, not to a new script stack. The generated makefile is included from it and exposes its extension points as variables.",
        "variables": "The generated makefile declares per-language target lists, among them the build, test, lint, fmt, gen, clean, tools, docker build, docker dev build and integration target lists, and defines its other settings with conditional assignment.",
        "pattern": "To replace a target list, assign it with the make `override` directive before including the generated makefile, for example `override LANG_TEST_TARGETS := golang-test database-test`, then add your own targets after the include. Without `override` the generated makefile resets the list, and an assignment after the include comes too late. The value replaces the list of every language, so name everything that must still run.",
        "bundleHook": "The bundle build additionally includes an optional project makefile fragment from the bundle directory, if present.",
        "discovery": "Run `make help` before running a command by hand or adding a target. The root and every service directory have their own list: the root targets work on all services, and `make -C <service> help` shows the targets of one. Most of the root targets are the same in every language, so the one you need most likely exists.",
    },
    "ports": {
        "rule": "Every service of a project needs its own HTTP and gRPC port: set both in HttpServer and GrpcServer. The defaults, 8080 and 9200, are the same for every service. validate_project reports a shared port as the warning SA_SERVICE_PORT_SHARED.",
        "hostPorts": "If a port is taken on the developer's machine, change only the published port, in .env in the project root: <SERVICE>_HOST_HTTP_PORT and <SERVICE>_HOST_GRPC_PORT, with the service name in upper snake case, PROMETHEUS_PORT (9090) and GRAFANA_PORT (3000). The ports inside the containers and the model stay as they are.",
        "listenPorts": "grpcPort and httpPort in <service>/config/overrides.yaml are the ports the service itself listens on. Changing them does not free a published port, and Compose would still send traffic to the old container port. For a service run without Docker, change them there or with <SERVICE>_HTTP_PORT and <SERVICE>_GRPC_PORT. To change a service's port for good, change the model and set the same value in overrides.yaml, because a merge keeps that file.",
        "precedence": "make includes .env, so a value there wins over the environment and over `?=` in a Makefile. Set these ports in .env, not in the Makefile.",
        "local": "Git ignores .env. Another machine starts with the default ports.",
    },
    "containers": {
        "rule": "Build, test, lint, format, generate code and run the project in Docker, through make. The developer's machine needs only make, Docker and git: do not install compilers, language packages, CLI tools or databases on it, and do not call pytest, go test, tsc, npm, cargo or cmake there directly.",
        "steps": [
            "Before running anything by hand, run `make help` in the project root, or `make -C <service> help` for one service, and use the existing target if it runs in Docker.",
            "The generated `make test`, `make lint` and `make lint-fix` run in Docker for every language, in the root and in each service. test and lint use a copy of the sources; lint-fix writes the corrected files back to the project. Unit tests run while the image is built, so the output shows CACHED if nothing changed since the last successful run.",
            "Check where any other target runs: read its recipe. `[host]` in the help text means the developer's machine, as in test-host and lint-host, and targets without a mark can use it too, including gen and tools.",
            "If the target is missing or runs on the host, add a Docker target to the root Makefile and put it in the matching target list, as in the example. The standard command, and run_verification with it, then uses the container.",
            "If a tool, system package or library is missing, add it to the Dockerfile of the image and rebuild the image. Never install it on the host, and do not install it by hand in a running container: that is lost.",
            "The merge formats new and updated generated sources of every language in Docker; it needs a running Docker and never touches existing application files. Format the code you write yourself with the formatter from the project's image before a format check.",
            "The generated `make test` has no access to other containers. A test that needs a database, broker or another service is an integration test: mark it as spec/rules.md says, so that `make test` leaves it out, and add a target as in the example. The target starts the service with Compose, runs the marked tests in a container on its network and removes what it started. Attach it to the standard command after the include: `integration-test: database-test`.",
            "An integration test fails when its service is missing; it never skips itself. Run the tests through scripts/no-skipped-tests.generated.sh, which fails when a test was skipped or none ran. In a project without integration tests `make integration-test` says that nothing was tested.",
        ],
        "image": "Reuse the development image that `make docker-build-dev` builds if it has what you need. Otherwise add a separate Dockerfile such as Dockerfile.test: a merge does not touch it, while a changed project Dockerfile must be kept through ownership.keepOnMerge. Pin versions, and keep downloaded packages and build caches in named volumes so that repeated runs are fast.",
        "example": "include make.generated.mk\n\n.PHONY: database-test\ndatabase-test: ## [Docker] Run the tests that need PostgreSQL\n\tdocker build -f Dockerfile.test -t myproject-test .\n\tdocker compose up -d --wait orders-db\n\tdocker run --rm --network myproject_default myproject-test bash scripts/no-skipped-tests.generated.sh go test -v -tags=integration ./...\n\nintegration-test: database-test",
        "exceptions": "`make architecture-check` already runs in Docker. Sign-in, git and merging a generated archive stay on the host. If something can only run on the host, say why and ask before installing anything.",
    },
    "kubernetesEnvironment": {
        "rule": "Everything the project needs to run must exist in Kubernetes as well as in Compose. Add databases, brokers, caches and similar stateful services to Kubernetes through their operators: install the operator, then describe the instance with its custom resource.",
        "why": "The operator creates, upgrades and recovers the instance and its credentials. Do not write your own StatefulSet for such a service. If it has no maintained operator, use its official Helm chart and say so.",
        "generatorProvides": "Check kubernetes/README.generated.md and scripts/kubernetes.generated.sh first: the infrastructure of modeled connectors is already installed, among it the RabbitMQ and Redis operators when the model uses them, and the Vault Secrets Operator.",
        "steps": [
            "Install the operator with Helm at a pinned chart version, in its own namespace, and wait until it is ready.",
            "Keep the custom resources in new files under kubernetes/, without `generated` in the name, and wait for their Ready condition.",
            "Give services the credentials through a Secret and the chart's `secretEnvFrom`. Put addresses and other plain settings in <service>/helm/values.yaml.",
            "Install all of it from a target in the root Makefile and make it a prerequisite of kubernetes-up and kubernetes-deploy, so that the standard commands create the whole environment.",
            "Run helm and kubectl from the project's containers, as in the example. Do not install them on the developer's machine or use the kubectl context found there.",
        ],
        "example": ".PHONY: kubernetes-env\nkubernetes-env: ## Install the PostgreSQL operator and the project database\n\tbash scripts/kubernetes.generated.sh infra-up\n\tdocker compose -f docker-compose.kubernetes.yml --profile tools run --rm --no-deps helm upgrade --install cnpg cloudnative-pg --repo https://cloudnative-pg.github.io/charts --version PINNED_VERSION --namespace cnpg-system --create-namespace --wait\n\tdocker compose -f docker-compose.kubernetes.yml exec -T kubernetes kubectl -n PROJECT_NAMESPACE apply -f - < kubernetes/orders-db.yaml\n\tdocker compose -f docker-compose.kubernetes.yml exec -T kubernetes kubectl -n PROJECT_NAMESPACE wait --for=condition=Ready cluster/orders-db --timeout=5m\n\nkubernetes-up kubernetes-deploy: kubernetes-env",
        "verify": "A change of services, configuration, images or environment is finished only after both deployments were tested: Compose, and Kubernetes with `make kubernetes-up`, which also verifies the result; `make kubernetes-test` repeats the check on a running cluster. Success in one proves nothing for the other. If one was not run, say so instead of calling the work done. `make kubernetes-down` stops the local cluster and keeps its data.",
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
