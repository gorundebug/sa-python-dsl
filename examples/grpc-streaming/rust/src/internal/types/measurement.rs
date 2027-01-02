use serde::{Deserialize, Serialize};

#[derive(Clone, Debug, Default, Deserialize, Serialize)]
pub struct Measurement {
    pub id: String,
    pub count: i32,
    pub index: i32,
    pub value: i32,
}
