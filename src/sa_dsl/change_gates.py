from __future__ import annotations

import re
from typing import Any, Mapping


# Gates per subsystem: what to read before a change and what to run after it.
# Commands are the generated project targets; tools are this server's own.
# The gates are guidance; the checks they name are the enforced part.
CHANGE_GATES_SOURCE: Mapping[str, Any] = {
    "purpose": "Know what to read before an action and what to check after it, instead of deciding afterwards what to verify.",
    "howToUse": [
        "Find the row for what you are about to touch. A change that spans rows runs every row's checks.",
        "The before column is not optional reading; it is where the decision is already made for you.",
        "Run the after column before reporting the change, and report what it actually said.",
        "A check that reports review_required or unverified has not passed. Say so rather than counting it as a pass.",
    ],
    "cycle": {
        "note": "Where validation already happens, so a step does not repeat it and does not skip what it does not cover.",
        "order": [
            "inspect_python_authoring finds the files, declarations and insertion sites without executing the model.",
            "add_node, add_endpoint, connect_ports, or preview_python_changes for a batch, return a validated preview: the complete candidate model is validated here, so a preview that returns diagnostics is a model error, not a formatting one.",
            "apply_python_changes commits the previewed edit against its revision.",
            "validate_project confirms the applied model; preview_architecture_diff shows the change as topology rather than as a file diff.",
            "export_project produces the canonical YAML.",
            "preview_generation then apply_generation, or generate_project, produce the target sources.",
            "Then the implementation: the generated contracts are filled in, which is the part nothing above validates.",
            "Then the project's own build, test and architecture-check targets.",
        ],
        "whatIsNotValidated": "Everything after generation. The handler bodies, the maker wiring, the configuration access and the acknowledgement of messages are contracts the model never sees, which is what the steps below are for.",
    },
    "steps": {
        "note": "Keyed by the action just performed. Read first, then run, then confirm. A step that spans several actions runs each one's readings.",
        "added a node": {
            "read": ["servicegen://semantics/node-selection for the type and what it commits you to", "servicegen://authoring/business-modeling if the stage boundary is new"],
            "then": ["validate_project", "preview_architecture_diff", "inspect_business_tasks to see which tasks the change touches"],
            "done": "The node's type carries the failure path, cardinality and completion the stage actually needs, and no existing stage already covers it.",
        },
        "added a connector": {
            "read": ["servicegen://semantics/connector-selection, the granularity rule and the availability matrix", "servicegen://authoring/connector-capabilities for the required parameters", "servicegen://semantics/transports for the profile of a broker"],
            "then": ["validate_project, which reports a connector the selected language pack does not carry", "a comparison against the existing connectors of the same type"],
            "done": "No existing connector of that type carries the same configuration, and the service language carries this connector.",
        },
        "added an endpoint": {
            "read": ["servicegen://authoring/connector-capabilities for the direction and parameters of this connector in this language", "servicegen://authoring/endpoint-handlers for the handler this endpoint will require", "servicegen://semantics/query and its transactions section if the connector is storage"],
            "then": ["validate_project, which reports a rejected direction and a missing required parameter", "preview_architecture_diff"],
            "done": "The endpoint's direction is supported for this language, its required parameters are present, and the handler it implies is understood before it is written.",
        },
        "connected ports": {
            "read": ["servicegen://semantics/node-selection, the consumer rules: only Split and Case may have more than one consumer, Case may feed only When", "servicegen://semantics/call-semantics if the link carries a pool or parallel delivery"],
            "then": ["validate_project, which reports cardinality, type mismatch and an invalid cycle"],
            "done": "The link is a business edge, and any concurrency on it is a property of the link rather than a new node.",
        },
        "implemented a business function": {
            "read": ["servicegen://authoring/implementation-guidelines, functionImplementations and messagesAndMakers", "servicegen://semantics/service-composition for where its dependencies come from"],
            "then": ["the task description, sentence by sentence against the implementation (SA-TASK-006); correct a wrong description in the model", "the existing tests of the function: update or delete the outdated ones", "the service's build and test targets", "the architecture-check target"],
            "done": "The stage's own contract is unchanged, the code does everything the task describes, its tests describe the current behaviour, the body holds no configuration lookup by name, and no external effect appears that the model does not declare.",
        },
        "implemented an endpoint handler": {
            "read": ["servicegen://authoring/endpoint-handlers, in full, before writing anything; requestIdentity explains how a result returns to the waiting request", "the selected runtime's own handler interface, because signatures differ by connector"],
            "then": ["the build and test targets", "a reading of the diff for: state shared between the sequential and the concurrent callbacks, release on the BeginRequest failure path, explicit acknowledgement, and state captured by asynchronous callbacks"],
            "done": "Every rule in the handler resource that applies to this connector has been checked by reading, because none of them is checked by the build.",
        },
        "added or changed a maker": {
            "read": ["servicegen://semantics/service-composition, the phase ladder and which hook owns the initialization", "servicegen://authoring/implementation-guidelines, makerDependencies"],
            "then": ["the build and test targets", "the architecture-check target for the maker rules"],
            "done": "The instance is constructed in the maker of the stage that uses it, the received context and environment are forwarded unchanged, and the stage receives capabilities rather than the service.",
        },
        "changed a configuration value": {
            "read": ["servicegen://semantics/service-composition, the configuration layers and where to change a value"],
            "then": ["for an override: nothing is regenerated, so confirm the effective configuration rather than the generated default", "for a model default: the merge preview, the merge validation and the architecture-check target, because generator-owned files changed"],
            "done": "An operational value was changed in the override layer. A model default was changed only because the shape did not exist, or because the shipped default is wrong for every environment, and that reason is stated.",
        },
        "read configuration from code": {
            "read": ["servicegen://semantics/service-composition, the three configuration cases"],
            "then": ["the build and test targets", "for a listener: an actual reload, confirming that verification is pure, that apply publishes one immutable value, and that a rejected candidate leaves the previous one in place"],
            "done": "Settings arrive through the node's own configuration, a reload listener locates its node by the id captured at construction, and no business function searches configuration by name.",
        },
        "added a callable entry": {
            "read": ["servicegen://semantics/substreams", "servicegen://semantics/incremental-adoption if existing code will call it"],
            "then": ["validate_project, which reports a body leaving its service, entering another entry or answering a transport input"],
            "done": "Every caller declares the call with calls(entry), its Dependencies carry a field named after the entry, and the maker fills it and registers the call; a CallGroup needs neither. Every call site has a deadline and an explicit completion condition, neither of which validation can see.",
        },
        "added a storage query": {
            "read": ["servicegen://semantics/query, including operations, backendLimits and transactions", "servicegen://semantics/connector-selection, the storage direction"],
            "then": ["validate_project", "the build and test targets"],
            "done": "The interaction is one operation of the seven, a transactional unit was not split into several nodes, and the selected runtime's limits for this backend are known.",
        },
        "added a transaction": {
            "read": ["servicegen://semantics/query, the transactions section: rules, decision and limitations of the selected language", "servicegen://patterns/storage-transaction"],
            "then": ["validate_project", "the build and test targets", "a test against a real database: commit, rollback of a business failure, a failed Statement and a conflict"],
            "done": "Every path of the body, error outputs included, reaches the result. The caller declares and registers the call, decides for every kind of result, answers only after the call has returned, and handles a conflict and an unknown outcome on purpose. No action outside the connection is expected to roll back.",
        },
        "added or changed tests": {
            "read": ["the Tests section of spec/rules.md: fast, integration and manual tests and how each language marks them", "the existing tests of the function, before adding a file"],
            "then": ["the test target", "the integration-test target once for a finished group of tasks, when a changed function has integration tests", "the architecture-check target: SA-TEST-002 lists tests and check scripts that no command runs, SA-TEST-003 tests that skip themselves, and SA-TEST-001 asks about the related tests of each changed function"],
            "done": "Every related test matches the current requirement, tests of removed behaviour are gone, and every test file is run by a command or listed in spec/manual-tests.md.",
        },
        "answered a review unit": {
            "read": ["the rule requirement and evidence question in the issued unit; open the cited artifact locations"],
            "then": ["record the answer using answer_review_item or the generated architecture-check --review-answer command; inspect the current queue"],
            "done": "Each citation is an exact fragment at its stated path and line. Return both issued fingerprints. A finding directs the next read to its guidance URI; after correction, answer the fresh unit. A blocked or stale unit remains outstanding."
        },
        "regenerated or merged": {
            "read": ["servicegen://semantics/project-surface, the ownership boundary", "the integrity manifest, before editing any file"],
            "then": ["the merge preview target before the merge", "the merge validation target", "the architecture-check target for generated-file integrity"],
            "done": "The user-owned service file, the root Makefile and the project's own targets still carry their changes.",
        },
        "added a build target or an environment": {
            "read": ["servicegen://semantics/project-surface, the extension points and the single setup path", "the generated help target, before adding anything"],
            "then": ["the build, test and lint targets", "each delivery path the change affects, through its own generated target"],
            "done": "New build, test and lint targets run in Docker, nothing duplicates a generated target, new environment dependencies exist in Compose and in Kubernetes, and environments differ only in their values file.",
        },
    },
    "gates": {
        "model topology": {
            "before": [
                "servicegen://semantics/node-selection for the node type and what the choice commits you to",
                "servicegen://authoring/business-modeling for the stage boundary",
                "inspect_graph for the existing graph, so a stage is not added beside one that already covers it",
            ],
            "after": [
                "validate_project",
                "preview_architecture_diff, to see the change as a topology diff rather than a file diff",
                "export_project once the model is valid",
                "inspect_business_tasks, so the affected tasks are the ones you expected",
            ],
        },
        "connector or endpoint": {
            "before": [
                "servicegen://semantics/connector-selection for the connector, how many to declare and whether Custom is permitted",
                "servicegen://authoring/connector-capabilities for the directions and parameters of the selected language",
                "the existing connectors, to check whether one with the same configuration already exists",
            ],
            "after": [
                "validate_project, which reports an unavailable connector for the language and a rejected direction",
                "preview_architecture_diff",
                "a review of whether the new connector carries configuration that differs from an existing one",
            ],
        },
        "maker or dependencies": {
            "before": [
                "servicegen://semantics/service-composition for the phase ladder and which hook owns the initialization",
                "servicegen://authoring/implementation-guidelines, the maker dependency contract",
                "the stage's existing maker, because the dependency belongs in the maker of the stage that uses it",
            ],
            "after": [
                "the project build and test targets",
                "the architecture check target, for the maker and dependency rules",
                "a reading of the diff for: a forwarded context and environment, a narrow capability rather than a service scope, and construction in the declared phase",
            ],
        },
        "configuration": {
            "before": [
                "servicegen://semantics/service-composition, the three configuration cases: static field at wiring, by-id lookup inside a reload listener, never by name from a business function",
                "the node's own configuration and properties, before adding a dependency to carry a scalar",
            ],
            "after": [
                "the project build and test targets",
                "the architecture check target, for the configuration rules",
                "for a listener: exercise an actual reload, and confirm that verification is pure, that apply publishes one immutable value, and that a rejected candidate leaves the previous value in place",
            ],
        },
        "callable entry": {
            "before": [
                "servicegen://semantics/incremental-adoption if existing code will call into the graph",
                "servicegen://semantics/node-selection, the Input against SubStream decision",
            ],
            "after": [
                "validate_project, which reports a body leaving its service, entering another entry or answering a transport input",
                "a check that every call site has a deadline and a stated completion condition, neither of which validation can see",
            ],
        },
        "business function body": {
            "before": [
                "the stage's own contract in the model, so the body does not quietly widen it",
                "servicegen://authoring/implementation-guidelines for the result, error and cancellation contracts",
            ],
            "after": [
                "the project test target for the owning service",
                "the architecture check target",
                "a reading of the diff for configuration searched by name, a replaced context, and an external effect that the model does not declare",
            ],
        },
        "build or delivery": {
            "before": [
                "servicegen://semantics/project-surface for the ownership boundary and the extension points",
                "the help target, before adding a target or a script",
                "the integrity manifest, before editing any file",
            ],
            "after": [
                "the build, test and lint targets",
                "the Compose and Kubernetes paths the change affects, each through its own generated target",
                "a confirmation that ordinary, local and acceptance runs still share one build implementation",
            ],
        },
        "environment or acceptance fixture": {
            "before": [
                "servicegen://semantics/project-surface, the single setup path rule",
                "the existing values file, because an environment differs in values and not in paths",
            ],
            "after": [
                "the scenario in both delivery targets it claims to cover; success on one is not evidence for the other",
                "a confirmed teardown, including quota release and the absence of fixture-owned work",
                "a record of the actual result, with failures named rather than relabelled",
            ],
        },
        "after regeneration or merge": {
            "before": [
                "the merge preview target, before the merge itself",
                "a list of your own extension points, so their survival can be checked afterwards",
            ],
            "after": [
                "the merge validation target",
                "the architecture check target, for generated-file integrity",
                "a check that the user-owned service file, the root Makefile and the project targets still carry your changes",
            ],
        },
    },
    "alwaysBeforeReporting": [
        "The architecture check target, reading the status of every applicable rule rather than the summary line.",
        "servicegen://authoring/review-checklist as the final sweep.",
        "A statement of what was implemented against what was actually verified, keeping those two separate.",
    ],
    "relatedResources": [
        "servicegen://semantics/service-composition",
        "servicegen://semantics/project-surface",
        "servicegen://semantics/node-selection",
        "servicegen://semantics/connector-selection",
        "servicegen://semantics/incremental-adoption",
        "servicegen://authoring/implementation-guidelines",
        "servicegen://authoring/review-checklist",
        "servicegen://authoring/architecture-rules",
    ],
    "verification": "The named checks are the enforced part; which gate applies to a change, and the readings the gate asks for, are not mechanically verified.",
}


def _slug(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")


# The index is deliberately small: an agent arrives knowing what it just did and
# leaves with one leaf to read, not with the whole document.
STEP_LEAVES: dict[str, Any] = {
    _slug(action): {
        "action": action,
        "indexResource": "servicegen://authoring/change-gates",
        **detail,
    }
    for action, detail in CHANGE_GATES_SOURCE["steps"].items()
    if isinstance(detail, dict)
}

SUBSYSTEM_GATES: Mapping[str, Any] = {
    "purpose": "The coarse view, for planning a change that spans several actions. During the authoring cycle use the per-action leaves of servicegen://authoring/change-gates instead.",
    "gates": CHANGE_GATES_SOURCE["gates"],
    "indexResource": "servicegen://authoring/change-gates",
}

CHANGE_GATES: Mapping[str, Any] = {
    "purpose": CHANGE_GATES_SOURCE["purpose"],
    "howToUse": CHANGE_GATES_SOURCE["howToUse"],
    "cycle": CHANGE_GATES_SOURCE["cycle"],
    "steps": {
        "note": "Find the action you just performed and read only its leaf.",
        **{
            detail["action"]: f"servicegen://authoring/gate-{slug}"
            for slug, detail in STEP_LEAVES.items()
        },
    },
    "subsystems": {
        "note": "For planning a change across several actions.",
        "resource": "servicegen://authoring/change-gates-subsystems",
        "covered": sorted(CHANGE_GATES_SOURCE["gates"]),
    },
    "alwaysBeforeReporting": CHANGE_GATES_SOURCE["alwaysBeforeReporting"],
    "relatedResources": CHANGE_GATES_SOURCE["relatedResources"],
    "verification": CHANGE_GATES_SOURCE["verification"],
}
