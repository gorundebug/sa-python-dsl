use std::{error::Error, sync::{Arc, Mutex}, time::Duration};
use servicelib::{MessageContext, Payload, SubStreamHandle, runtime::{common::SubStreamCollectorFunc,
    config::{CallSemantics, ConfigLoader}, environment::{RuntimeEnvironment, metrics::Metrics}}};
use quote_worker::internal::{app::Service, config::Config, types::Price};

async fn check(entry: Arc<dyn SubStreamHandle<Price, Price>>, value: Price, expected: Price) {
    let answers = Arc::new(Mutex::new(Vec::new()));
    let received = Arc::clone(&answers);
    entry.consume(MessageContext::with_timeout(Duration::from_secs(5)), value,
        Arc::new(SubStreamCollectorFunc(move |_context, result: Payload<Price>| {
            received.lock().unwrap().push(result.into_value());
            async { true }
        }))).await.expect("group call failed");
    assert_eq!(*answers.lock().unwrap(), vec![expected]);
}

#[tokio::test(flavor = "multi_thread", worker_threads = 2)]
async fn supplier_quotes() -> Result<(), Box<dyn Error>> {
    let metrics = Metrics::noop();
    let loader = ConfigLoader::load(None::<String>, None::<String>, Config::default(), &metrics, "Quote Worker")?;
    let config = loader.current();
    let environment = RuntimeEnvironment::with_metrics(CallSemantics::FunctionCall, metrics);
    environment.publish_runtime_config(loader.runtime_config())?;
    let service = Service::new(MessageContext::new(), &config, environment, loader).await?;
    check(service.get_compare_prices_substream(), 100, 99).await;
    check(service.get_negotiate_prices_substream(), 100, 101).await;
    check(service.get_find_acceptable_price_substream(), 100, 99).await;
    check(service.get_find_acceptable_price_substream(), 1, 0).await;
    let references = vec![12, 4, 8];
    let expanded = Arc::new(Mutex::new(Vec::new()));
    let received = Arc::clone(&expanded);
    let count = references.len();
    service.get_expand_quote_references_substream().consume(
        MessageContext::with_timeout(Duration::from_secs(5)), references.clone(),
        Arc::new(SubStreamCollectorFunc(move |_context, result: Payload<Price>| {
            let mut values = received.lock().unwrap();
            values.push(result.into_value());
            let done = values.len() == count;
            async move { done }
        }))).await?;
    assert_eq!(*expanded.lock().unwrap(), references);
    Ok(())
}
