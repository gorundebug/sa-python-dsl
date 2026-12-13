use crate::internal::types::Event;
#[derive(Clone, Default)]
pub struct NormalizeEvent;
impl servicelib::operators::map::MapFunction<Event, Event> for NormalizeEvent {
    async fn map(&self, context: servicelib::MessageContext, _: &dyn servicelib::runtime::common::RuntimeStream, value: &Event, out: &impl servicelib::runtime::collector::Collect<Event>) {
        out.out(context, Event { id: value.id.clone(), value: value.value.trim().to_uppercase() }).await;
    }
}
pub struct NormalizeEventDependencies {}

pub async fn make_normalize_event(
    _: servicelib::MessageContext,
    _config: servicelib::runtime::config::MapStreamConfig,
    _: servicelib::runtime::environment::RuntimeEnvironment,
    _dependencies: Option<NormalizeEventDependencies>,
) -> servicelib::runtime::environment::RuntimeResult<NormalizeEvent> { Ok(NormalizeEvent) }
