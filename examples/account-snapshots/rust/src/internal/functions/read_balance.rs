// User-owned business implementation. Preserve this file during merge.
use servicelib::dataquery as endpoint;
use sqlx::{Arguments, Row, postgres::PgArguments};

use crate::internal::types::AccountIdentifier;
use crate::internal::types::BalanceSnapshot;

#[derive(Clone, Default)]
pub struct ReadBalance;
#[derive(Clone, Default)]
pub struct ReadBalanceDependencies {}

#[async_trait::async_trait]
impl endpoint::postgresqlsqlx::QueryBuilder<(), AccountIdentifier, BalanceSnapshot, String> for ReadBalance {

    async fn build_query(&self, _context: servicelib::MessageContext, _sc: &endpoint::StreamContext<'_, BalanceSnapshot, String>, _state: &mut (), _value: servicelib::Payload<AccountIdentifier>) -> std::result::Result<endpoint::postgresqlsqlx::Query, endpoint::HandlerError> {
        let mut arguments = PgArguments::default();
        arguments.add(_value.into_value())?;
        Ok(endpoint::postgresqlsqlx::Query { sql: "SELECT requested.id AS account_id, account.id IS NOT NULL AS found, COALESCE(account.balance, 0) AS balance, current_setting('transaction_isolation') AS isolation, current_setting('transaction_read_only') = 'on' AS read_only FROM (SELECT $1::text AS id) requested LEFT JOIN accounts account ON account.id = requested.id".to_owned(), arguments })
    }

}

#[async_trait::async_trait]
impl endpoint::postgresqlsqlx::RowsHandler<(), AccountIdentifier, BalanceSnapshot, String> for ReadBalance {

    async fn handle_row(&self, _context: servicelib::MessageContext, _sc: &endpoint::StreamContext<'_, BalanceSnapshot, String>, _state: &mut (), _row: sqlx::postgres::PgRow) -> endpoint::HandlerResult {
        _sc.collect(_context, BalanceSnapshot {
            account_id: _row.try_get("account_id")?, found: _row.try_get("found")?,
            balance: _row.try_get("balance")?, isolation: _row.try_get("isolation")?,
            read_only: _row.try_get("read_only")?, failure: String::new(),
        }).await;
        Ok(())
    }

}

#[async_trait::async_trait]
impl endpoint::EndpointHandler<(), BalanceSnapshot, String> for ReadBalance {

    async fn begin_request(&self, _context: servicelib::MessageContext, _sc: &endpoint::StreamContext<'_, BalanceSnapshot, String>) -> std::result::Result<endpoint::BeginRequest<()>, endpoint::HandlerError> {
        Ok(endpoint::BeginRequest { context: _context, state: (), error: None })
    }

    async fn end_request(&self, _context: servicelib::MessageContext, _sc: &endpoint::StreamContext<'_, BalanceSnapshot, String>, _result: &endpoint::HandlerResult, _state: Option<()>) {
        if let Err(error) = _result {
            _sc.error_collect(_context, error.to_string()).await;
        }
    }

}

pub async fn make_read_balance(
    _context: servicelib::MessageContext,
    _config: servicelib::runtime::config::StatementStreamConfig,
    _environment: std::sync::Arc<dyn servicelib::runtime::environment::ServiceEnvironment>,
    _dependencies: Option<ReadBalanceDependencies>,
) -> servicelib::runtime::environment::RuntimeResult<ReadBalance> {
    Ok(ReadBalance)
}
