/** Run the generated service on a disposable PostgreSQL with schema.sql applied. */
import assert from "node:assert/strict";
import { test } from "node:test";

import {
  MessageContext,
  SubStreamCollectorFunc,
  type SubStream
} from "@gorundebug/tsservicelib/runtime/graph";
import pg from "pg";

import { installCallMakers } from "#internal/app/calls.js";
import { Service } from "#internal/app/service.js";
import type { TransferResult } from "#internal/types/index.generated.js";

const dsn = process.env["SA_TRANSACTION_PG_DSN"];

class LiveService extends Service {
  protected override customMakersInit(): void {
    installCallMakers(this, this.makers);
  }
}

async function ask<T>(entry: SubStream<T, TransferResult>, value: T): Promise<TransferResult> {
  const answers: TransferResult[] = [];
  await entry.consume(
    new MessageContext().bounded(20_000),
    value,
    new SubStreamCollectorFunc((_context, result) => {
      answers.push(result);
      return true;
    })
  );
  const [answer] = answers;
  assert.ok(answer);
  return answer;
}

async function started(): Promise<void> {
  for (let attempt = 0; attempt < 100; attempt++) {
    const ready = await fetch("http://127.0.0.1:8080/health/ready").then(
      ({ ok }) => ok,
      () => false
    );
    if (ready) return;
    await new Promise((resolve) => setTimeout(resolve, 100));
  }
  throw new Error("the service did not start");
}

await test("transfers", { skip: dsn === undefined, timeout: 90_000 }, async () => {
  const service = new LiveService();
  const running = service.run([]);
  const observer = new pg.Client({ connectionString: dsn });
  await observer.connect();
  try {
    await Promise.race([started(), running]);
    await check(service, observer);
  } finally {
    process.emit("SIGTERM");
    await running;
    await observer.end();
  }
});

async function check(service: LiveService, observer: pg.Client): Promise<void> {
  const transfer = async (
    requestId: string,
    source: string,
    destination: string,
    amount: number
  ): Promise<TransferResult> => {
    const value = { requestId, source, destination, amount };
    const answer = await ask(service.getTransferMoneySubStream(), value);
    assert.equal(answer.requestId, requestId);
    return answer;
  };
  const state = async (): Promise<number[]> => {
    const { rows } = await observer.query<{ a: string; b: string; entries: string }>(
      `SELECT (SELECT balance FROM accounts WHERE id = 'a') AS a,
              (SELECT balance FROM accounts WHERE id = 'b') AS b,
              (SELECT count(*) FROM journal) AS entries`
    );
    return rows.flatMap((row) => [Number(row.a), Number(row.b), Number(row.entries)]);
  };
  const refused = async (answer: TransferResult, detail: string): Promise<void> => {
    assert.ok(answer.kind === "failed" && answer.detail.includes(detail), JSON.stringify(answer));
    assert.deepEqual(await state(), [70, 30, 1]);
  };

  await observer.query(
    "INSERT INTO accounts VALUES ('a', 100), ('b', 0), ('full', 9223372036854775807)"
  );
  const first = await transfer("one", "a", "b", 30);
  assert.deepEqual([first.kind, first.balance, first.detail], ["completed", 70, ""]);
  assert.deepEqual(await state(), [70, 30, 1]);

  // Refused before opening, by a handler, by missing data, by the store in the
  // middle of the body, and in a nested SubStream.
  await refused(await transfer("zero", "a", "b", 0), "must be positive");
  await refused(await transfer("two", "a", "b", 71), "insufficient funds");
  await refused(await transfer("three", "a", "nobody", 10), "does not exist");
  await refused(await transfer("four", "a", "full", 10), "out of range");
  await refused(await transfer("one", "a", "b", 10), "duplicate key");

  // Serializable transfers in both directions: a conflict is a failed result
  // that the client repeats, and no money appears or disappears.
  let conflicts = 0;
  const client = async (index: number): Promise<void> => {
    const [source, destination] = index % 2 === 0 ? ["a", "b"] : ["b", "a"];
    for (let attempt = 0; attempt < 200; attempt++) {
      const answer = await transfer(`client-${String(index)}`, source, destination, 1);
      if (answer.kind === "completed") return;
      assert.ok(answer.detail.includes("transaction conflict"), answer.detail);
      conflicts++;
    }
    throw new Error("the client never succeeded");
  };
  await Promise.all(Array.from({ length: 8 }, (_, index) => client(index)));
  assert.ok(conflicts > 0);
  assert.deepEqual(await state(), [70, 30, 9]);

  // Outside a transaction the same Statement has no connection to use.
  const entry = { kind: "completed", requestId: "outside", balance: 0, detail: "" } as const;
  const outside = await ask(service.getJournalSubStream(), entry);
  assert.ok(outside.detail.includes("only inside a Transaction"), outside.detail);
  assert.deepEqual(await state(), [70, 30, 9]);

  const { rows } = await observer.query(
    `SELECT pid FROM pg_stat_activity
     WHERE datname = current_database() AND state LIKE 'idle in transaction%'`
  );
  assert.deepEqual(rows, []);
}
