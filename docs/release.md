# Plugin 0.1.77 / SDK v0.2.225 release

All six SDKs, the generator, canonical and native examples, conformance,
benchmarks and profiling were published together at v0.2.225 across 22 workspace
repositories. This release adds SDK stream and HTTP/gRPC handler test helpers,
regenerates test scaffolds, and updates MCP task context, validation and
verification reports. The local dependency Git mirror was refreshed.

Designer MR !405 was merged into beta and master. Both websites serve the
updated browser wheel and canonical example at v0.2.225; the embedded graph
assets remain Designer 0.1.50. Claude/Codex 0.1.77 pin MCP runtime
`f5bd82b5a0f93ce4e17a8549923bb740747812ce` and Designer 0.1.50. VS Code 0.1.66
and JetBrains 0.1.74 bundle managed CLI 0.1.54. All five public GitHub release
artifacts were verified by SHA-256. AWS beta and production passed generation,
status, ZIP download and public capability checks with concurrency restored.

Focused verification: 100 DSL tests and 27 VS Code tests passed, the installed
MCP handshake exposed 34 tools and 11 resources, and both IDE bundles matched
the published Designer assets. JetBrains was packaged using the previously
checksum-verified Linux GoLand installation; its unit suite was not repeated.
The full independent conformance was not repeated for v0.2.225; the latest full
acceptance recorded below is v0.2.223.

# Plugin 0.1.76 / SDK v0.2.224 release

All six SDKs, the generator, canonical and native examples, conformance,
benchmarks and profiling were published together at v0.2.224 across 22 workspace
repositories. The release preserves CallGroup termination diagnostics, improves
Rust parallel calls, and reduces duplicated MCP task and graph payloads.
Designer receives the full graph snapshot through UI-only MCP metadata.

Designer 0.1.50 was published through MR !402 and the beta-to-master merge.
Both sites serve the same verified JS and CSS, browser DSL wheel, and canonical
example at v0.2.224. Claude/Codex 0.1.76 pin runtime
`dfba347bf6648f465e375a20c5b1f207bb747195`; VS Code 0.1.65 and JetBrains
0.1.73 bundle Designer 0.1.50 and managed CLI 0.1.53. The public GitHub digests
match all five local release artifacts. Installed MCP handshake: 34 tools and
11 resources. AWS beta and production passed generation, status, ZIP download
and public capabilities using identical immutable images; concurrency restored.

Focused verification: 39 DSL tests and 48 subtests, 12 Python CallGroup tests,
10 TypeScript CallGroup tests, nine Designer unit tests and two Chromium MCP
bridge tests, and 27 VS Code tests passed. JetBrains was packaged using the
previously checksum-verified Linux GoLand installation. No full conformance,
C++/Rust runtime test builds or JetBrains unit suite were repeated for this release.

# Plugin 0.1.75 / SDK v0.2.223 release

All six SDKs, the generator, canonical examples and workspace pins are released
at v0.2.223. The release includes the Go live-graph connector deduplication,
C++ CallGroup configuration and Coro public-path corrections, and the
TypeScript pool deadline fix. The independent conformance harness is also
published at v0.2.223.

Designer MR !399 was merged into beta and master. Both websites serve the
updated browser wheel and canonical example; the embedded graph assets retain
version 0.1.49. Claude/Codex 0.1.75 pin runtime
`52465d084c32a5fa0c83b2dfeec8593c80b9ea0e`. JetBrains 0.1.72 and VS Code 0.1.64
bundle managed CLI 0.1.52. All five public release artifacts were verified by
SHA-256. The MCP handshake passed with 34 tools and 11 resources. JetBrains
was packaged using the previously checksum-verified Linux GoLand installation;
its unit tests were not repeated. AWS beta and production both passed generation,
status, ZIP download and public capability checks.

Full independent conformance passed 29/29 suites using the published v0.2.223
SDKs, generator, examples and harness, with the function-call profile and the
local dependency proxy. The scenarios suite was retried with the userver source
pin from the published native example after a stale hard-coded harness pin
caused a Conan recipe mismatch. The retry exercised all 12 framework/native
implementations. The harness pin correction was committed as `0052fe7`.

# Plugin 0.1.74 / SDK v0.2.222 release

All six SDKs, the generator, canonical examples and workspace pins are released
at v0.2.222. MR !396 targets beta; Designer 0.1.49 is deployed on both domains
with matching JS and CSS digests. The canonical catalogue covers 521 tested
implementation/contract cells and 48 graph-only cells, with 31 unsupported cells.

Claude/Codex 0.1.74 pin runtime `1c124f211b5bcce81cef260978e3e83cb662369e`.
JetBrains 0.1.71 and VS Code 0.1.63 bundle Designer 0.1.49 and managed CLI 0.1.51.
All five release artifacts are public with matching SHA-256 digests. The installed
MCP handshake passed (34 tools, 11 resources). AWS beta and production both passed
generation, status, ZIP download and public capabilities checks. JetBrains was
packaged against the checksum-verified Linux GoLand 2026.3.0.1 distribution;
its unit-test run was omitted after the offline JUnit dependency was unavailable.
The full independent conformance run is a separate post-release goal.

# Plugin 0.1.73 / Designer 0.1.48 release

The new MCP `activity_diagram` tool opens a deterministic SVG activity diagram
of a selected pipeline. Service swimlanes include declared endpoint boundaries;
CASE/WHEN guards, split/join/merge, returns and error paths retain the model's
semantics. The three obsolete SVG viewer presets and files were removed.

Designer MR !393 was merged into beta and master. Both versioned asset URLs
returned HTTP 200; complete hosted-asset downloads timed out on the external network.
Claude/Codex 0.1.73 pin runtime
`37eb54e561583615641c66aa9a6442d02efec3e3`. JetBrains 0.1.70 and VS Code 0.1.62
bundle Designer 0.1.48 and managed CLI 0.1.50. All five public release artifacts
were verified by SHA-256. SDK and generator remain v0.2.221.

16 focused MCP tests, 26 Designer component tests and four Chromium tests passed.
The real VideoProcess `technicalrecording` pipeline was rendered with 20 error
segments in the complete diagram and none in the compact diagram. The installed
MCP handshake exposed 32 tools and 11 resources. Full conformance was not repeated.

# Plugin 0.1.72 / Designer 0.1.47 release

Designer 0.1.47 retains the actual service and pipeline membership when laying
out isolated graph views and avoids applying preview offsets twice when a
filtered layout completes. The VideoProcess `technicalrecording` pipeline was
exported with the full and compact display options. Both exports contain seven
service/pipeline frames with zero unintended overlaps. Seven focused component
and layout tests and four Chromium tests passed.

JetBrains 0.1.69 and VS Code 0.1.61 include the matching Designer assets. The
Codex and Claude 0.1.72 manifests use Designer 0.1.47 and retain the runtime pin
`68e1a2e099f4d398c4616a6d034b20aa75a6e126`. All five release assets are public
with verified SHA-256 digests, and the DSL tag is in the local Git mirror.
Designer MR !390 is merged into beta and master, and both asset URLs returned
HTTP 200. Full hosted-asset downloads timed out on the external network. The
installed MCP handshake passed with 31 tools and 11 resources. SDK and generator
remain v0.2.221, and the managed CLI remains 0.1.49. Full conformance was not repeated.

# Plugin 0.1.71 / SDK v0.2.221 release

CallGroup is supported by all six SDKs. Designer 0.1.46 adds a graph display
settings menu and direct filtered pipeline SVG views. The MCP server adds
`inspect_pipeline` for deterministic, model-based pipeline inspection and
extends `designer_view` with pipeline selection and display options.

All 22 workspace repository tags and DSL v0.1.71 were published and verified in
the local Git mirror. Claude/Codex 0.1.71 pin runtime
`68e1a2e099f4d398c4616a6d034b20aa75a6e126`. JetBrains 0.1.68 and VS Code 0.1.60
bundle managed CLI 0.1.49 and Designer 0.1.46. All five release assets are public
with verified SHA-256 digests. Designer MRs !384 and !387 are merged into beta
and master. Both websites serve identical immutable Designer assets, matching
the IDE plugin packages.

The 13 focused MCP tests and targeted Designer component, unit and Chromium
checks passed. The published MCP handshake exposed 31 tools and 11 resources.
An installed MCP pipeline inspection and filtered SVG request successfully opened
the production SVG viewer. The canonical runtime examples and architecture rules
match the released SDKs. AWS beta and production passed generation, status, ZIP
download and public capabilities checks using the same immutable images. Full
independent conformance was not repeated.

# Plugin 0.1.70 / SDK v0.2.219 release

Task review listing and automatic discovery of the provisioned local dependency
proxy. All six SDKs, the generator, canonical examples and workspace pins are
released at v0.2.219. All 22 workspace repository tags and DSL v0.1.70 were
verified in the local Git mirror. Claude/Codex 0.1.70 pin runtime
`4205cb8e9bea77176c5cf4470f481a925c4c0b70`. JetBrains 0.1.67 and VS Code 0.1.59
bundle managed CLI 0.1.48 and Designer 0.1.44. All five artifacts are public with
verified SHA-256 digests and 82 matching runtime files. Designer MR !381 is
merged into beta and master, and both websites serve the verified browser wheel
and canonical example.

108 focused DSL tests and 15 subtests, 57 analyzer tests and 67 release runner
tests passed. The installed MCP handshake passed (30 tools, 11 resources). AWS
beta and production passed generation, status, ZIP download and public
capabilities checks using identical immutable images. Production publication
resumed successfully after a transient CloudFormation connectivity failure.
Full independent conformance was not repeated for this release.

# Plugin 0.1.69 / SDK v0.2.218 release

Go CallGroup, ordered shutdown and task review improvements. All six SDKs, the
generator, canonical examples and workspace pins are released at v0.2.218.
Claude/Codex 0.1.69 pin runtime `77bcf2f3014064f8748dc1db73ce090355f5c837`.
JetBrains 0.1.66 and VS Code 0.1.58 bundle managed CLI 0.1.47 and Designer
0.1.44. All five artifacts are public with verified SHA-256 digests and 82
matching runtime files. Designer MR !378 is merged into beta and master, and
both websites serve verified assets, browser wheel and canonical example.

108 focused DSL tests and 15 subtests, 56 analyzer tests and 25 Designer tests
passed. Go CallGroup, configuration and shutdown checks passed, including four
real PostgreSQL transaction cases. The installed MCP handshake passed (30 tools,
11 resources). AWS beta and production passed generation, status, ZIP download
and public capabilities checks using identical immutable images. Full independent
conformance was not repeated for this release.

# Plugin 0.1.68 / SDK v0.2.217 release

All six SDKs, the generator, canonical examples and workspace pins are released
at v0.2.217. Claude/Codex 0.1.68 pin runtime
`3c4424d1986d9c93219dcb7073e29ce3d8579b0e`. JetBrains 0.1.65 and VS Code 0.1.57
bundle managed CLI 0.1.46 and Designer 0.1.43. All five artifacts are public
with verified SHA-256 digests and 81 matching runtime files. Designer MR !375
is merged into beta and master, and both websites serve the verified browser
wheel and canonical example. The published immutable Designer assets match
both IDE packages.

89 focused DSL tests and 51 analyzer tests passed. The installed MCP handshake
passed (30 tools, 11 resources). AWS beta and production passed generation,
status, ZIP download and public capabilities checks using identical immutable
images. Full independent conformance was not repeated for this release.

# Plugin 0.1.67 / SDK v0.2.216 release

All six SDKs, the generator, canonical examples and workspace pins are released
at v0.2.216. Claude/Codex 0.1.67 pin runtime
`aeb29f93a82fe4c8f3b5853b9ad80c692372bb21`. JetBrains 0.1.64 and VS Code 0.1.56
bundle managed CLI 0.1.45 and Designer 0.1.43. All five artifacts are public
with verified SHA-256 digests and 81 matching runtime files. Designer MR !369
is merged into beta and master; both websites serve the updated browser wheel
and matching Designer assets.

98 focused DSL tests and 52 subtests passed. The installed MCP handshake
passed (29 tools, 11 resources). AWS beta and production passed generation,
status, ZIP download and public capabilities checks using identical immutable
images. Full independent conformance was not repeated for this release.

# Plugin 0.1.66 / Designer 0.1.43 release

Declared SubStream calls use solid violet links in the Designer. JetBrains
0.1.63 and VS Code 0.1.55 include the same Designer 0.1.43. Claude and Codex
0.1.66 load the published version. The validated runtime pin and managed CLI
0.1.44 remain compatible with SDK v0.2.215. All five artifacts are public with
matching SHA-256 digests and 81 matching runtime files. Designer MR !363 is
merged into beta and master; both websites serve byte-identical assets.

# Plugin 0.1.65 / SDK v0.2.215 release

Generated code formatting and client merge improvements across the six SDKs.
The coordinated release completed across 22 repositories. Runtime pin
`4dfe89ff40334149bdb670da7fe0567a88537262`. JetBrains 0.1.62 and VS Code 0.1.54
share managed CLI 0.1.44 and embedded Designer 0.1.42. All five artifacts are
public with matching SHA-256 digests and 81 matching runtime files. Designer MR
!354 is merged into beta and master. Both sites serve verified immutable assets
and the updated browser wheel.

113 focused DSL tests and installed MCP handshake (29 tools, 11 resources)
passed. AWS beta and production passed generation, status, ZIP download and
public capabilities checks using identical immutable images. The existing nested
model_go unknown-revision messages from mixed-example go mod tidy -e remain.

Full independent conformance passed 29/29 suites using v0.2.215 SDK and generator
checkouts and harness `4c407ba7d38202dac92bb912cae8663021ddbf35`. The TypeScript interoperability fixture
uses test-only commit `5eff663a1bd3108752f1d95c21776956a77a3739` to forward
EndRequest errors. All runtime sources remain at the released revision.
Kubernetes passed for all six runtimes after recovering the exact Helm 4.2.3
image from the dependency proxy and retrying with temporary anonymous Docker
configuration.

# Plugin 0.1.64 / SDK v0.2.214 release

PostgreSQL Transaction and Statement support for all six SDKs, code generation,
typed Python model, Designer and MCP guidance. The coordinated release completed
across 22 repositories. Runtime pin `8d392b3f33925a5688cf12166037834ed5571b3f`. JetBrains 0.1.61 and VS Code 0.1.53
share managed CLI 0.1.43 and embedded Designer 0.1.42. All five artifacts are
public with matching SHA-256 digests and 81 matching runtime files. Designer MR
!351 is merged into beta and master. Both sites serve verified immutable assets
and the updated browser wheel. The previously pending 0.1.63 release is public.

110 focused DSL tests, 39 focused Designer tests and installed MCP handshake
(29 tools, 11 resources) passed. Heavy checks were not repeated. The existing
nested model_go unknown-revision messages from mixed-example go mod tidy -e
remain. AWS beta and production passed generation, status, ZIP download and
public capabilities checks using identical immutable images.

# Plugin 0.1.62 / SDK v0.2.212 release

Declared SubStream calls across the six SDKs, graph visualization, updated
architecture guidance and Docker check targets. The coordinated release
completed across 22 repositories. Runtime pin `726d66a81bf47557fd10ca9120600340d2401f4f`. JetBrains 0.1.59
and VS Code 0.1.51 share managed CLI 0.1.41 and embedded Designer 0.1.40.
All five artifacts are public with matching SHA-256 digests and 84 matching
runtime files across the wheel and both IDE packages. Designer MR !345 is
merged into beta and master. Both sites serve verified immutable assets and
the updated browser wheel.

96 focused DSL tests, 35 focused Designer tests and installed MCP handshake
(29 tools, 11 resources) passed. Heavy checks were not repeated. The existing
nested model_go unknown-revision messages from mixed-example go mod tidy -e
remain. AWS beta and production passed generation, status, ZIP download and
public capabilities checks using identical immutable images.

# Plugin 0.1.61 release

Updated the MCP gRPC recipe to explain request deadlines and use of generated
clients. Runtime pin `6bb8a7b219fba696f8b268d03d47a5554fd6b4e2`. JetBrains 0.1.58 and VS Code 0.1.50 share
managed CLI 0.1.40 and embedded Designer 0.1.39. All five artifacts are
published with matching SHA-256 digests and 83 matching runtime files.
77 focused tests and pinned MCP handshake (29 tools, 11 resources) passed.
SDK v0.2.211 remains the compatible release.

# Plugin 0.1.60 / SDK v0.2.211 release

Stable graph keys in task indices, generated Go formatting and output
compatibility checks, default gRPC port 9200 and updated project guidance.
The coordinated release completed across 22 repositories. Runtime pin
`a74fb5d601df3add30cacd48ee1749d34e013288`. JetBrains 0.1.57 and VS Code 0.1.49 share managed CLI 0.1.39
and embedded Designer 0.1.39. All five artifacts are public with matching
SHA-256 digests and 83 matching runtime files across the wheel and both
IDE packages. MR !342 is merged into beta and master. Both sites serve the
verified browser wheel and immutable Designer assets.

78 focused DSL tests and installed MCP handshake (29 tools, 11 resources)
passed. Heavy checks were not repeated. The existing nested model_go
unknown-revision messages from mixed-example go mod tidy -e remain.
AWS beta and production passed generation, status, ZIP download and public
capabilities checks using identical immutable images.

# Plugin 0.1.59 / SDK v0.2.210 release

Updated type validation across Designer, generator and Python DSL, Go HTTP
method handling, and generation control-plane behavior. The coordinated release
completed across 22 repositories. Runtime pin `cec61a7daf734a03ad04eb22c6c7525269a8bbdf`. JetBrains 0.1.56 and
VS Code 0.1.48 share managed CLI 0.1.38 and embedded Designer 0.1.39.
All five artifacts are public with matching SHA-256 digests and 83 matching
runtime files across the wheel and both IDE packages. Designer MR !336 and
browser DSL MR !339 are merged into beta and master. Both production sites
serve matching assets and the versioned browser wheel.

71 focused DSL tests and installed MCP handshake (29 tools, 11 resources)
passed. Heavy checks were not repeated. The existing nested model_go
unknown-revision messages from mixed-example go mod tidy -e remain.
AWS beta and production passed generation, status, ZIP download and public
capabilities checks using identical immutable images.

# Plugin 0.1.58 / SDK v0.2.209 release

Request identity now travels with the SDK context, and result callbacks are
bound to their originating messages. The six canonical examples and runtime
contract excerpts are synchronized with v0.2.209. The coordinated release
completed across all 22 repositories. Runtime pin
`c8e85ca696d4402e5520bf3ddd953ebf6657a28f`. JetBrains 0.1.55 and VS Code 0.1.47
share managed CLI 0.1.37 and embedded Designer 0.1.38. All five artifacts are
public, with matching GitHub digests. The wheel and both IDE packages contain
83 identical pinned runtime files. Installed MCP handshake passed (29 tools,
11 resources). Landing MR !329 is merged; browser DSL and canonical YAML
are in MR !332 targeting beta.

**Rust migration:** Before upgrading to v0.2.209, remove `get_stream_id` from
Sink handler implementations. The method is no longer in the trait and the
runtime carries the ID from the context. The canonical Rust example has been
updated accordingly.

Targeted DSL, Go runtime and generator checks passed. Heavy checks were not
repeated. Existing review citations moved or changed in 230 locations after
implementation changes; review acceptance was not repeated for the release.
AWS beta and production passed generation, status, ZIP-download and capabilities
checks using identical immutable images. The existing mixed-example
`go mod tidy -e` unknown-revision messages remain; the coordinated release
script completed successfully.

# Plugin 0.1.57 / SDK v0.2.208 release

Browser sign-in for generation and persisted access credentials, including
MCP sign-in and access verification tools. All 22 coordinated repositories
were published at v0.2.208. Runtime pin
`b8e76b7945a1c2fca83da505f093355d249a4e77`. Designer MR !314 is merged into
beta and master. Both published /device pages, browser DSL wheels and embedded
Designer 0.1.38 assets were verified. JetBrains 0.1.54 and VS Code 0.1.46 share
managed CLI 0.1.36. All five artifacts are public and match their GitHub digests.
The wheel and both IDE packages contain all 76 pinned runtime files. Installed
MCP handshake passed (27 tools, 8 resources). Focused generation access tests
passed, including 42 DSL tests, the key manager and control plane Go packages
and six AWS route tests. Heavy checks were not repeated. The 4,715 literal
canonical review citations resolve, and no new bytecode files were generated.
AWS beta and production use identical v0.2.208 image digests. Both passed the
standard generation smoke and additional device-start/pending/anonymous-lookup
checks after API Gateway propagation. No live user key was issued during smoke
verification. The existing mixed-example `go mod tidy -e` unknown-revision
messages remain; the coordinated release completed.

# Plugin 0.1.56 / SDK v0.2.207 release

Review queue citation persistence and implementation evidence, Go maker
comment checks, and exact parity of the typed canonical model are included.
All 22 coordinated repositories were published at v0.2.207. Runtime pin
`b7026bb402660248a923a37985e1bcce24089396`. Designer MR !308 targets beta and
synchronizes the canonical YAML and browser DSL wheel. Embedded Designer
0.1.38 is unchanged; the published asset hashes match. JetBrains 0.1.53 and
VS Code 0.1.45 share managed CLI 0.1.35. All five artifacts are public and
match their GitHub digests. The wheel and both IDE packages contain all 74
pinned runtime files. Installed MCP handshake passed (24 tools, 8 resources).
All 4,715 literal canonical review citations still resolve. Heavy checks were
not repeated. Generator v0.2.207 passed AWS beta and production generation,
status, ZIP-download and capabilities checks with identical immutable images.
The existing mixed-example `go mod tidy -e` unknown-revision messages remain;
the release script completed. Temporary Python bytecode created during the
release merge was removed from canonical main branches, with the prevention
fix committed to ServiceGen main. Immutable published tags were preserved.

# Plugin 0.1.55 / SDK v0.2.206 release

Refined architecture rules, service composition and change-gate guidance.
All 22 coordinated repositories were published at v0.2.206, with synchronized
canonical example revisions. The DSL runtime pin is
`098b24eaf4c7f442937fd3e573e6def84623a91f`.
Designer 0.1.38 is unchanged; the published beta asset hashes were verified.
JetBrains 0.1.52 and VS Code 0.1.44 share managed CLI 0.1.34.
All five release artifacts are public and their GitHub digests match.
The wheel and both IDE packages contain all 73 pinned runtime files.
Installed MCP handshake passed (21 tools, 8 resources). Heavy checks were not
repeated. The release script completed despite the existing unknown-revision
messages for nested model_go modules during mixed-example go mod tidy -e.

# Plugin 0.1.54 / Designer 0.1.38 release

Coordinated SDK and generator release v0.2.205 completed across all 22
repositories. Canonical example dependency pins and lockfiles were refreshed.
The DSL runtime pin is `958412ed947e49a2537c5dadd82e61ed44967533`.
The release includes expanded architecture rules and MCP guidance, stricter
model and generator validation, and updated connector and node selection guidance.

Designer MR !305 merged into beta. The published 0.1.38 JS and CSS match the
packaged hashes. JetBrains 0.1.51 and VS Code 0.1.43 share managed CLI 0.1.33.
All five artifacts are published and their GitHub digests match. The wheel
and both IDE packages contain all 73 pinned runtime files. The installed MCP
handshake passed (21 tools, 8 resources). Heavy checks were not repeated.

# Plugin 0.1.53 / Designer 0.1.37 release

Process `VisualStyle` replaces the obsolete execution pattern. The 20 optional
styles are preserved by typed authoring, generated runtime configurations and
status graphs. MCP includes the authored-intent selection guidance, including
when to omit a style. SDK release v0.2.204; runtime pin
`1b417de88be3f60938b1394019386d8f2008fe0b`.
Designer MR !298 targets beta. JetBrains 0.1.50 and VS Code 0.1.42 share
Designer 0.1.37 and managed CLI 0.1.32. The pinned MCP handshake passed with
21 tools and 8 resources. Functional acceptance was completed before release;
heavy checks are excluded from release packaging.
All five artifacts have been published and their GitHub digests match.
Designer beta assets match the packaged hashes after MR !298 merged.
The coordinated release completed across all 22 repositories. Generator v0.2.204
passed the beta and production generation smoke tests using identical images.

# Plugin 0.1.52 / Designer 0.1.36 release

Temporary RocksDB and Aerospike JoinStorage, typed storage settings, ordered Split
links and Convert are included in the coordinated SDK release v0.2.203.
Runtime pin `2eed04d07a1827ddfcccefffbc224d0f1fc0bda7`.
Designer MR !289 targets beta. JetBrains 0.1.49 and VS Code 0.1.41 bundle
Designer 0.1.36 and managed CLI 0.1.31. Functional acceptance uses the previous
29 conformance gates; heavy checks are not repeated for packaging.
Both IDE packages are published and their GitHub asset digests match. The
Claude/Codex and DSL artifacts are uploaded as a draft pending Designer beta
deployment. Installed MCP handshake and package parity passed. Generator
v0.2.203 was deployed to AWS beta and promoted to production using identical
image digests. Both generation smoke tests passed.

# Claude/Codex plugin 0.1.51 release

Shared deterministic architecture rules and `spec` task verification guidance.
Runtime pin `7aaacc6b0069e240329743c3f4d42bed5cac910b`.
All 781 Python tests and the pinned MCP handshake (21 tools, 8 resources)
passed. The wheel contains all 66 runtime source and data files.
Designer 0.1.35 combines the refreshed graph with SubStream call results.
Its versioned assets are in MR !286 into beta. Publish the Claude/Codex
archives after those assets become available at the pinned beta URL.

# Claude/Codex plugin 0.1.50 release

Two-phase VerifyConfig/ApplyConfig and typed Properties guidance, including four
missing-only default accessors. Runtime pin:
`e5ea3c744de583ddaccf989dd1e5c2eaa84be88b`.
MCP handshake passed: 21 tools, 8 resources. Plugin/wheel source parity passed.
Designer assets remain 0.1.34; help updates are in MR !277 into beta.

# Claude/Codex plugin 0.1.49 release

Published archives and DSL wheel; downloaded hashes verified.
MCP handshake: 21 tools, 8 resources. Runtime pin:
`b42d52aac1d82c905db882eb811a9527d00665f2`.

Guidance now describes independent node makers, typed configuration arguments,
and service-lifetime config listeners. Designer help is MR !277 into beta;
embedded Designer assets remain 0.1.34.

# Claude/Codex plugin 0.1.48 release

Published both plugin archives and the DSL wheel; downloaded hashes verified.
All 777 Python tests and the pinned MCP handshake passed.

Updated implementation skills and MCP guidance for configuration-driven behavior,
maker lifecycle, inherited contexts and full contract consistency. Both plugins
pin runtime 56a4a94116b81d4929ac74630920dbeb339a8c51.
Designer assets remain 0.1.34; IDE plugins and managed CLI are unchanged.

# Plugin 0.1.47 / VS Code 0.1.39 release

Published JetBrains 0.1.47, VS Code 0.1.39, Claude/Codex 0.1.47 and DSL wheel.
Managed CLI 0.1.29; runtime pin 744522eb726aaa9bc8c634713f9e25c5b1075008.
Typed maker dependency guidance and callable result ownership are included.
All 64 runtime source files match across IDE packages and wheel.
Designer embedded assets remain 0.1.34; homepage wording is in MR !274.
The full cross-language conformance run follows the coordinated workspace release.

# Plugin 0.1.46 / VS Code 0.1.38 release

Published JetBrains 0.1.46, VS Code 0.1.38 and Claude/Codex 0.1.46.
The standalone DSL wheel is included in the shared GitHub release.
Runtime parity verified across all 64 source files in both IDEs and the wheel.
Release the maker-instance-aware SubStream call analyzer in all plugins. Shared Go implementations, aliases, embedded types and generics are attributed to the model function whose maker injects the SubStream. Incomplete injection analysis remains conservative and reports gaps.

Designer 0.1.34 unchanged. Managed CLI 0.1.28. MCP runtime pinned to 97e03eb678702e7ecc5e9478746dda09f4b63bf6. Focused Python and Go tests passed; no heavy regression repeated.

# Designer 0.1.34 plugin release

Published JetBrains 0.1.45, VS Code 0.1.37 and Claude/Codex 0.1.45.
Designer MR !271 is merged; beta and production asset hashes are verified.
Foreign pipeline clearance increases to 24 graph units. Routing first avoids
shared collinear segments and rechecks old merged routes, preserving connections
in constrained corridors. 64 focused tests and two Chromium checks passed.
Managed CLI 0.1.27 and the runtime pin remain unchanged.

# Designer 0.1.33 plugin release

Published JetBrains 0.1.44, VS Code 0.1.36 and Claude/Codex 0.1.44.
Designer MR !268 is merged; beta and production asset hashes are verified.
Drawing and routing share normalized VisNetwork frame lookup. Numeric DataSet
keys now resolve string frame member IDs rather than yielding empty obstacles.
Real DataSet-to-routing regression, 24 focused tests, embedded build and two
Chromium tests passed. Runtime pin and managed CLI 0.1.27 are unchanged.

# Designer 0.1.32 plugin release

Published JetBrains 0.1.43, VS Code 0.1.35 and Claude/Codex 0.1.43.
Designer MR !265 is merged; beta and production asset hashes are verified.
VisNetwork no longer paints or hit-tests rejected cached routes. SVG shares the
same rule; native line suppression and routing rejection remain distinct.
Routes restore after successful rerouting. Reuses 24 focused tests and the
embedded build; no heavy regression repeated.
Managed CLI 0.1.27 and runtime pin `8ab58165ac69d90e686c5ea5fc15d2aad78cf3f9`
are unchanged. IDE Docker builds use clean DSL commit
`deaebf8cf2f9b36248d3ee2f7944cbe52d41952e`.

# Designer 0.1.31 plugin release

Published JetBrains 0.1.42, VS Code 0.1.34 and Claude/Codex 0.1.42.
Designer MR !262 is merged; beta and production assets match the packages byte-for-byte.
External and possible-call routes avoid foreign pipeline frames, including
empty interiors and nested component headers. Cached routes are revalidated.
Overlapping frames that prevent routing report an error and recover after rearrangement.
Hotcore (3222 connections), OpenAdFlow (682 connections), focused routing/cache
checks and Chromium tests for both renderers and SVG passed.
Managed CLI 0.1.27 and runtime pin `8ab58165ac69d90e686c5ea5fc15d2aad78cf3f9`
remain unchanged. IDE Docker builds use clean DSL commit
`deaebf8cf2f9b36248d3ee2f7944cbe52d41952e`.

# Designer 0.1.30 plugin release

Published JetBrains 0.1.41, VS Code 0.1.33 and Claude/Codex 0.1.41.
Designer MR !260 is merged; published beta and production JS/CSS match packaged assets byte-for-byte.
Pipeline entry roles and endpoint-result roles survive view-only rebuilds.
Entries remain top-left when folding components or hiding WHEN/ERROR paths;
non-orthogonal ELK stubs are rerouted during entry alignment.
Both renderers passed on Hotcore and OpenAdFlow in four display modes.
25 focused tests, Chromium acceptance and the embedded build passed.
Managed CLI 0.1.27 and runtime pin
`8ab58165ac69d90e686c5ea5fc15d2aad78cf3f9` remain unchanged.
IDE Docker packages use clean DSL commit `deaebf8cf2f9b36248d3ee2f7944cbe52d41952e`.

# Designer 0.1.29 plugin release

Published JetBrains 0.1.40, VS Code 0.1.32 and Claude/Codex 0.1.40.
MR !257 is merged; remote Designer JS/CSS match the packaged assets byte-for-byte.
Designer adds compact WHEN/ERROR labels and an option to hide error paths.
All display toggles rearrange the visible graph without changing the model;
shared normal-flow nodes remain visible and SVG uses the same projection.
Functional acceptance reuses 23 focused tests and Chromium checks for both renderers.
Immutable assets are published through Designer MR !257 into beta.
Managed CLI 0.1.27 and runtime pin
`8ab58165ac69d90e686c5ea5fc15d2aad78cf3f9` remain unchanged.
IDE packages use clean committed DSL source `deaebf8`; unrelated uncommitted
DSL guidance/validation changes are excluded. Publication status is recorded
in `designer-0.1.29-release.json` once packages are verified.

# Designer 0.1.28 plugin release

JetBrains 0.1.39, VS Code 0.1.31 and Claude/Codex 0.1.39 use Designer
0.1.28. Overlapping routed segments use parallel lanes without node relayout;
arrowheads remain at icon boundaries. Short shared endpoint stubs are intentional.
MR !248 was merged into beta; published JS/CSS hashes match the packages.
Standard Docker builds, release contracts and package parity passed; 33 focused
graph checks are reused. No heavy regression repeated.
Evidence: `designer-0.1.28-release.json`. Managed CLI 0.1.27 and runtime pin
`8ab58165ac69d90e686c5ea5fc15d2aad78cf3f9` are unchanged.

# Designer 0.1.27 plugin release

JetBrains 0.1.38 and VS Code 0.1.30 are published with Designer 0.1.27.
SVG entry arrows share the live canvas implementation; the standalone viewer
suppresses native tooltips while keeping exported title elements intact.
MR !245 was merged into beta. Published JavaScript and CSS hashes match
the packaged Designer assets. Claude/Codex 0.1.38 use the verified immutable URL.

Standard Docker builds, release contracts and package parity checks passed.
Focused SVG and Chromium checks from implementation are reused; no heavy
acceptance repeated. Evidence: `designer-0.1.27-release.json`.
Managed CLI 0.1.27 and runtime pin
`8ab58165ac69d90e686c5ea5fc15d2aad78cf3f9` remain unchanged.

# Designer 0.1.26 plugin release

JetBrains 0.1.37, VS Code 0.1.29 and Claude Code/Codex 0.1.37 use Designer
0.1.26. Both graph renderers export node descriptions as SVG title elements.
MR !242 also adds the standalone local SVG viewer with safe hover tooltips,
zoom and pan. The viewer is a website route, not an IDE navigation entry.

MR !242 was merged into beta. Published immutable JavaScript and CSS hashes
match the local packages. Standard IDE Docker builds, nine SVG export tests,
four release contract checks and package parity checks passed; Chromium verified
viewer tooltips, pan, zoom and removal of active SVG content. Heavy runtime
acceptance was not repeated. Evidence: `designer-0.1.26-release.json`.

Managed CLI remains 0.1.27; runtime pin remains
`8ab58165ac69d90e686c5ea5fc15d2aad78cf3f9`.

# Designer 0.1.25 plugin release

JetBrains 0.1.36, VS Code 0.1.28 and the shared Claude Code/Codex plugin
0.1.36 use Designer 0.1.25. This release includes pipeline entry placement
and corrected double-click navigation for overlapping edges and crossing arcs.

MR !236 was merged into beta. Both published immutable assets at
`https://beta.gorundebug.com/mcp-ui/0.1.25` match the packaged Designer hashes.
The standard IDE Docker builds, release contract checks and package parity
checks passed. Evidence: `designer-0.1.25-release.json`.
Heavy runtime acceptance was not repeated.

The managed CLI remains 0.1.27 and the Python runtime remains pinned to
`8ab58165ac69d90e686c5ea5fc15d2aad78cf3f9`. Claude and Codex archives contain
the same shared plugin, including both manifests, skills and commands.

# Published release: Designer 0.1.24 and deployment settings

Prepared JetBrains 0.1.34, VS Code 0.1.27 and Codex 0.1.35 with Designer
0.1.24. Managed CLI cache advances to 0.1.27 to load the new typed deployment
metadata. Runtime pin: `8ab58165ac69d90e686c5ea5fc15d2aad78cf3f9`.

All three plugins are published on GitHub Releases. MR !222 was merged;
master deployment 524 and beta deployment 133 succeeded with matching asset hashes.
Codex its manifest uses
`https://beta.gorundebug.com/mcp-ui/0.1.24`. Local MCP handshake passed with
21 tools and eight resources; deployment tests passed (8 tests, 10 subtests).
Both standard Docker builds passed. All 65 bundled DSL files and Designer assets
match across the IDE packages and wheel. Build evidence: `designer-0.1.24-build.json`.
Packages rebuilt with persistent pipeline/component backgrounds; shared asset hashes
and all bundled DSL files match. No heavy runtime acceptance was repeated.
In-progress Claude packaging is excluded.

# Designer 0.1.23 plugin release

VS Code 0.1.26, JetBrains 0.1.33 and Codex 0.1.34 use Designer 0.1.23,
which removes duplicate endpoint tooltip metadata. The Python runtime remains
pinned to `012ff85563ff67979257f97f436d4ee8669d9f3f`; managed CLI cache
remains 0.1.26. MR !216 was merged into beta; Amplify deployment 130 succeeded.
Both published asset hashes match the IDE bundles and Codex selection.
The standard Docker builds and package source/asset parity checks passed.
JetBrains additionally compiles against GoLand 2026.3 (263.7307.211) with JBR 25;
the distributed package keeps its 2026.1.3 API baseline.
Unrelated in-progress Claude plugin files are excluded from the release archive.
Heavy runtime acceptance is not repeated.

# Designer 0.1.22 plugin release

VS Code 0.1.25, JetBrains 0.1.32, Codex 0.1.33 use Designer 0.1.22.
Entry arrows are outside the circle at double size/stroke; icons are centered.
Runtime remains pinned to `012ff85563ff67979257f97f436d4ee8669d9f3f`,
managed CLI cache remains 0.1.26. Assets are published via MR !210 to beta.
Both remote asset hashes match the IDE bundles; beta deployment 127 succeeded.
No heavy checks repeated.

# Designer 0.1.21 plugin release

VS Code 0.1.24, JetBrains 0.1.31, Codex 0.1.32. Runtime remains pinned to
`012ff85563ff67979257f97f436d4ee8669d9f3f`; managed CLI remains 0.1.26.
Designer assets are immutable 0.1.21. MR !204 was merged into beta; both
remote asset hashes match the packaged IDE copies (Amplify job 124).

Designer 0.1.21 makes graph navigation clearer: Input, Sink and Query nodes show endpoint resources or handler names. Input and SubStream entries are circular with an arrow left of the icon; outgoing HTTP/gRPC Sink nodes are square. Full resource details remain in tooltips.

Includes the shared Designer update only. Python DSL/MCP runtime pin and managed CLI version are unchanged. Focused graph tests and package builds passed; heavyweight runtime acceptance was not repeated. IDE plugins bundle the assets; Codex uses the immutable beta asset URL after deployment.

# Query release 0.1.31

Runtime pin: `012ff85563ff67979257f97f436d4ee8669d9f3f`.
Designer 0.1.20 is deployed at `https://beta.gorundebug.com/mcp-ui/0.1.20`
after MR !199 was merged into beta by the maintainer. Both remote asset hashes
match the IDE packages. Production Designer is unchanged.

VS Code 0.1.23 and JetBrains 0.1.30 bundle identical immutable assets and CLI
cache 0.1.26. The wheel retains version 0.1.0; Git-backed clients pin the commit.
Codex 0.1.30 was an unpublished draft pointing to the production asset host;
0.1.31 supersedes it without changing the existing tag.

The exact pinned MCP handshake passed (21 tools, eight resources), including
Query semantics and PostgreSQL/S3 examples. Package parity checks cover all
62 DSL files. Six-runtime acceptance is reused, not repeated for publication.

# MCP release check

## Codex 0.1.29: broker MCP guidance correction

Pins runtime `41b56018356498856d50ab0584ee874ea48aa6be`. MCP discovery and authoring guidance now share
support and limitation descriptions for all five broker profiles. RabbitMQ
TypeScript remains Sink-only; the guidance identifies upstream PR #94 and the
release/integration requirements for bounded Input support. No transport behavior
or Designer assets change; the remote viewer remains 0.1.19.

Publication uses GitHub Releases, not PyPI. Seven focused resource/release tests
pass; `make mcp-conformance` passed against the exact published runtime
(21 tools, eight resources). Heavy acceptance is not repeated for this guidance update.

## Broker release: Codex 0.1.28 / VS Code 0.1.22 / JetBrains 0.1.29

Prepared with official NATS Core/JetStream, Pulsar, Redis Streams and RabbitMQ
capabilities. TypeScript RabbitMQ remains sink-only. The immutable DSL revision
is `c0e3c57c97f6175dfdca0cd1ee138d7ded9934fd`; embedded Designer is 0.1.19
and managed IDE CLI cache is 0.1.24. Framework dependencies release together as
v0.2.182. Publication must wait for the production Designer assets and exact
pinned-runtime verification. Packages go to GitHub Releases, not marketplaces.
Per user instruction, reuse completed functional acceptance; do not repeat heavy
tests during publication.

## IDE viewer 0.1.17: consistent SubStream result selection

JetBrains 0.1.28 and VS Code 0.1.21 bundle the same immutable viewer 0.1.17.
Visual validation treats an Input result binding as passive, matching semantic
validation instead of falsely coloring a valid callable red. The filtered
SubStream result selector excludes an independent Input request body while
preserving the existing unfiltered authoring mode. Input result bindings can
still select a Split inside a callable body. These interactions were exercised
through Designer's actual properties UI; 20 focused model/generation/history
tests pass. A dedicated browser regression is included for CI.

The Python runtime and managed CLI environment 0.1.22 are unchanged. Codex
0.1.27 keeps its deployed remote viewer selection; the Designer MR must be
deployed separately. This is an IDE asset correction, not an SDK release.

## Plugin 0.1.27: SubStream Input result bindings

Codex pins runtime `09f45bdd8e4e5e39d4051cac4391167acbb01d86`, which
stops SubStream traversal at passive Input result bindings without weakening
return ownership or service boundaries. Its remote Designer stays at the
deployed 0.1.10; publishing this plugin does not deploy the Designer MR.

JetBrains 0.1.27 and VS Code 0.1.20 package that runtime and the matching
immutable EmbeddedDesigner 0.1.16. Both advance their private CLI environment
to 0.1.22 so managed installations do not reuse the old validator. Explicit
external CLI overrides must be updated separately. Python package metadata
remains 0.1.0. Packages are published as GitHub Releases, not to IDE marketplaces.

## Runtime correction: SubStream result bindings

An Input reached through its incoming result binding terminates SubStream body
traversal. It does not re-enter that Input's independent request body. The callable
still requires its own reachable return, and cross-service result bindings remain
invalid. This is a generic validator correction, not an SDK/application exception.

Python distribution metadata remains 0.1.0; Git-backed consumers must pin the
immutable runtime commit containing this correction. Existing Codex manifests,
IDE bundles and explicit CLI environments do not update merely because main moves.

## Plugin 0.1.26: implementation guidance and local SubStream analysis

The Git-pinned runtime exposes implementation guidance through MCP handshake,
project inspection and object discovery. The plugin also ships the new
`service-architect-implementation` skill. These are engineering recommendations,
not new model validation rules or changes to SDK contracts.

Go SubStream analysis handles generated acronym casing and follows helper bodies
in other local modules. VS Code 0.1.18 and JetBrains 0.1.25 bundle this runtime,
use private CLI environment 0.1.21 and matching EmbeddedDesigner 0.1.15 assets.
JetBrains labels the explicit refresh action "Refresh graph & calls".

The Codex MCP manifest pins the published runtime by immutable Git revision;
its remote Designer selection remains 0.1.10. Python package metadata remains
0.1.0. Publication uses GitHub Releases, not PyPI or IDE marketplaces.

## Plugin 0.1.25 and IDE SubStream call analysis

Codex 0.1.25 pins the published DSL runtime through its immutable Git revision in
`plugins/service-architect/.mcp.json`. It includes Custom endpoint `enabled`
support and the read-only Go SubStream call-analysis CLI. The Python distribution
metadata remains 0.1.0; this is a Git-backed release, not a PyPI publication.
Codex's remote Designer selection remains 0.1.10; no cloud UI deployment is implied.

VS Code 0.1.17 and JetBrains 0.1.24 bundle the same DSL sources, including the
Go analyzer, and use private CLI environment 0.1.20. Their Refresh action can show
possible Go SubStream calls without modifying Python/YAML topology. This
analysis was later removed: call links now come from `calls` in the model. External CLI
overrides and project virtual environments must be updated separately.

The IDE packages include matching updated viewer bundles for the call overlay.
They do not change the Codex plugin's independently selected remote Designer UI.
Both installable IDE packages are built and tested in Docker and published as
GitHub Release assets; this does not publish them to the IDE marketplaces.

## IDE packages: Custom endpoint enablement

JetBrains 0.1.20 (private CLI environment 0.1.17) and VS Code 0.1.13
(private CLI environment 0.1.11) bundle `CustomConnector.endpoint(enabled=...)`.
The default is `True`; `False` is preserved in the canonical model. Increasing
both private environment versions prevents reuse of an older managed CLI.
Explicit external CLI paths and project virtual environments remain user-selected
and must contain the same updated DSL.

These are local IDE packages. Codex plugin 0.1.24 still pins the previous published
Git revision; rebuilding IDE packages does not update that MCP runtime. A Codex
release requires publishing the DSL change and pinning its immutable commit.


## Plugin 0.1.24: interval scheduling and evaluated source navigation

The MCP runtime is pinned to `d9812ea72639fb977a3194f371d25ef488a59349`.
It includes typed `IntervalSchedule` authoring, validation and lossless YAML
import/export, with matching MCP discovery resources and a local interval example.
The same runtime includes evaluated Python source ranges and business
implementation identities used by the IDE navigation hosts.

JetBrains 0.1.19 and VS Code 0.1.12 bundle these CLI sources and use new private
CLI environment versions. Their shared Designer assets remain at 0.1.14;
Codex's remote Designer selection remains at 0.1.10. No UI asset deployment or
PyPI publication is implied. The Python distribution metadata remains 0.1.0;
the immutable Git revision and bundled CLI environment identify the update.

Release verification: 42 focused tests and three subtests passed. A clean
installation of the pinned runtime exposed 21 MCP tools and eight resources.
Both IDE plugins were built and tested in Docker; all 53 bundled DSL files in
each installable package match this runtime's source files byte-for-byte.

## Plugin 0.1.23: build verification and stable task completion

The plugin pins its MCP runtime to
`41eca14526026dd15805e3e6f51cba3268608b69`. The existing `run_verification`
tool now supports the allow-listed `build` target when the generated workspace
provides it. Arbitrary commands and Make variable overrides remain disallowed.

Business-task completion is matched by owner, function name and language rather
than a task-file number that can change during regeneration. Adjacent progress
entries are parsed independently; ambiguous filename-only entries stay pending.

Before release preparation, the runtime passed 319 tests and 239 subtests.
Three Go architecture scenarios were exercised through MCP authoring, real code
generation, compilation and eight HTTP cases. Initial generations used AWS;
the generator-side fix for refreshing task descriptions was checked on a local
generator. That separate ServiceGen change is not deployed by this plugin release.
Compilation used Go 1.26.4 and the local servicelib checkout.

This remains a Git-backed plugin release, not a PyPI publication. Python package
metadata stays at `0.1.0`, and Designer assets stay at `0.1.10`. Updating the
repository does not replace an already running MCP process.

## Plugin 0.1.22: typed Python authoring and verified generation

The plugin pins its MCP runtime to
`dc198e0d639b16eb7b1e012f246bba52a1a5057a`. It exposes 21 tools, including
source-preserving Python previews and edits, adding nodes and endpoints,
connecting ports, and structured object discovery. Agents can read 30 object
guides and ten executable architecture recipes. Project-scoped resources keep
nested workspaces and their metadata separate.

Generation preserves backend diagnostics and business-owned files. Destination
locking, revision checks, bounded verification subprocesses and safe audit
failures are covered by the regression suite. Composite type references are
resolved correctly in generation requests. Passive Error nodes do not accept a
business-function argument; error handling uses the documented graph contracts.

Acceptance includes 314 passing tests, real generation and compilation of all ten
Go recipes and the canonical example's four services. The installed MCP also
completed live production AWS generation, downloaded a valid archive and built
its four Go services. Compilation used the local servicelib checkout; this is
not a claim about other language backends or execution of business stubs.
See [the acceptance audit](mcp/completion-audit.md) for scope and evidence.

The Python distribution metadata remains `0.1.0`, as in earlier plugin releases;
the immutable Git source identifies this runtime revision. This is a Git-backed
plugin release, not a PyPI publication. Designer UI selection stays at `0.1.10`,
and no IDE plugin binaries or cloud deployment are changed by this release.
Run `make mcp-conformance` against this exact published revision before publishing
the updated plugin manifest. The release gate requires all 21 tools.

## IDE viewer 0.1.11: extensible node context menu

Both IDE plugins package the same immutable Designer `0.1.11` assets. Right-click
or Shift+F10 offers Python Code (IDE hosts only), Show Component and Show Pipeline
according to live membership. Scope navigation is shared with the Designer browsers.
`scripts/sync_ide_assets.py --check` verifies both packaged builds. This change does
not switch the Codex/MCP remote asset default: it remains `0.1.10` until the new
versioned assets are deployed and a separate plugin release selects them.

## Plugin 0.1.20: shared Designer 0.1.10 and model bindings

The shared Designer source builds immutable UI `0.1.10`. VS Code and JetBrains
package byte-identical copies of that build; both use the `designer_view` snapshot
contract and `service-architect:selection` events. The Codex plugin selects
`https://gorundebug.com/mcp-ui/0.1.10`, and the standalone MCP runtime uses the
same default. The plugin pins the updated Python runtime to an immutable commit,
including connector implementations, native type bindings and IDE support.

Keep this release PR in Draft until both `designer.js` and `designer.css` are
available on the production domain and the release gate below has passed.
Deploying only beta is insufficient. Do not overwrite `0.1.9` in place.
Preparing this PR does not deploy the assets or update installed plugins.

The Designer updates, including the versioned assets, are included in
[MR !156](https://gitlab.com/sergeyalexeev/service_architect_vue3/-/merge_requests/156).
Use `scripts/sync_ide_assets.py --check --source-dir <release-checkout>/public/mcp-ui/0.1.10`
before packaging the IDE plugins; a dirty Designer checkout may build different bytes.

## Plugin 0.1.18: complete error-path highlighting

This UI-only release selects Designer assets at
`https://gorundebug.com/mcp-ui/0.1.9`. Both graph renderers color the complete
error-only path red until ordinary flow joins it. Only edges entering Error
nodes are dashed; subsequent error-path edges are solid. Selected error edges
remain bright red. Topology edits recompute downstream path colors.

The MCP runtime commit and Python wheel are unchanged. Keep this release PR
in Draft until both `designer.js` and `designer.css` are published on the
production domain from Designer MR 137.

## Plugin 0.1.17: Designer link selection

This UI-only release selects Designer assets at
`https://gorundebug.com/mcp-ui/0.1.8`. The shared graph renderer preserves
explicit routed-edge selection and the configured highlight color, including
red error connections. The website Links page keeps single-edge selection
available even when build mode is enabled.

The MCP runtime commit and Python wheel are unchanged. Keep this release PR
in Draft until both `designer.js` and `designer.css` are published on the
production domain from the corresponding Designer release.

## Plugin 0.1.16: complete HTTP method support

The MCP runtime is pinned to `d06719b425952f00d72a506023824ea0ec0261fb`.
The typed model, validation, MCP guidance and YAML importer support GET, POST,
PUT, PATCH, DELETE, HEAD, OPTIONS, TRACE and CONNECT.
The Designer wheel is rebuilt from the same source revision, with a new
content hash in its worker URL. The Python distribution remains `0.1.0`;
the plugin is `0.1.16`. Embedded Designer assets remain at `0.1.7`.


## Plugin 0.1.15: Error node borders

This UI-only release selects Designer assets at
`https://gorundebug.com/mcp-ui/0.1.7`. Error nodes use dark-red borders when
unselected and bright-red borders when selected, in both VisNetwork and VueFlow.
The MCP runtime commit and Python wheel are unchanged. Keep the release PR in Draft
until both `designer.js` and `designer.css` are published on the production domain.

## Plugin 0.1.13: identifier-safe graph keys

The MCP runtime is pinned to `7597e363d2ef39fa7afa6dafbf87fd9994cde83c`.
Automatically derived keys remove punctuation, use a leading underscore for
numeric names, and retain strict validation for explicitly provided keys.
The Designer wheel uses the same normalization and an updated cache hash.
This does not migrate invalid keys in previously exported YAML documents.


## Plugin 0.1.12: YAML round-trip and passive Error validation

The MCP runtime is pinned to `430dee7043c85a95dd705d5a2a8e26f5ad8624d8`.
This revision preserves stream keys independently of display labels, avoids
Python symbol collisions, and rejects functions on passive Error streams.
Redundant synchronous links matching service defaults remain omitted.

The Designer wheel must be rebuilt from this runtime revision and its worker
URL content hash updated to invalidate browser caches. The Python distribution
version remains `0.1.0`; the plugin version is `0.1.12`. Designer UI assets
remain at `https://gorundebug.com/mcp-ui/0.1.5`.

## Plugin 0.1.9: large-graph routing and shared endpoints

This release selects Designer UI `0.1.4` and pins the MCP runtime to
`194fa2e529ec94f69538781c6cd118db64f48f9f`, including validation support for
multiple independent Sink streams sharing a compatible endpoint.

The shared Designer includes full-graph route reuse across scoped navigation,
local rerouting, read-only graph preparation, atomic external-edge snapshots,
and routing-search optimizations. Routes, arrowheads and saved coordinates are
preserved; no production time cutoff or direct-line shortcut is introduced.

Keep the release PR in Draft until both `designer.js` and `designer.css` are
published at `https://gorundebug.com/mcp-ui/0.1.4/`. Deploying only the beta
website is insufficient. Existing plugin releases keep their prior asset URL.

The Codex plugin does not install the MCP server from a moving branch. Its
`.mcp.json` manifest references one immutable Git commit so every installation
uses the same Python DSL, validation rules, resources, and tool contracts.

Run the complete release gate before changing that revision:

```bash
make release-check
```

The gate performs three checks:

1. Runs the local unit and protocol suite, including hostile authoring-code,
   timeout, semantic-diff, preview/apply, audit, and merge-contract scenarios.
2. Builds the exact pinned revision in an isolated `uvx` environment.
3. Starts that installed `sa-dsl-mcp` over stdio, initializes an MCP session,
   lists its tools and resources, and then closes the session normally.

Use `make mcp-conformance` to repeat only the clean-install and MCP handshake.
The command reads the revision from the plugin manifest; do not duplicate the
revision in scripts or documentation.

The release check never reads credential values. Runtime operations keep only
metadata in `.service-architect/audit.jsonl`; generated archives and source code
are not copied into the audit log.

## Plugin 0.1.8: Designer routing

The plugin loads Designer UI `0.1.3`, with responsive orthogonal edge routing in
VisNetwork and VueFlow. The MCP runtime stays pinned to the existing validated
commit; this release changes the UI selection, not the Python authoring API.

Publish `https://gorundebug.com/mcp-ui/0.1.3/designer.js` and `designer.css` from
the Designer repository before merging this plugin release. A beta-only website
deployment does not satisfy this production URL. The routing worker must be
bundled inline: the loopback host intentionally keeps `worker-src blob:` and
`connect-src 'none'`, and must not fetch a worker script from another origin.
