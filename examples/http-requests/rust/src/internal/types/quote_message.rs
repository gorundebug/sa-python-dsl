use serde::{Deserialize, Serialize};

#[derive(Clone, Debug, Default, PartialEq, Deserialize, Serialize)]
pub struct QuoteMessage {
    pub id: String,
    pub text: String,
}
