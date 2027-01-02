# Confirmation joins

A reconciliation request has one unique reference that is retained by three independent confirmation sources. Each Join uses this value as its correlation key. The callback reports the number of sources present, completes only when all required confirmations have arrived, and logs and reports a failure if the storage returns an error.

The typed model uses four independent pair reconciliations (Inner, Left, Right and Outer) and three MultiJoin reconciliations. HashMap, RocksDB and Aerospike are configured through the typed storage settings. The ordered Split ensures that the expected initial result arrives first for Left and Right joins. The in-memory MultiJoin also dispatches branches via TaskPool, PriorityTaskPool and ParallelCall.

All storage strategies use a positive TTL. The test invocation owns its own reference and a bounded context, and repeats each reconciliation with distinct references. Successful pairs return either `[2]` or `[1, 2]`, depending on the Join mode. Every triple returns `[3]`.

Build the model for the selected target with Service Architect, unpack the generated project, and run:

```sh
export DEPENDENCY_PROXY_DIR="$HOME/.servicegen/dependency-proxy" # Optional local dependency cache
./run-live.sh go /absolute/path/to/generated/confirmationjoins
```

The other targets are `python`, `typescript`, `rust`, `cpp-userver` and `cpp-coro`. The runner overlays the user-owned handlers and tests, uses the generated Docker build, starts a disposable Aerospike instance with the generated Compose configuration and runs the test in its network. The database and RocksDB files used by the test are ephemeral.
