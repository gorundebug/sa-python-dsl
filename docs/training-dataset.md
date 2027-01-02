# Service Architect supervised fine-tuning dataset

The MCP example catalogue and the exported dataset share one source: published
canonical examples, checked-in connector and transaction fixtures, and SDK unit
tests for typed configuration. This process neither calls a model nor trains one.

## Generate

From the `sa-python-dsl` repository:

```bash
make training-dataset
```

The release check regenerates the catalogue when `scripts/sync_runtime_examples.py`
is run after reviewing and updating the SDK contract version. The dataset exporter
uses that packaged catalogue. A checkout without the sibling repositories can
export directly from it:

```bash
.venv/bin/python scripts/export_training_dataset.py \
  --output dist/canonical-training
```

Optional `--validation-fraction` and `--seed` select the validation proportion and
deterministic split. Whole source and semantic function groups are retained in one
split, so the exact ratio can differ slightly from the requested value. The same
input snapshot, seed and fraction produce the same records and checksums.

## Outputs

`dist/canonical-training/` contains:

- `train.jsonl` — training conversations.
- `validation.jsonl` — independent validation conversations.
- `provenance.jsonl` — one source-reference record per training or validation line,
  including language, semantic identity, source SHA-256 and record digest.
- `manifest.json` — catalogue version and digest, split counts, file checksums and
  seed.

Each conversation has the common chat format with `messages` containing system,
user and assistant roles. The dataset is suitable as the input to a supervised
fine-tuning pipeline that applies the target model's own chat template. For
example, Hugging Face Datasets can load `train.jsonl` and `validation.jsonl` as
explicit train/validation splits. A trainer that expects `valid.jsonl` can use
`validation.jsonl` as its validation input. The export does not prescribe a
trainer, quantization or LoRA hyperparameters.

## Examples and scope

An implementation record supplies actual business requirements, modeled message
and endpoint contracts, SDK language, maker identity and target files. Its answer
contains the corresponding published user-owned implementation, plus any complete
task-specific tests. The Python DSL records translate the declared architecture
into the corresponding canonical Python model file. These records assume the
named example project's existing surrounding files and generated contracts.

The exporter skips truncated implementations and historical unsupported handler
fragments. Complete SDK unit tests contribute a separate `sdk-api` record kind. Truncated
SDK test excerpts remain available through MCP for individual API guidance,
without being represented as complete implementations in the training dataset. Project-level and shared package integration suites are referenced in the
catalogue and excluded from implementation answers to avoid attributing their
coverage to an individual task. Tests embedded in the implementation file remain
part of that file.

The data is a seed corpus, not a measured improvement to any particular model.
Before fine-tuning Muse Glimmer or another model, use its supported training
runtime, tokenize using its model-specific chat template, and evaluate against
held-out tasks and architecture checks.
