import assert from "node:assert/strict";
import { test } from "node:test";
import { MessageContext, TransactionCollectorFunc, TransactionDecision, type Transaction } from "@gorundebug/tsservicelib/runtime/graph";
import { Service } from "#internal/app/service.js";
import type { AccountIdentifier, BalanceSnapshot } from "#internal/types/index.generated.js";

await test("read-only isolation modes use the transaction's native connection", {
  timeout: 60000, skip: process.env["SA_SNAPSHOT_LIVE"] !== "1",
}, async () => {
  const service = new Service();
  const running = service.run([]);
  try {
    const ready = async (): Promise<void> => {
      for (let attempt = 0; attempt < 100; ++attempt) {
        if (await fetch("http://127.0.0.1:8080/health/ready").then(response => response.ok, () => false)) return;
        await new Promise(resolve => setTimeout(resolve, 100));
      }
      throw new Error("snapshot service did not start");
    };
    await Promise.race([ready(), running]);
    const cases: [Transaction<AccountIdentifier, BalanceSnapshot>, string][] = [
      [service.getReadCommittedBalanceTransaction(), "read committed"],
      [service.getRepeatableReadBalanceTransaction(), "repeatable read"],
    ];
    for (const [entry, isolation] of cases) {
      for (const accountId of ["a", "a' OR 1=1 --"]) {
        const answers: BalanceSnapshot[] = [];
        await entry.consume(new MessageContext().bounded(10000), accountId,
          new TransactionCollectorFunc((_context, result) => {
            answers.push(result);
            return result.failure ? TransactionDecision.Rollback : TransactionDecision.Commit;
          }));
        assert.deepEqual(answers, [{accountId, found: accountId === "a", balance: accountId === "a" ? 125n : 0n, isolation, readOnly: true, failure: ""}]);
      }
    }
  } finally {
    process.emit("SIGTERM");
    await running;
  }
});
