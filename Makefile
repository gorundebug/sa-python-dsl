PYTHON ?= .venv/bin/python

.PHONY: test mcp-conformance release-check architecture-rules-check

test: architecture-rules-check
	$(PYTHON) -m pytest tests

mcp-conformance: architecture-rules-check
	$(PYTHON) scripts/mcp_release_check.py --skip-tests

release-check: architecture-rules-check
	$(PYTHON) scripts/mcp_release_check.py

architecture-rules-check:
	$(PYTHON) scripts/sync_architecture_rules.py --check
	$(PYTHON) scripts/sync_runtime_examples.py --check

# Local artifacts only. The Codex archive preserves its immutable runtime pin;
# producing an archive does not publish or update that runtime.
.PHONY: package package-dsl package-plugin
package: package-dsl package-plugin

package-dsl: architecture-rules-check
	$(PYTHON) -m pip wheel --no-deps --wheel-dir dist .

package-plugin: architecture-rules-check
	$(PYTHON) scripts/build_plugin_archive.py

.PHONY: package-check
package-check:
	$(PYTHON) scripts/check_broker_packages.py $(PACKAGE_CHECK_ARGS)

# Builds a generated project of examples/transactions with its handlers and runs
# the live test in Docker.
.PHONY: test-transaction-example
test-transaction-example:
	examples/transactions/run-live.sh "$(LANGUAGE)" "$(GENERATED)"

# Offline supervised fine-tuning dataset. No model training or network access.
.PHONY: training-dataset
training-dataset: architecture-rules-check
	$(PYTHON) scripts/export_training_dataset.py $(TRAINING_DATASET_ARGS)
