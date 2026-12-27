"""A money transfer: two accounts and a journal entry change together or not at all."""
from sa_dsl import CppCoro, CppUserver, Function, Golang, Project, Python, Rust, ServiceModule, TypeDefinitionFormat, TypeScript

# A language is added here together with its handlers and live test.
TARGETS = {
    "cpp-coro": (CppCoro, "postgresql_libpq_connector"),
    "cpp-userver": (CppUserver, "postgresql_userver_connector"),
    "go": (lambda: Golang(version="1.26.4"), "postgresql_bun_connector"),
    "python": (Python, "postgresql_sqlalchemy_connector"),
    "rust": (Rust, "postgresql_sqlx_connector"),
    "typescript": (TypeScript, "postgresql_kysely_connector"),
}


def build_project(target="go"):
    language, postgres_factory = TARGETS[target]
    project = Project("Transfers", repo_path="example.com/transfers")
    request = project.struct_type("TransferRequest", definition_format=TypeDefinitionFormat.NATIVE,
        description="RequestID string; Source string; Destination string; Amount int64. RequestID is unique to a transfer.")
    result = project.struct_type("TransferResult", definition_format=TypeDefinitionFormat.NATIVE,
        description="RequestID string; Kind string (completed, failed); Balance int64 of the source after the transfer; "
                    "Detail string, the reason of a failure.")
    failure = project.error_type("TransferFailure")
    service = project.service("TransferWorker", language=language(),
        module=ServiceModule("example.com/transfers/transferworker"))
    database = getattr(project, postgres_factory)("Accounts", connections_count=4, operation_timeout_ms=5000)
    options = database.transaction_endpoint("Transfer options", isolation_level="Serializable", read_only=False,
        function=Function("Transfer", description="Refuse a transfer with a non-positive amount before opening."))

    # The caller decides. It runs outside the transaction and answers after the call has returned.
    main = service.pipeline("Transfer money")
    money = main.substream("Transfer money", value_type=request)
    run = main.process("Run transfer", source=money, value_type=result, function=Function("RunTransfer",
        description="Call Transfer. Commit a completed result and roll back a failed one. Emit the result after the "
                    "call has returned; a failed call is a failed result."))
    run >> money

    # The body of the transaction. Every error output leads to its result.
    body = service.pipeline("Transfer")
    transfer = body.transaction("Transfer", endpoint=options, value_type=request)
    debit = body.statement("Debit", source=transfer, value_type=request, query_operation="Execute",
        function=Function("Debit", description="Subtract Amount from Source when its balance is sufficient. No updated "
                          "row is an error."))
    credit = body.statement("Credit", source=debit, value_type=result, query_operation="Rows",
        function=Function("Credit", description="Add Amount to Destination and return the balance of Source. No row is "
                          "an error."))
    record = body.process("Record", source=credit, value_type=result, function=Function("Record",
        description="Call Journal within the transaction and emit its result."))
    outcomes = [record]
    for statement in (debit, credit):
        failed = body.error(statement.name + " failure", source=statement, value_type=failure)
        outcomes.append(body.map(statement.name + " failed", source=failed, value_type=result,
            function=Function("FailedTransfer", description="Turn an error into a failed result.")))
    body.merge("Transfer outcome", sources=outcomes) >> transfer
    run.calls(transfer)

    # A SubStream called inside a transaction uses its connection.
    journal = service.pipeline("Journal")
    entry = journal.substream("Journal", value_type=result)
    append = journal.statement("Append entry", source=entry, value_type=result, query_operation="Execute",
        function=Function("AppendEntry", description="Insert the entry; a repeated RequestID is an error."))
    append_failed = journal.error("Append entry failure", source=append, value_type=failure)
    rejected = journal.map("Append entry failed", source=append_failed, value_type=result,
        function=Function("FailedTransfer"))
    journal.merge("Journal outcome", sources=[append, rejected]) >> entry
    record.calls(entry)
    return project


project = build_project()
