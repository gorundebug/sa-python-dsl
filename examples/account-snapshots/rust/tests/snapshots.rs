use std::{error::Error, sync::{Arc, Mutex}, time::Duration};
use servicelib::{MessageContext, Payload, TransactionCollectorFunc, TransactionDecision, runtime::{config::{CallSemantics, ConfigLoader}, environment::{RuntimeEnvironment, metrics::Metrics}}};
use snapshot_worker::internal::{app::Service, config::Config, types::BalanceSnapshot};

#[tokio::test(flavor = "multi_thread", worker_threads = 4)]
async fn account_snapshots() -> Result<(), Box<dyn Error>> {
    if std::env::var("SA_SNAPSHOT_LIVE").as_deref() != Ok("1") { return Ok(()); }
    let metrics = Metrics::noop();
    let loader = ConfigLoader::load(None::<String>, None::<String>, Config::default(), &metrics, "Snapshot Worker")?;
    let config = loader.current();
    let environment = RuntimeEnvironment::with_metrics(CallSemantics::FunctionCall, metrics);
    environment.publish_runtime_config(loader.runtime_config())?;
    let context = MessageContext::new();
    let service = Service::new(context.clone(), &config, environment, loader).await?;
    let cases = [(service.get_read_committed_balance_transaction(), "read committed"),
                 (service.get_repeatable_read_balance_transaction(), "repeatable read")];
    let running = tokio::spawn(async move { service.run(context).await.map_err(|error| error.to_string()) });
    tokio::time::timeout(Duration::from_secs(30), async {
        while tokio::net::TcpStream::connect("127.0.0.1:8080").await.is_err() {
            assert!(!running.is_finished(), "the service stopped during startup");
            tokio::time::sleep(Duration::from_millis(50)).await;
        }
    }).await?;
    for (entry, isolation) in cases {
        for account in ["a", "a' OR 1=1 --"] {
            let answers = Arc::new(Mutex::new(Vec::new()));
            let received = Arc::clone(&answers);
            entry.consume(MessageContext::with_timeout(Duration::from_secs(10)), account.to_owned(),
                Arc::new(TransactionCollectorFunc(move |_context, result: Payload<BalanceSnapshot>| {
                    let decision = if result.failure.is_empty() { TransactionDecision::Commit } else { TransactionDecision::Rollback };
                    received.lock().unwrap().push(result.into_value());
                    async move { decision }
                }))).await?;
            assert_eq!(*answers.lock().unwrap(), vec![BalanceSnapshot { account_id: account.to_owned(), found: account == "a", balance: if account == "a" {125} else {0}, isolation: isolation.to_owned(), read_only: true, failure: String::new() }]);
        }
    }
    let id = std::process::id().to_string();
    assert!(std::process::Command::new("kill").args(["-TERM", &id]).status()?.success());
    tokio::time::timeout(Duration::from_secs(10), running).await???;
    Ok(())
}
