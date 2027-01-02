// User-owned business implementation. Preserve this file during merge.
use crate::internal::types::BalanceSnapshot;

#[derive(Clone, Default)]
pub struct SnapshotFailed;
#[derive(Clone, Default)]
pub struct SnapshotFailedDependencies {}


impl servicelib::operators::map::MapFunction<String, BalanceSnapshot> for SnapshotFailed {

    async fn map(&self, _context: servicelib::MessageContext, _stream: &dyn servicelib::runtime::common::Stream, _value: &String, _out: &impl servicelib::runtime::collector::Collect<BalanceSnapshot>) {
        _out.collect(_context, BalanceSnapshot { failure: _value.clone(), ..Default::default() }).await;
    }

}

pub async fn make_snapshot_failed(
    _context: servicelib::MessageContext,
    _config: servicelib::runtime::config::MapStreamConfig,
    _environment: std::sync::Arc<dyn servicelib::runtime::environment::ServiceEnvironment>,
    _dependencies: Option<SnapshotFailedDependencies>,
) -> servicelib::runtime::environment::RuntimeResult<SnapshotFailed> {
    Ok(SnapshotFailed)
}
