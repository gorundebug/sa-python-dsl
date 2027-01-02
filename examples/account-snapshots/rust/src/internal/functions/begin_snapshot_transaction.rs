// User-owned business implementation. Preserve this file during merge.
use servicelib::dataquery as endpoint;

use crate::internal::types::AccountIdentifier;

#[derive(Clone, Default)]
pub struct BeginSnapshotTransaction;
#[derive(Clone, Default)]
pub struct BeginSnapshotTransactionDependencies {}

#[async_trait::async_trait]
impl endpoint::TransactionHandler<(), AccountIdentifier, endpoint::postgresqlsqlx::TransactionOptions> for BeginSnapshotTransaction {

    // Runs before BEGIN. Return a context with a deadline to limit this call and
    // change _options when it needs another isolation level. An error starts nothing.
    async fn begin_request(&self, _context: servicelib::MessageContext, _tc: &endpoint::TransactionContext<'_>, _value: &AccountIdentifier, _options: &mut endpoint::postgresqlsqlx::TransactionOptions) -> std::result::Result<endpoint::BeginRequest<()>, endpoint::HandlerError> {
        if _value.is_empty() {
            return Err("account identifier is required".into());
        }
        Ok(endpoint::BeginRequest { context: _context, state: (), error: None })
    }

    // Runs after COMMIT or ROLLBACK. The caller receives the same outcome from
    // consume, so record it here only when the endpoint itself needs it.
    async fn end_request(&self, _context: servicelib::MessageContext, _tc: &endpoint::TransactionContext<'_>, _outcome: servicelib::TransactionOutcome, _error: Option<&servicelib::TransactionError>, _state: ()) {

    }

}

pub async fn make_begin_snapshot_transaction(
    _context: servicelib::MessageContext,
    _config: servicelib::runtime::config::QueryEndpointConfig,
    _environment: std::sync::Arc<dyn servicelib::runtime::environment::ServiceEnvironment>,
    _dependencies: Option<BeginSnapshotTransactionDependencies>,
) -> servicelib::runtime::environment::RuntimeResult<BeginSnapshotTransaction> {
    Ok(BeginSnapshotTransaction)
}
