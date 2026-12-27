//! Runs the generated service on a disposable PostgreSQL with schema.sql applied.

use std::{
    error::Error,
    sync::{
        Arc, Mutex,
        atomic::{AtomicUsize, Ordering},
    },
    time::Duration,
};

use servicelib::{
    MessageContext, Payload, SubStreamHandle,
    runtime::{
        common::SubStreamCollectorFunc,
        config::{CallSemantics, ConfigLoader},
        environment::{RuntimeEnvironment, metrics::Metrics},
    },
};
use transfer_worker::internal::{
    app::Service,
    config::Config,
    types::{TransferRequest, TransferResult, transfer_result::TransferKind},
};

type Entry<T> = Arc<dyn SubStreamHandle<T, TransferResult>>;

struct Transfers {
    money: Entry<TransferRequest>,
    journal: Entry<TransferResult>,
    observer: sqlx::PgPool,
}

async fn ask<T: Send + Sync + 'static>(entry: &Entry<T>, value: T) -> TransferResult {
    let answers = Arc::new(Mutex::new(Vec::new()));
    let received = Arc::clone(&answers);
    entry
        .consume(
            MessageContext::with_timeout(Duration::from_secs(20)),
            value,
            Arc::new(SubStreamCollectorFunc(
                move |_context, result: Payload<TransferResult>| {
                    received.lock().unwrap().push(result.into_value());
                    async { true }
                },
            )),
        )
        .await
        .expect("the call failed");
    let mut answers = answers.lock().unwrap();
    assert_eq!(answers.len(), 1);
    answers.remove(0)
}

impl Transfers {
    async fn transfer(&self, id: &str, from: &str, to: &str, amount: i64) -> TransferResult {
        let request = TransferRequest {
            request_id: id.to_owned(),
            source: from.to_owned(),
            destination: to.to_owned(),
            amount,
        };
        let answer = ask(&self.money, request).await;
        assert_eq!(answer.request_id, id);
        answer
    }

    async fn state(&self) -> (i64, i64, i64) {
        sqlx::query_as(
            "SELECT (SELECT balance FROM accounts WHERE id = 'a'),
                    (SELECT balance FROM accounts WHERE id = 'b'),
                    (SELECT count(*) FROM journal)",
        )
        .fetch_one(&self.observer)
        .await
        .unwrap()
    }

    async fn refused(&self, answer: TransferResult, detail: &str) {
        assert!(
            answer.kind == TransferKind::Failed && answer.detail.contains(detail),
            "{answer:?}"
        );
        assert_eq!(self.state().await, (70, 30, 1));
    }

    /// Repeats a transfer after every conflict.
    async fn client(&self, index: usize, conflicts: &AtomicUsize) {
        let (from, to) = if index.is_multiple_of(2) {
            ("a", "b")
        } else {
            ("b", "a")
        };
        for _ in 0..200 {
            let answer = self.transfer(&format!("client-{index}"), from, to, 1).await;
            if answer.kind == TransferKind::Completed {
                return;
            }
            assert!(answer.detail.contains("transaction conflict"), "{answer:?}");
            conflicts.fetch_add(1, Ordering::Relaxed);
        }
        panic!("the client never succeeded");
    }

    async fn check(&self) {
        sqlx::query(
            "INSERT INTO accounts VALUES ('a', 100), ('b', 0), ('full', 9223372036854775807)",
        )
        .execute(&self.observer)
        .await
        .unwrap();
        let first = self.transfer("one", "a", "b", 30).await;
        assert!(
            first.kind == TransferKind::Completed && first.balance == 70,
            "{first:?}"
        );
        assert_eq!(self.state().await, (70, 30, 1));

        // Refused before opening, by a handler, by missing data, by the store in
        // the middle of the body, and in a nested SubStream.
        for (id, to, amount, detail) in [
            ("zero", "b", 0, "must be positive"),
            ("two", "b", 71, "insufficient funds"),
            ("three", "nobody", 10, "does not exist"),
            ("four", "full", 10, "out of range"),
            ("one", "b", 10, "duplicate key"),
        ] {
            self.refused(self.transfer(id, "a", to, amount).await, detail)
                .await;
        }

        // Serializable transfers in both directions: a conflict is a failed
        // result that the client repeats, and no money appears or disappears.
        let conflicts = AtomicUsize::new(0);
        tokio::join!(
            self.client(0, &conflicts),
            self.client(1, &conflicts),
            self.client(2, &conflicts),
            self.client(3, &conflicts),
            self.client(4, &conflicts),
            self.client(5, &conflicts),
            self.client(6, &conflicts),
            self.client(7, &conflicts),
        );
        assert!(conflicts.into_inner() > 0);
        assert_eq!(self.state().await, (70, 30, 9));

        // Outside a transaction the same Statement has no connection to use.
        let outside = ask(&self.journal, TransferResult::default()).await;
        assert!(
            outside.detail.contains("only inside a Transaction"),
            "{outside:?}"
        );
        assert_eq!(self.state().await, (70, 30, 9));

        let open: i64 = sqlx::query_scalar(
            "SELECT count(*) FROM pg_stat_activity
             WHERE datname = current_database() AND state LIKE 'idle in transaction%'",
        )
        .fetch_one(&self.observer)
        .await
        .unwrap();
        assert_eq!(open, 0);
    }
}

#[tokio::test(flavor = "multi_thread", worker_threads = 4)]
async fn transfers() -> Result<(), Box<dyn Error>> {
    let Ok(dsn) = std::env::var("SA_TRANSACTION_PG_DSN") else {
        eprintln!("skipped: set SA_TRANSACTION_PG_DSN to a disposable PostgreSQL");
        return Ok(());
    };
    let metrics = Metrics::noop();
    let loader = ConfigLoader::load(
        None::<String>,
        None::<String>,
        Config::default(),
        &metrics,
        "TransferWorker",
    )?;
    let config = loader.current();
    let environment = RuntimeEnvironment::with_metrics(CallSemantics::FunctionCall, metrics);
    environment.publish_runtime_config(loader.runtime_config())?;
    let context = MessageContext::new();
    let service = Service::new(context.clone(), &config, environment, loader).await?;
    let transfers = Transfers {
        money: service.get_transfer_money_substream(),
        journal: service.get_journal_substream(),
        observer: sqlx::PgPool::connect(&dsn).await?,
    };
    let running = tokio::spawn(async move {
        service
            .run(context)
            .await
            .map_err(|error| error.to_string())
    });
    while tokio::net::TcpStream::connect("127.0.0.1:8080")
        .await
        .is_err()
    {
        assert!(!running.is_finished(), "the service stopped during startup");
        tokio::time::sleep(Duration::from_millis(50)).await;
    }
    tokio::time::timeout(Duration::from_secs(90), transfers.check()).await?;
    transfers.observer.close().await;
    // The generated service stops on a signal.
    let id = std::process::id().to_string();
    assert!(
        std::process::Command::new("kill")
            .args(["-TERM", &id])
            .status()?
            .success()
    );
    tokio::time::timeout(Duration::from_secs(10), running).await???;
    Ok(())
}
