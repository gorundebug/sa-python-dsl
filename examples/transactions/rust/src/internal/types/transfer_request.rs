use serde::{Deserialize, Serialize};

/// `request_id` is unique to a transfer.
#[derive(Clone, Debug, Default, Deserialize, Serialize)]
pub struct TransferRequest {
    pub request_id: String,
    pub source: String,
    pub destination: String,
    pub amount: i64,
}
