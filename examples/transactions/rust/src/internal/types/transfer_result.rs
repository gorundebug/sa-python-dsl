use serde::{Deserialize, Serialize};

#[derive(Clone, Copy, Debug, Default, Deserialize, Eq, PartialEq, Serialize)]
#[serde(rename_all = "camelCase")]
pub enum TransferKind {
    Completed,
    #[default]
    Failed,
}

#[derive(Clone, Debug, Default, Deserialize, Serialize)]
pub struct TransferResult {
    pub kind: TransferKind,
    pub request_id: String,
    /// Of the source account after the transfer.
    pub balance: i64,
    /// The reason of a failure.
    pub detail: String,
}

impl TransferResult {
    pub fn failed(detail: impl Into<String>) -> Self {
        Self {
            detail: detail.into(),
            ..Self::default()
        }
    }
}
