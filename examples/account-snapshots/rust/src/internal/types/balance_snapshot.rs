use serde::{Deserialize, Serialize};

#[derive(Clone, Debug, Default, PartialEq, Deserialize, Serialize)]
pub struct BalanceSnapshot {
    pub account_id: String,
    pub found: bool,
    pub balance: i64,
    pub isolation: String,
    pub read_only: bool,
    pub failure: String,
}
