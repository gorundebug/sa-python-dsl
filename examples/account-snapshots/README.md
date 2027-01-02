# Read-only account snapshots

Two independent PostgreSQL Transaction pipelines read the same account under ReadCommitted and RepeatableRead. Both use `read_only=True`. `BeginSnapshot` rejects an empty account identifier. `ReadBalance` binds the identifier as a SQL parameter and obtains the balance and the actual isolation and read-only state from the active transaction. The caller commits a successful snapshot and rolls back a failed statement result. An unknown account returns `Found=false` with a zero balance.

The live test calls the generated Transaction handles against a disposable PostgreSQL instance populated by `schema.sql`. It asserts the actual PostgreSQL settings, the known account's balance, and the absence of an account with a SQL-looking identifier. Each supported SDK has native, user-owned types and handlers.

Generate the selected target from `project.py`, unpack the generated project, and run:

```sh
export DEPENDENCY_PROXY_DIR="$HOME/.servicegen/dependency-proxy" # Optional local dependency cache
./run-live.sh go /absolute/path/to/generated/accountsnapshots
```

The other targets are `python`, `typescript`, `rust`, `cpp-userver`, and `cpp-coro`. The runner builds using the generated Docker targets and runs the test in the Compose network of the disposable database.
