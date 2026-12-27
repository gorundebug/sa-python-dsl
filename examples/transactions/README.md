# A transaction as a graph

`project.py` models a money transfer: debit one account, credit another and write
a journal entry. The three changes commit together or not at all.

- `Run transfer` calls the Transaction and decides: it commits a completed result
  and rolls back a failed one. It answers after the call has returned.
- `Transfer` is the Transaction. `Debit` and `Credit` are its Statements. Both
  error outputs lead to `Transfer outcome`, which is the result.
- `Journal` is a SubStream with a Statement. Called from `Record`, it uses the
  connection of the open transaction. Called outside a transaction, it fails.

`schema.sql` creates the tables. The handlers of a language are in the directory
with its name. Go: call `installCallMakers` of `internal/app/calls.go` from
`customMakersInit`. Python: call `install_call_makers` of `internal/app/calls.py`
from `custom_makers_init`. TypeScript: call `installCallMakers` of
`src/internal/app/calls.ts` from `customMakersInit`. Rust: add `mod calls;` to
`src/internal/app/service.rs` and call `calls::install_call_makers(makers)` from
`custom_makers_init`. C++/userver and C++/coro: `internal/app/service.cpp`
installs the makers in `customMakersInit`.

The live test covers a commit, a refusal before opening, a business failure, a
failure of the database in the middle of the body, a repeated request, concurrent
Serializable transfers with conflicts, a Statement outside a transaction, and the
return of all connections. It runs in Docker against a disposable PostgreSQL and
the sibling SDK checkout:

```sh
make test-transaction-example LANGUAGE=go GENERATED=/path/to/generated/transfers
```
