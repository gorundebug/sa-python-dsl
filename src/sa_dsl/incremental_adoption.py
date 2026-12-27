from __future__ import annotations

from typing import Any, Mapping


# The mechanism and its constraints are taken from the SubStream contract in
# sa_dsl.validation, servicegen/docs/substreams.md, servicelib/docs/substreams.md
# and the generated service bootstrap. Step order and the anti-patterns are
# review guidance.
INCREMENTAL_ADOPTION: Mapping[str, Any] = {
    "purpose": "Move an existing application onto the framework one business process at a time, instead of rewriting a service before anything runs.",
    "premise": [
        "A SubStream is the only graph entry with no transport. Every Input requires a connector endpoint, so an Input hands the protocol to the framework; a SubStream is rejected if given an endpoint at all.",
        "Every declared SubStream receives a typed accessor whether or not the calling code is represented in the graph. The part of the application that has not been ported never has to appear in the model.",
        "The handle is an ordinary typed interface held as a field, so the calling code depends on an interface rather than on the framework, and can be constructed and tested without a graph.",
        "A fully synchronous body runs inline before the call waits: no task is spawned and no pool is chosen. A ported call therefore behaves like the function call it replaces.",
    ],
    "twoDoors": {
        "SubStream": {
            "shape": "The existing code calls in and receives typed results.",
            "useFor": "Porting a function or a business process that the old code invokes and whose result it consumes.",
            "cost": "None in the model: the boundary is internal and stays internal.",
        },
        "CustomInput": {
            "shape": "The existing code pushes values into the graph through an application-implemented endpoint. There is no return path to the caller.",
            "useFor": "Porting an event source whose loop still belongs to the old code.",
            "cost": "A Custom connector records no protocol, address or topic. Use it only when no standard connector expresses the source: servicegen://semantics/connector-selection.",
        },
        "rule": "Choose the door by whether the old code needs a result back, not by which is easier to wire.",
    },
    "order": [
        "Adopt the generated service bootstrap for the service being ported, and keep the existing business code in its own modules that the service depends on.",
        "Model one business process as a pipeline whose entry is a SubStream, with its result producer connected back to that entry.",
        "Wire the typed accessor into the existing code through a custom maker, and give that call site an explicit deadline and completion condition.",
        "Delete the old implementation of that process once the ported path is verified, so there is one implementation rather than two.",
        "Repeat per process. Replace a SubStream entry with an Input only when the process genuinely gains an external caller.",
    ],
    "wiring": {
        "pattern": "A maker captures the generated accessor during construction and passes it into ordinary application code as a narrow typed dependency. The accessor may be captured at construction time but invoked only after the graph is bound.",
        "callSite": "The receiving type is ordinary application code: a struct or class holding the handle as a field, with no graph imports beyond the callable interface and its collector adapter.",
        "accessorsPerRuntime": "servicegen://semantics/substreams and the SubStream documentation of the selected runtime name the generated accessor and its invocation for each language.",
        "hostProcess": "The generated bootstrap is thin: in Go it is a main that calls the service Start function with a context, an optional dependency object, a done channel and the configuration paths, so an existing program can own its own entry point and start the service from it. That dependency object carries observability engines and a delay pool only; arbitrary host objects do not pass through it, which is why the code that calls into the graph is constructed by a maker rather than by the old entry point.",
        "inversion": "Adoption inverts control at the call site, not in the whole program. The old entry point may remain; the object that calls into the graph moves to the framework's construction side.",
    },
    "constraints": [
        "Service-local only. A SubStream body stays in its service and may not enter another SubStream, so one service boundary is ported at a time.",
        "Completion is never inferred. The collector decides when enough results have arrived; a branch returning is not completion. A ported function that returns one value completes on its first result.",
        "With no completing result the call waits until its context is cancelled. Every ported call site needs a deadline, otherwise a modelling mistake appears as a hang instead of an error.",
        "A caller occupying every worker its SubStream needs can deadlock. Check the link and pool configuration of the ported path against the caller's own concurrency.",
        "Adoption grants no durability. Calling a Temporal Sink from an ordinary local SubStream does not make that invocation durable across a caller restart.",
        "The body may not reply directly to a transport Input, including through error branches and Split outputs. The caller keeps its own transport response, which is what allows the old entry point to stay in place.",
    ],
    "antiPatterns": [
        "Declaring an HTTP or gRPC endpoint so that code in the same service can call the graph. That publishes an internal boundary, adds a protocol hop and a listener, and is what a SubStream exists to avoid.",
        "Porting a process and leaving the old implementation in place behind a flag, so two implementations drift.",
        "Modelling the old caller as graph nodes only to make the call visible. The accessor exists without it.",
        "Starting with the widest process in the service. Start with one whose inputs and result are already explicit.",
        "Reaching for a Custom connector to push values in when the source already has a standard connector.",
    ],
    "reviewQuestions": [
        "Does any endpoint exist only so that code in the same service can invoke the graph?",
        "Does every ported call site carry a deadline and an explicit completion condition?",
        "Has the old implementation of each ported process been removed?",
        "Does any SubStream body try to answer a transport request instead of returning through its entry?",
        "Is the ported path's concurrency compatible with a caller that waits for it?",
    ],
    "relatedResources": [
        "servicegen://semantics/node-selection",
        "servicegen://semantics/connector-selection",
        "servicegen://semantics/substreams",
        "servicegen://semantics/boundaries",
        "servicegen://semantics/call-semantics",
        "servicegen://authoring/implementation-guidelines",
        "servicegen://authoring/business-modeling",
    ],
    "verification": {
        "enforced": [
            "A SubStream has no endpoint and no function, exactly one body consumer, and a result source that is reachable from its body and belongs to the same service.",
            "A body that leaves its service, enters another SubStream or Transaction, or answers a transport Input is a diagnostic.",
        ],
        "notEnforced": [
            "Deadlines, completion conditions and the deadlock hazard at a ported call site.",
            "Whether the old implementation was removed, and whether an endpoint was published for what should be an internal call.",
        ],
    },
}
