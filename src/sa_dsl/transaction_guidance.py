"""What an author needs to know about Transaction and Statement.

The list of languages comes from the packs, so the text never promises support
that validation refuses.
"""
from __future__ import annotations

from .connector_directions import direction_capabilities, supports_transactions


def _languages(supported: bool) -> list[str]:
    return [target["name"] for target in direction_capabilities()["languages"]
            if supports_transactions(target["name"]) is supported]


def availability() -> str:
    """One sentence for short descriptions of the two node types."""
    missing = _languages(False)
    if not missing:
        return "Supported by every language."
    return (f"Supported by {', '.join(_languages(True)) or 'no language'}; "
            f"validation rejects it for {', '.join(missing)}.")


def transactions() -> dict:
    result = {
        "availability": availability(),
        "use": "Several storage operations that must commit together form the body of a Transaction, one Statement per operation. A single operation needs only Query.",
        "model": {
            "endpoint": "connector.transaction_endpoint(name, function=..., isolation_level='Serializable', read_only=False). isolation_level is ReadCommitted, RepeatableRead or Serializable; omit it for the default of the database.",
            "entry": "tx = pipeline.transaction(name, endpoint=endpoint, value_type=argument_type)",
            "body": "pipeline.statement(name, source=..., value_type=result_type, query_operation='Rows' or 'Execute', function=...), together with any other nodes.",
            "result": "last_node >> tx. The type of that node is the result type; value_type of the Transaction is the argument.",
            "call": "caller.calls(tx). The caller receives a typed dependency through its maker, exactly as for a SubStream, and registers the call there with the same RegisterSubStreamCall method.",
        },
        "decision": {
            "rule": "Call Consume with the received context, the argument and a collector that returns the decision. The generated files have the exact signatures.",
            "GoLang": "runtime.TransactionCollectorFunc[R] returns runtime.TxContinue, TxCommit or TxRollback. Compare the error with errors.Is: runtime.ErrTxNotStarted, ErrTxAborted, ErrTxConflict, ErrTxCommitFailed, ErrTxOutcomeUnknown.",
            "Python": "TransactionCollectorFunc wraps an async function that returns TransactionDecision.CONTINUE, COMMIT or ROLLBACK. Failures are subclasses of TransactionError, for example TransactionConflict and TransactionOutcomeUnknown. The asyncpg driver is required.",
            "TypeScript": "TransactionCollectorFunc returns TransactionDecision.Continue, Commit or Rollback. Failures are subclasses of TransactionError, for example TransactionConflict and TransactionOutcomeUnknown.",
            "Rust": "TransactionCollectorFunc returns a future of TransactionDecision::Continue, Commit or Rollback. Failures are variants of TransactionError, for example Conflict and OutcomeUnknown. Do not limit a call by dropping its future.",
            "CppUserver": "servicelib::TransactionCollectorFunc<R> returns TransactionDecision::kContinue, kCommit or kRollback. Failures derive from TransactionError, for example TransactionConflictError and TransactionOutcomeUnknownError; cause() is the original error.",
            "CppCoro": "As CppUserver, but the collector returns boost::asio::awaitable<TransactionDecision> and the call is awaited with co_await.",
        },
        "handlers": {
            "transaction": "The endpoint function has BeginRequest and EndRequest only. BeginRequest runs before the transaction opens: refuse the request, set its deadline or change the options. EndRequest runs after the end and receives the outcome.",
            "statement": "The function of a Statement has the methods of a Query handler and receives the connection of the transaction. Build the operation from that connection, never from a pool of your own.",
        },
        "rules": [
            "The caller decides. For every result its collector returns Continue, Commit or Rollback, and the call executes the decision. Bring every path to the result, error outputs included; a lost path holds the connection until the context ends, and then the transaction is rolled back.",
            "A Statement owns an error output, as Query. A failed operation does not end the transaction by itself: route the error to the result and roll back there. In PostgreSQL a transaction with a failed operation cannot commit, and Commit then returns an aborted error.",
            "Commit and Rollback return no error when they happen as decided. An error of the call is a failure of the transaction: not started, aborted, conflict, commit failed or outcome unknown. After a conflict nothing was written and the caller may repeat the call. A conflict met by a Statement arrives at the error output of that Statement, and Rollback then returns no error: carry the conflict in the result when the caller must repeat the call. If the collector chose Commit, the conflict is the cause of the aborted error. After an unknown outcome check the data before repeating.",
            "Reply to a client after the call returns, not in the collector: the commit has not happened yet there.",
            "A Statement works only inside a transaction and uses the connection of the innermost one. It may be in a SubStream called from the body. Outside a transaction it fails with an error that names the node.",
            "The rows of a selection are read completely before the first one is emitted, so select a bounded number of them.",
            "A Transaction called inside another one of the same connector joins it: only the outer one commits, and an inner Rollback forbids the commit. On another connector it is a separate transaction, and the two are not atomic together.",
            "Actions outside the connection, such as a broker, HTTP or another store, are not undone by a rollback.",
            "A Transaction cannot be called from a Temporal Workflow. Call it from an Activity.",
        ],
        "limitations": {
            "Rust": "sqlx cannot interrupt a statement that is already running. After a deadline or a cancellation the call returns and the connection is closed, but the server may keep the locks until that statement ends; then the transaction is rolled back. Set statement_timeout in the database when long statements must stop earlier.",
            "CppUserver": "The client always names an isolation level. Without isolation_level it is ReadCommitted, even when the database has another default; state the level in the model when that matters.",
        },
        "modeling": "Keep the nodes of the body business stages: a lock, a guard read or a write that has a name in the process. Do not turn every SQL expression into a node.",
        "example": "servicegen://patterns/storage-transaction. Complete handlers for every language are in examples/transactions of the public repository github.com/gorundebug/sa-python-dsl.",
    }
    missing = _languages(False)
    if missing:
        result["otherLanguages"] = (
            f"{', '.join(missing)}: a unit that commits several operations together is not expressible as nodes. It stays "
            "in the function of the stage that owns it, or inside one Query endpoint that opens the transaction in "
            "BeginRequest, builds the operation from it, and commits or rolls back in EndRequest by the received error.")
    return result
