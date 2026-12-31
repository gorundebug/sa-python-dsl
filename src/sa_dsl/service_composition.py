from __future__ import annotations

from typing import Any, Mapping


# Phases, hook names and the configuration access paths are read from the
# generated service bootstrap and the language packs. The ordering invariant is
# pinned by generated tests in each pack. Anti-patterns are review guidance.
SERVICE_COMPOSITION: Mapping[str, Any] = {
    "purpose": "Place initialization in the phase that owns it, pass each stage only the capabilities it needs, and read configuration where it is handed to you.",
    "phases": {
        "note": "The generated bootstrap builds the runtime in a fixed order. Two of its steps are yours. Initialization placed in the wrong step either runs before its infrastructure exists or after the graph has been built.",
        "order": [
            "1. generated maker defaults are registered",
            "2. YOURS: custom makers init — override makers here, before connectors, clients and functions exist",
            "3. connectors are created",
            "4. the HTTP mux maker runs, if overridden",
            "5. clients are created",
            "6. function makers run — each receives its own config, environment and dependencies",
            "7. YOURS: custom functions init — cross-cutting setup over already wired functions",
            "8. the graph is built: streams init, build, endpoints init, finish",
            "9. YOURS: start — after the pipeline exists",
            "10. the service app and its servers start",
        ],
        "invariant": "custom makers init runs before every function maker, and custom functions init runs after all of them. Each language pack generates a test asserting that order.",
        "hookNames": {
            "GoLang": "customMakersInit, customFunctionsInit, start, stop",
            "Python": "custom_makers_init, custom_functions_init, on_start, on_stop",
            "TypeScript": "customMakersInit, customFunctionsInit, onStart, onStop",
            "Rust": "custom_makers_init, custom_functions_init",
            "CppUserver": "customMakersInit, customFunctionsInit, serviceStarted, serviceStopping",
            "CppCoro": "customMakersInit, customFunctionsInit, serviceStarted, serviceStopping",
        },
        "whereTheyLive": "The user-owned service file in the generated app package, next to the generated files. It is the only file there that the integrity manifest does not protect, which is how you can tell it is yours.",
    },
    "hooks": {
        "customMakersInit": {
            "belongs": "Replacing a generated maker with your own closure, selecting the effective implementation of a configured behavior, and service-owned resources that every later phase needs.",
            "doesNot": "Anything that reads a connector, a client or a wired function: none of them exist yet.",
        },
        "customFunctionsInit": {
            "belongs": "Setup that needs the fully wired functions, such as handing one function a reference another function owns.",
            "doesNot": "Constructing what a function maker should have constructed. A dependency a stage needs belongs in that stage's maker.",
        },
        "start": {
            "belongs": "Work that needs a built pipeline, and starting owned background activity.",
            "doesNot": "Building business instances. By this point every maker has already run.",
        },
        "stop": {
            "belongs": "Releasing what start acquired, and joining what it launched.",
            "doesNot": "Reporting release that was requested but not observed.",
        },
        "serviceDependencies": {
            "belongs": "The metrics, logs, tracing and delay-pool engines. The generated file already switches them on the configured environment value.",
            "doesNot": "Application objects. It is not a place to pass business dependencies into the service.",
        },
    },
    "dependencies": {
        "contract": "Every generated business function owns an initially empty, user-editable dependencies type, supplied as the final argument of its own maker. The generated default wrapper passes nothing. Your override closure in custom makers init forwards the received context, config and environment to the same maker and supplies populated dependencies.",
        "narrow": "A stage receives the interfaces or restricted capabilities it needs, declared next to its maker. A service may own shared state and initialize it; it must not inject a service scope or a locator into every function.",
        "forwarding": "Forward the context and the environment the maker callback received, unchanged. Substituting either one is not a simplification: the environment carries this node's identity, see configuration below.",
        "validation": "Required dependencies are validated at maker initialization and fail there with a clear error. A stage needing none accepts an empty value.",
        "guidelinesResource": "servicegen://authoring/implementation-guidelines",
        "handlersResource": "servicegen://authoring/endpoint-handlers",
    },
    "streamWiring": {
        "question": "How does one stage call another modeled pipeline?",
        "answer": "Declare it in the model with caller.calls(entry), then pass the typed accessor of the SubStream into the maker as an ordinary dependency field. The maker closure captures the accessor during construction; the receiving type holds it as a field and invokes it later, after the graph is bound.",
        "shape": "The field's type is the callable SubStream of its argument and result types. Name the field after the modeled SubStream, not after the graph or the recovery it participates in.",
        "registration": "In the same maker, register the call on the environment the maker received: RegisterSubStreamCall in Go, registerSubStreamCall in TypeScript and C++, register_substream_call in Python and Rust. Its only argument is the accessor; the caller is the stream this maker serves. The status graph of the running service then shows the call, and startup fails on a duplicate registration, on a SubStream that is not in the graph and on a cycle of registered calls. Register only in the maker, never in a message handler. Registration neither makes the call nor is compared with the model.",
        "transaction": "A Transaction is called the same way: calls(tx), a dependency field and the same registration method. Its collector returns a decision instead of a boolean, see transactions in servicegen://semantics/query.",
        "severalStreams": "A stage that coordinates several pipelines takes several such fields. That is the supported way to connect streams through dependency injection. When a Go stage only gathers their results for one message, use a CallGroup node: it makes and registers the calls, without fields in the maker; see servicegen://patterns/call-group. A caller that is not in the graph uses the same accessor without a declaration.",
        "adoptionResource": "servicegen://semantics/incremental-adoption",
    },
    "configuration": {
        "threeCases": {
            "atWiring": "The generated wiring hands each maker a statically selected named config field for its own node. Read the stage's settings from it and from its typed properties reader. Never resolve a maker's configuration by name or id at this point.",
            "atReload": "Inside a config listener, verify and apply receive the whole new runtime snapshot, a different object from the configuration the maker received. Locate your own node in it by the id you captured in the maker at construction. This by-id lookup is the intended mechanism, not a violation, and it is the right one: a name is a display label an author may change for readability without touching the node, and a lookup by a renamed name returns nothing rather than an error, because the accessors are plain map reads.",
            "idLifetime": "The id of a node, endpoint or connector is computed during code generation from traversal order and is not stored in the canonical YAML. It is valid for one run of one generated topology: inserting a node earlier in a pipeline renumbers everything after it. Capturing it in the maker is correct precisely because it does not outlive the process, since the generated configuration type is rebuilt with the binary. Never persist it, carry it in a message, hand it to another service or write it into configuration by hand. Lasting identity is the object's key in the model, not its id.",
            "never": "A business function must not search the runtime configuration for its own node while handling a message. Its settings arrived through its maker; searching for them again by name is the failure this distinction exists to prevent.",
        },
        "twoPhase": "A listener registers a pure verification phase and an infallible apply phase. Verify creates nothing and retains nothing. Apply repeats the same deterministic parsing, publishes one immutable settings value atomically, and treats an unexpected parsing failure as a contract violation rather than returning quietly. Readers load that value once per coherent operation.",
        "makerEnvironment": {
            "why": "The register-listener call carries only the listener, so nothing in it says which node registered. The generated wiring therefore wraps the environment with this node's identity: kind, name, id and the configuration generation at construction time.",
            "effect": "That identity labels the listener's metrics and log fields and indexes several listeners of one node. It does not expose runtime configuration to business code.",
            "sameConfigTwice": "This is why the generated call passes the same config field twice: once as the maker's own typed configuration, once to stamp the identity onto the environment. Both are the same statically selected field. It is not duplication to simplify away.",
            "names": {
                "GoLang": "runtime.StreamMakerEnvironment / runtime.EndpointMakerEnvironment",
                "Python": "config_listener_environment(environment, kind, config, generation)",
                "TypeScript": "configListenerEnvironment(environment, { kind, id, name, initialGeneration })",
                "Rust": "environment.config_listener_environment(kind, id, name)",
                "CppUserver": "environment.configListenerEnvironment(kind, id, name)",
                "CppCoro": "environment.configListenerEnvironment(kind, id, name)",
            },
            "registrationWindow": "Registration is valid during construction only.",
        },
        "layers": {
            "order": [
                "the generated defaults baked from the model, returned by the generated config maker",
                "the generated configuration shape",
                "the environment's values file",
                "the environment layer applied last",
            ],
            "merge": "A deep merge: maps are merged and scalars are replaced, so any leaf of a lower layer is overridden by a higher one without touching the model.",
            "reload": "The same layers are re-decoded on reload, with a watcher on the override directory. A value changed there takes effect without a restart, let alone a regeneration.",
        },
        "whereToChange": {
            "rule": "Change an operational value in the override layer. Regenerate only when the shape does not exist yet, or when the shipped default would be wrong in every environment.",
            "overrideLayer": "A limit, a timeout, a retry count, a capacity, an interval — anything whose right value depends on the environment or on operational experience. The placeholder already exists; only the value changes.",
            "modelDefault": "A new setting, endpoint or node, because there is no placeholder to override yet; or a default that is a defect for every consumer of this model, which is a design decision rather than an operational one.",
            "cost": "Changing a default by regeneration instead touches generator-owned files and so requires the merge preview, the merge validation and the architecture check; it can carry unrelated generator changes along; it bakes one environment's number into the artifact every environment shares; and it gives up the live reload the override layer has.",
            "tests": "A test that asserts on the generated config maker alone asserts the bottom layer. Assert on the effective configuration loaded through the ordinary overlays instead.",
        },
        "whereASettingLives": {
            "typedField": "A typed configuration field, when the SDK declares one for this setting. Always the first choice; it is named, documented and validated.",
            "arbitraryKey": "Otherwise an arbitrary key in the configuration of that same object. Write it in the override layer and read it through that object's typed properties reader. This requires no change to the model, the schema or the generated code: arbitrary keys are preserved with their exact case through load, override and snapshots.",
            "wherePreciselyForANode": "A node is addressed by its lower-camel name under a top-level streams mapping of the service configuration, not under services. The generated configuration declares the field, so the path already exists for every node: streams: -> <nodeName>: -> <yourKey>: <value>. Not knowing this path is the usual reason a setting gets invented somewhere else instead.",
            "otherCategories": "The same holds for project/service, endpoint, connector, link, pool, module and type configuration; each exposes its own properties reader. A setting belongs to whichever of them owns the behaviour it changes, which is often not a node.",
            "nothingElse": "A package-level constant standing in for a tunable, an environment variable read from business code, a literal where a value belongs, and a field carried by Dependencies are not settings; they are invented settings. The last of these is SA-CONFIG-003.",
            "derivedDefaults": "A service-level default may legitimately be projected onto a node at startup: application code reads its own configuration section and, only when the node does not already carry the key, assigns a property holder containing it. The guard is what makes it legitimate - an explicit per-node key keeps priority - and the shape expresses 'one default for the service, overridable per node', which the configuration schema has no other way to say.",
            "derivedDefaultsMustFollowReload": "Such a projection is computed once, so it stops following its source. The configuration is re-decoded on reload, the section it was derived from changes, and the node keeps the value computed at startup - a setting that looks reloadable and is not. A projection must therefore be recomputed in a config listener, exactly as any other derived state, or the key must be written under the node in the override layer where it reloads natively. Projecting without a listener is the defect, not projecting as such.",
            "designFact": "A setting that is genuinely a fact about the design, the same in every environment and worth seeing on the diagram, becomes a typed field instead. The Designer renders the model, so a value in configuration does not appear there — which is the intended division, not a shortfall.",
        },
        "howASettingIsRead": {
            "threeOutcomes": "The typed reader distinguishes three results, and all three need a branch: present and valid, present but malformed, absent. In Go that is (value, present, error); in Rust Result<Option<T>, PropertyError>; in Python and TypeScript an optional value with PropertyError on an invalid present value; in both C++ runtimes std::optional<T> likewise.",
            "shape": "size, ok, err := cfg.Properties().Int(\"batchSize\"); a non-nil err fails initialization because the value is present and wrong; !ok applies the documented default because the value is absent.",
            "absenceIsExpected": "Absence at run time is a supported case with its own branch, not a reason to introduce a setting of your own. There is nothing to invent: the reader already separates no value from a bad value.",
            "aReadNeedsASettableSource": "Absence by construction is different and is a defect. The test is not whether the key appears in a configuration layer today, but whether an operator can set it at all: a key that no layer carries and no derived default supplies can only ever take its in-code default, so the setting does not exist as a setting. Check both directions - the keys read in source against the keys any layer or projection can supply - and report each way, since a key that is supplied but never read is the same defect from the other side, usually a misspelling.",
            "defaultIsDocumented": "State the default where it is applied, not only choose it. A default nobody wrote down is indistinguishable from a hardcoded literal.",
            "nestedValues": "Nested objects and arrays are readable, through the object and array accessors, with the same typed operations on elements. A setting is not forced to be flat.",
            "onReload": "Inside a config listener the rejection belongs in the verification phase, which can refuse a candidate. The apply phase has no error return. See twoPhase and SA-CONFIG-002.",
            "reference": "The duration grammar, the numeric rejections and the exact per-language result shapes are in the SDK's docs/typed-properties.md, which is the authority and is present in every runtime.",
        },
        "scalarsVersusCapabilities": "Adjustable scalar settings travel in the node's own configuration and properties. Dependencies carry external capabilities. Do not use dependencies as a second transport for configuration, and do not turn a resource's own immutable limits into independent node knobs.",
    },
    "notInMain": {
        "rule": "The generated entry point is a thin call into the service start function with a context, an optional dependency object, a done channel and the configuration paths. Everything else belongs to a phase hook.",
        "consequence": "Initialization written in the entry point runs outside the phase ladder, so it cannot see the configuration, the environment or the graph that the hooks receive, and it is invisible to the tests that assert hook order.",
        "oneBootstrap": "Keep one bootstrap per modeled service and select modes through configuration and makers. A second long-running command that rebuilds configuration, telemetry and shutdown to activate the same graph is not a mode.",
    },
    "antiPatterns": [
        "Constructing business instances in the entry point instead of a maker.",
        "Constructing them in custom functions init because the maker felt crowded; the stage then has a dependency its maker does not declare.",
        "Eagerly constructing in a configuration phase and returning a cached object from the registered callback.",
        "Deferring mandatory initialization into execution behind a once-only guard.",
        "Injecting the service, or a bag that can reach it, as a stage dependency.",
        "Searching the runtime configuration by name from a business function instead of using the configuration its maker received.",
        "Replacing the received environment or context with a substitute, which silently detaches the node identity the wrapper attached.",
        "Passing a scalar setting through dependencies because reaching the node configuration seemed harder.",
    ],
    "reviewQuestions": [
        "Is every business instance constructed in the maker of the stage that uses it?",
        "Does any stage receive more authority than it needs, or anything that can reach the whole service?",
        "Does every maker closure forward the context and environment it received, unchanged?",
        "Does any business function read configuration by searching for its own node?",
        "Does every config listener keep verification pure and publish one immutable value in apply?",
        "Does the entry point contain anything other than the call into the service start function?",
    ],
    "relatedResources": [
        "servicegen://authoring/implementation-guidelines",
        "servicegen://semantics/project-surface",
        "servicegen://semantics/incremental-adoption",
        "servicegen://semantics/node-selection",
        "servicegen://semantics/connector-selection",
        "servicegen://authoring/change-gates",
        "servicegen://authoring/review-checklist",
    ],
    "verification": {
        "enforced": [
            "Hook order: each language pack generates a test asserting that custom makers init precedes the function makers and custom functions init follows them.",
            "Ownership of the generated files around the user-owned service file, through the integrity manifest and SA-GENERATED-001.",
        ],
        "notEnforced": [
            "Which phase a particular initialization belongs to.",
            "Whether a stage was given more capability than it needs.",
            "Whether a business function searches configuration by name.",
        ],
    },
}
