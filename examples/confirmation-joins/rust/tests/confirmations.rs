use std::{error::Error, sync::{Arc, Mutex}, time::{Duration, SystemTime, UNIX_EPOCH}};
use reconciliation_worker::internal::{app::Service, config::Config, types::{ConfirmationCount, ConfirmationReference}};
use servicelib::{MessageContext, Payload, SubStreamHandle, runtime::{common::SubStreamCollectorFunc,
    config::{CallSemantics, ConfigLoader}, environment::{RuntimeEnvironment, metrics::Metrics}}};

#[tokio::test(flavor = "multi_thread", worker_threads = 4)]
async fn confirmation_joins() -> Result<(), Box<dyn Error>> {
    if std::env::var("SA_CONFIRMATION_LIVE").as_deref() != Ok("1") {
        return Ok(()); // The generated Docker build runs without a broker.
    }
    let metrics = Metrics::noop();
    let loader = ConfigLoader::load(None::<String>, None::<String>, Config::default(), &metrics, "Reconciliation Worker")?;
    let config = loader.current();
    let environment = RuntimeEnvironment::with_metrics(CallSemantics::FunctionCall, metrics);
    environment.publish_runtime_config(loader.runtime_config())?;
    let context = MessageContext::new();
    let service = Service::new(context.clone(), &config, environment, loader).await?;
    let cases: [(Arc<dyn SubStreamHandle<ConfirmationReference, ConfirmationCount>>, Vec<ConfirmationCount>); 7] = [
        (service.get_both_confirmations_substream(), vec![2]),
        (service.get_order_first_substream(), vec![1, 2]),
        (service.get_payment_first_substream(), vec![1, 2]),
        (service.get_any_confirmation_substream(), vec![1, 2]),
        (service.get_all_confirmations_substream(), vec![3]),
        (service.get_disk_confirmations_substream(), vec![3]),
        (service.get_remote_confirmations_substream(), vec![3]),
    ];
    let running = tokio::spawn(async move { service.run(context).await.map_err(|error| error.to_string()) });
    tokio::time::timeout(Duration::from_secs(30), async {
        while tokio::net::TcpStream::connect("127.0.0.1:8080").await.is_err() {
            assert!(!running.is_finished(), "the service stopped during startup");
            tokio::time::sleep(Duration::from_millis(50)).await;
        }
    }).await?;
    for (index, (entry, expected)) in cases.into_iter().enumerate() {
        for attempt in 0..3 {
            let nonce = SystemTime::now().duration_since(UNIX_EPOCH)?.as_nanos();
            let reference = format!("{index}-{attempt}-{nonce}");
            let answers = Arc::new(Mutex::new(Vec::new()));
            let received = Arc::clone(&answers);
            let final_count = *expected.last().unwrap();
            entry.consume(MessageContext::with_timeout(Duration::from_secs(10)), reference,
                Arc::new(SubStreamCollectorFunc(move |_context, result: Payload<ConfirmationCount>| {
                    let count = result.into_value();
                    received.lock().unwrap().push(count);
                    async move { count == 0 || count == final_count }
                }))).await?;
            assert_eq!(*answers.lock().unwrap(), expected);
        }
    }
    let id = std::process::id().to_string();
    assert!(std::process::Command::new("kill").args(["-TERM", &id]).status()?.success());
    tokio::time::timeout(Duration::from_secs(10), running).await???;
    Ok(())
}
