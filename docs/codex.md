# Service Architect in Codex

Service Architect uses typed Python as the editable architecture source and YAML as
generated canonical interchange. Codex should edit Python declarations, validate the
object graph, and export YAML only when another product boundary needs it.

## Project contract

Every project root contains `.service-architect/project.yaml`:

```yaml
version: 1

project:
  name: Example

authoring:
  mode: python
  entrypoint: main:project

canonical:
  output: .service-architect/build/processorder.yaml

generation:
  targets:
    - go
```

The entrypoint uses `module.path:attribute` syntax. Discovery validates this declaration
without importing the module. Paths are forward-slash paths relative to the project root;
absolute paths and parent traversal are rejected.

## CLI workflow

Run commands from the Python DSL repository after installing it into the active virtual
environment:

```bash
sa-dsl inspect --project examples/processorder --format json
sa-dsl validate --project examples/processorder --format json
sa-dsl export --project examples/processorder --format json
sa-dsl generate --project examples/processorder --format json
```

`inspect` reads only the manifest. `validate` and `export` execute the declared trusted
Python entrypoint in a separate process with a bounded runtime. `export` atomically writes
the canonical YAML path declared by the manifest.

`generate` validates and serializes the same model, submits an API-key-authorized
asynchronous generation job, polls it, validates the downloaded ZIP, and writes it under
`dist/` by default. Credentials come from a workspace-relative `.env` file:

```dotenv
SERVICE_ARCHITECT_API_KEY=sa_live_<key-id>_<secret>
SERVICE_ARCHITECT_API_URL=https://z06e41vwnl.execute-api.us-east-1.amazonaws.com/prod
```

An existing YAML architecture can be migrated into a modular Python package:

```bash
sa-dsl import architecture.yaml --output processorder --format json
```

The importer creates `.service-architect/project.yaml`, derives generation targets from
the service programming languages, and points the manifest at the generated `main:project`
entrypoint. Validate the imported project and compare its exported canonical YAML with the
original before adopting Python as the source of truth.

## MCP tools

The `sa-dsl-mcp` command starts the local stdio server. It exposes:

| Tool | Side effects | Purpose |
| --- | --- | --- |
| `inspect_project` | Reads the manifest only | Discover project metadata without running Python. |
| `describe_architecture_object` | Reads bundled guidance and DSL signatures only | Discover object purposes, use/avoid criteria, exact factories and relevant patterns. |
| `doctor` | Reads project and compatibility metadata | Diagnose setup without executing authoring Python. |
| `refresh_capabilities` | Calls the public backend and writes compatibility metadata | Cache the exact ServiceGen language and runtime capability revision. |
| `refresh_validation_contract` | Calls the public backend and writes diagnostic metadata | Cache exact conditions and remediation for every public `SG_*` code. |
| `validate_project` | Executes trusted project Python | Return stable model diagnostics. |
| `export_project` | Writes canonical YAML | Produce deterministic interchange for Designer or backend use. |
| `generate_project` | Calls the backend and writes ZIP | Download generated target-language projects. |
| `preview_architecture_diff` | Executes trusted project Python without writing | Compare current topology with the last canonical revision. |
| `preview_generation` | Calls the backend and stores an immutable preview | Report exact ServiceGen merge actions and revisions. |
| `apply_generation` | Applies one immutable preview | Merge only when preview, archive and workspace hashes still match. |
| `inspect_graph` | Reads the exported canonical YAML | Overview of the whole architecture, or one complete service, pipeline, node or connector. |
| `inspect_business_tasks` | Reads generated task files | List tasks compactly; return one (`task`) or all (`detail="full"`) with types and uses. Pass `file` for the task of a source file, its review record and open review questions. |
| `task_context` | Reads the generated graph, its exported authoring correspondence and current task/source files | One task by path, ID, function or source file. Returns the current checklist, graph bindings, pipeline flow, files, related tasks, rule obligations and matching examples. |
| `find_canonical_examples` | Packaged, release-aligned catalogue | Select actual SDK examples by language, operator, connector, feature and optional query operation. Language alone returns available coverage. Returns one example in full and names the others. |
| `next_task` | Runs the generated checker in Docker | Get the one task to work on now, with its description and checklist; begun work comes first. |
| `run_verification` | Runs one allow-listed Make target | Execute `build`, `test`, `lint`, `integration-test`, `merge-validate`, or `architecture-check`. |
| `init_project` | Creates a new project directory | Start an empty architecture project in a workspace that has none. |
| `import_yaml_project` | Creates a new project directory | Migrate canonical YAML into modular typed Python and create its manifest. |
| `designer_view` | Executes trusted project Python and starts a local snapshot view | Inspect the exact exported revision as a read-only graph. |

The server also exposes focused `servicegen://` resources for semantics, authoring,
schemas, examples, patterns, the last exported graph, generated tasks, the local
operation audit, and cached generator capabilities. Above 100,000 characters the
`graph`, `dsl` and `tasks` resources return an overview that says so and names the
`-full` resource with the whole document. Passive workspace resources never
execute project Python and never perform hidden network requests.

Start object selection with `describe_architecture_object(kind="index")` or
`servicegen://authoring/object-index`. Request one object (for example `map`,
`connection`, `substream`, or `http-endpoint`) to obtain a bounded explanation
and signatures reflected from the installed DSL. These guides do not declare
backend support: still consult the cached capability contract for the target.
The authoring expansion plan and working recipe specifications are maintained in
[`mcp/implementation-plan.md`](mcp/implementation-plan.md) and
[`mcp/architecture-patterns.md`](mcp/architecture-patterns.md).

Call `refresh_capabilities` explicitly before choosing adapters or generating against a
new backend deployment. It fetches the unauthenticated `/v1/capabilities` contract and
atomically writes `.service-architect/capabilities.json`. Read the complete cached matrix
at `servicegen://workspace/current/capabilities` or one language at
`servicegen://capabilities/{language}`. `doctor` checks the capability schema and every
manifest generation target, and reports the ServiceGen, API, and matrix revisions. Do not
infer support from a similar adapter name and do not hand-edit the cache.

Call `refresh_validation_contract` after refreshing capabilities or changing the
backend environment. It writes `.service-architect/validation-contract.json`.
The contract is linked to the capability revision; `doctor` reports an error if
the two caches describe different deployments. Read a returned diagnostic's
`validationRuleUri` before changing the model. The rule explains the condition
and remediation, but `evaluation: servicegen` means the agent must still use
`validate_project` rather than reproducing the predicate itself.

`preview_generation` stores the exact generated ZIP under `.service-architect/previews/`
with canonical, archive and workspace hashes and a 15-minute expiry. `apply_generation`
accepts only the returned preview ID and revision. It rejects changed workspaces, modified
archives, expired or replayed previews, and unsafe ZIP paths. File ownership decisions and
hooks come from the generated ServiceGen merge engine's versioned JSON report.

Both tools list overwritten and stale files by path and count routine ones per
directory; `fullReport` names the file with every path, and `detail="full"` returns
them in the answer. `configurationValues` lists settings that the merged
`config/config.yaml` expects and the preserved `config/overrides.yaml` lacks (`missing`)
or has with another value than the model (`different`). The merge never edits that file
and the service uses its values. Before starting the service, add the missing values and
update those you changed in the model; keep values set on purpose for the environment.

`run_verification` and `find_canonical_examples` answer briefly by default, like
`preview_generation`. A verification returns its diagnostics, the rules that are not
settled and the end of the output; `fullReport` names the file with the rest, under
`.service-architect/build/verification/`. An example search returns the best match and
names the others, which `example="<id>"` reads one at a time. Use `detail="full"` only
when the short answer is not enough.

When the workspace has exactly one Service Architect project, `project_path` can be
omitted. With several projects the tools list them and do not choose. Task paths work
with and without the leading `spec/`.

`run_verification` for `architecture-check` returns `review_pending` when the code
passed and only review questions are unanswered. The tasks are not complete until they
are answered.

For `join`, `multi-join`, `delay`, `http-endpoint` and `grpc-endpoint`,
`describe_architecture_object` also returns `runtimeContract`: when the generated
function is called and what its result means. The rules hold for all six runtimes. With
`language` the answer adds what differs in that runtime and an example copied from its
published example project. The contracts name the SDK version they were checked against.
After an SDK release, review them and run `python scripts/sync_runtime_examples.py` (also rebuilds the canonical example catalogue from the six tagged examples and checked-in connector fixtures),
which refuses to run until the version in `runtime_contracts.py` has been changed.

A node without coordinates is placed automatically, left to right along the data flow.
Coordinates written in Python are never changed. `struct_type` without
`definition_format` declares a native language type.

All tools return a `schemaVersion`, operation, status, and diagnostics. Diagnostics contain
a stable code, severity, model path, and message so an agent can repair the owning Python
declaration rather than editing generated YAML. Authoring errors and model diagnostics
add `location` (Python file, line and code) when it is known, and `suggestion`,
`signature` or `available` when the installed DSL can name the repair.

The server must be started with an explicit `--workspace` root. Every tool path is a
forward-slash relative path below that root. Absolute paths, parent traversal, backslash
paths and symlink escapes fail with `SA_WORKSPACE_BOUNDARY_VIOLATION`.

## Read-only Designer

`designer_view` validates and exports the same typed project used by the other tools,
then returns a content-addressed snapshot with its canonical SHA-256 revision. It never
opens a floating working copy and never writes graph edits back to Python.

Hosts with MCP Apps support render `ui://service-architect/designer`. The small HTML
resource loads the pinned frontend bundle from
`https://gorundebug.com/mcp-ui/0.1.10/`; the graph payload arrives in structured tool
output and is not uploaded to that site. The resource receives no filesystem access,
API key, Cognito token, `.env` contents or AWS credentials.

Other clients use the returned `fallbackUrl`. It binds to `127.0.0.1`, contains an
unguessable token, expires after 15 minutes, sends `Cache-Control: no-store`, and stops
with the MCP process. Both presentations are read-only: selection, inspection, pan,
zoom, Fit Graph and renderer switching are available, while Build Mode, connecting,
moving, adding, deleting, saving and generation controls are absent.

For a pinned alternative asset host, set `SERVICE_ARCHITECT_UI_ASSET_BASE` to an HTTPS
URL containing the compatible versioned `designer.js` and `designer.css` bundle.

## Codex plugin

The plugin is under `plugins/service-architect`. Its MCP configuration uses `uvx` to run
`sa-dsl-mcp` from an immutable commit of the public `gorundebug/sa-python-dsl` repository, so it does
not depend on a cloned repository, activated virtual environment, or absolute local path.
Its skills teach Codex the authoring, validation, export, and generation boundaries.

Install [uv](https://docs.astral.sh/uv/getting-started/installation/), then register the
public GitHub marketplace and install the plugin:

```bash
codex plugin marketplace add gorundebug/sa-python-dsl
codex plugin add service-architect@service-architect
```

On macOS, if `codex` is not on your shell's `PATH`, use the CLI bundled with
ChatGPT:

```bash
CODEX="/Applications/ChatGPT.app/Contents/Resources/codex-cli/CodexCLI.app/Contents/MacOS/codex"
"$CODEX" plugin marketplace add gorundebug/sa-python-dsl
"$CODEX" plugin add service-architect@service-architect
```

To register a local checkout instead, run this from the `sa-python-dsl` directory:

```bash
"$CODEX" plugin marketplace add "$PWD"
"$CODEX" plugin add service-architect@service-architect
```

Confirm the installation:

```bash
codex plugin marketplace list
codex plugin list
```

The plugin is loaded when a new Codex task starts. `uvx` downloads and caches the Python
package on first MCP startup. After a marketplace release, upgrade the marketplace and
reinstall or update the plugin before testing it in a new task.

The intended loop is:

```text
inspect manifest
      |
      v
edit typed Python
      |
      v
validate object graph
      |
      v
export canonical YAML ----> Designer interchange
      |
      v
generate project ZIP -----> Go / C++ / Python / Rust / TypeScript
      |
      v
preview merge -----------> immutable revisions + file actions
      |
      v
apply exact preview -----> preserved business files + generated updates
```

## Execution boundary

Project discovery never executes Python. Validation and export intentionally do, because a
Python authoring project is executable code. The child-process boundary supplies a timeout,
isolated interpreter mode, filtered environment, captured output, a file-based result
protocol, process-group termination, and Python audit rules that reject socket operations,
subprocess spawning and ctypes loading. This is hardened fault containment, not a complete
OS security sandbox. Only execute projects from a trusted workspace; stronger isolation
should use a container or restricted worker.

## Preview typed Python edits through MCP

The Python DSL remains the editable source of truth. Use the following tools
instead of editing canonical YAML or introducing an independent graph document:

| Tool | Role |
| --- | --- |
| `inspect_python_authoring` | Read sources, declarations, insertion sites and source revisions without executing Python |
| `add_node` | Prepare a validated node-insertion preview using a real Pipeline factory |
| `add_endpoint` | Prepare a validated endpoint-insertion preview on an existing connector |
| `connect_ports` | Preview a data, additional-input or complete error-output connection |
| `preview_python_changes` | Preview a coherent batch of supported edits in one source file |
| `apply_python_changes` | Apply an unexpired preview only if its source inputs are unchanged |

Review `sourceDiff` and `architectureDiff` before applying. The editor preserves
existing source bytes outside its insertions, including factories and comments.
Unsupported insertion sites or expressions produce diagnostics rather than a
whole-project rewrite. The preview and apply paths validate the effective model;
a syntactically valid insertion into an unused factory is not silently accepted
as an architecture change.

Start object discovery at `servicegen://authoring/object-index` or
`describe_architecture_object`. Read `servicegen://patterns/index` for intent-first
recipes, current Python examples and explicit completion/failure contracts.
[Pattern recipe guidance](mcp/pattern-recipes.md) explains what model validation
can and cannot establish.

`refresh_capabilities` and `refresh_validation_contract` accept `base_url` and
`env_file` (default `.env`). URL precedence is an explicit override, then
`SERVICE_ARCHITECT_API_URL` in the process environment, then that setting in the
project's selected env file, then the client's default backend. Match `env_file`
to the file used for generation when a project uses a nondefault configuration.
Only the backend URL is used: these public metadata requests never attach the
project's API key or identity token. Env-file paths read by these tools must stay
inside the Python authoring project. A failed refresh does not replace a valid
cached document. Cached capabilities are not a promise that an unreachable
backend is available; report refresh failures instead of assuming support.

Verification remains restricted to the discovered generated Make targets.
On POSIX, a timed-out verification terminates its process group, including child
compilers and test processes. Output is drained continuously but only a bounded
prefix is retained; truncation is reported. Windows uses process-tree termination
through `taskkill`; platform-specific acceptance must still be run on Windows.

### Generation diagnostics

When ServiceGen rejects generation with structured diagnostics, `generate_project`
and `preview_generation` return the original `SG_*` code, message, source/path,
stage and details instead of flattening the problem into one string. MCP attaches
`validationRuleUri` and, when the matching contract is cached, its remediation
and contract revision. Read that rule before changing the Python model. A network
failure or malformed response without usable backend diagnostics still returns a
local `SA_*` error; it must not be interpreted as a model-validation result.
