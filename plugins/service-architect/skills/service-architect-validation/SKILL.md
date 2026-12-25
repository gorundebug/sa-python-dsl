---
name: service-architect-validation
description: Diagnose invalid Service Architect typed Python projects and repair model-level topology errors from stable diagnostics.
---

# Service Architect validation

Call `validate_project` for the project root and reason from diagnostic `code`,
`path`, and `message`. Fix the typed Python declaration that owns the diagnostic;
never patch generated YAML as a workaround.

Start from `location` when present: the Python file, line and code that declared the
object or raised the error. `calledFrom` lists the callers when that line is in a
shared factory. `suggestion`, `signature` and `available` come from the installed
DSL. For a failed preview the line refers to the previewed candidate, not the file
on disk.

Read each diagnostic's `validationRuleUri`. If the validation-contract resource
is unavailable, call `refresh_validation_contract` once and validate again. Use
the exact cached condition and remediation together with runtime `details`;
`evaluation: servicegen` means the catalog explains the rule but does not replace
the authoritative validator. Do not infer a fix from the code name alone.

Preserve graph invariants: references must belong to the same project, links must
correspond to an actual stream connection, entity keys must be unique, required
properties must be present, and concrete factories must receive only supported
properties.

Run validation again after related diagnostics have been addressed. Do not export
or request code generation while validation reports errors.

For a project nested below the MCP workspace, use that project's resource links
from `inspect_project.resources`. Refresh metadata with the same `project_path`
used for validation. Follow each returned `validationRuleUri` rather than building
a workspace-root rule URL: different projects may use different backend contracts.


## Architecture rules and task verification

Use the shared `servicegen://authoring/architecture-rules` catalog for stable requirement IDs and the generated `make architecture-check` for implementation checks when a generated project is present. Every rule has an explicit verification status. `review_required` and `unverified` need separate evidence or review. For business implementation, inspect and maintain the affected `spec` tasks according to the implementation skill.
