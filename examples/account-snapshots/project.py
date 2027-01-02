"""Read an account balance inside read-only PostgreSQL transactions."""
from sa_dsl import CppCoro, CppUserver, Function, Golang, Project, Python, Rust, ServiceModule, TypeScript
from sa_dsl.runtime_contracts import CONTRACT_VERSION

TARGETS = {
    "go": (lambda: Golang(version="1.26.4"), "postgresql_bun_connector"),
    "python": (Python, "postgresql_sqlalchemy_connector"),
    "typescript": (TypeScript, "postgresql_kysely_connector"),
    "rust": (Rust, "postgresql_sqlx_connector"),
    "cpp-userver": (CppUserver, "postgresql_userver_connector"),
    "cpp-coro": (CppCoro, "postgresql_libpq_connector"),
}


def build_project(target="go"):
    language, connector = TARGETS[target]
    project = Project("Account Snapshots", module_version=CONTRACT_VERSION, repo_path="example.com/accountsnapshots")
    account = project.string_type("AccountIdentifier", use_alias=True, description="Identifier of the requested account.")
    snapshot = project.struct_type("BalanceSnapshot", transfer_by_value=True,
        description="AccountID string, Found bool, Balance int64, Isolation string, ReadOnly bool, Failure string. Isolation and ReadOnly describe the active database transaction.")
    failure = project.error_type("SnapshotFailure")
    service = project.service("Snapshot Worker", language=language(), module=ServiceModule("example.com/accountsnapshots/snapshotworker"))
    database = getattr(project, connector)("Accounts", connections_count=4, operation_timeout_ms=5000)
    transaction = Function("BeginSnapshot", description="Reject an empty account identifier before opening a read-only transaction.")
    statement = Function("ReadBalance", description="Read the requested account's balance and the actual PostgreSQL transaction isolation and read-only state. Return a result even when the account does not exist.")
    for name, isolation in (("Read committed balance", "ReadCommitted"), ("Repeatable read balance", "RepeatableRead")):
        endpoint = database.transaction_endpoint(name + " options", isolation_level=isolation, read_only=True, function=transaction)
        pipeline = service.pipeline(name)
        entry = pipeline.transaction(name, endpoint=endpoint, value_type=account)
        read = pipeline.statement(name + " snapshot", source=entry, value_type=snapshot, query_operation="Rows", function=statement)
        failed = pipeline.error(name + " failed", source=read, value_type=failure)
        rejected = pipeline.map(name + " rejected", source=failed, value_type=snapshot,
            function=Function("SnapshotFailed", description="Represent a failed SQL statement as a snapshot failure so the transaction caller can roll back."))
        pipeline.merge(name + " outcome", sources=[read, rejected]) >> entry
    return project


project = build_project()
