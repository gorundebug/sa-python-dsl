import assert from "node:assert/strict";
import { randomUUID } from "node:crypto";
import { test } from "node:test";
import { MessageContext, SubStreamCollectorFunc, type SubStream } from "@gorundebug/tsservicelib/runtime/graph";
import { Service } from "#internal/app/service.js";
import type { ConfirmationCount, ConfirmationReference } from "#internal/types/index.generated.js";

await test("reconcile all confirmation storage and dispatch modes", {
  timeout: 120000, skip: process.env["SA_CONFIRMATION_LIVE"] !== "1",
}, async () => {
  const service = new Service();
  const running = service.run([]);
  try {
    const ready = async (): Promise<void> => {
      for (let attempt = 0; attempt < 100; ++attempt) {
        if (await fetch("http://127.0.0.1:8080/health/ready").then(response => response.ok, () => false)) return;
        await new Promise(resolve => setTimeout(resolve, 100));
      }
      throw new Error("reconciliation service did not start");
    };
    await Promise.race([ready(), running]);
    const cases: [SubStream<ConfirmationReference, ConfirmationCount>, ConfirmationCount[]][] = [
      [service.getBothConfirmationsSubStream(), [2n]],
      [service.getOrderFirstSubStream(), [1n, 2n]],
      [service.getPaymentFirstSubStream(), [1n, 2n]],
      [service.getAnyConfirmationSubStream(), [1n, 2n]],
      [service.getAllConfirmationsSubStream(), [3n]],
      [service.getDiskConfirmationsSubStream(), [3n]],
      [service.getRemoteConfirmationsSubStream(), [3n]],
    ];
    for (const [entry, expected] of cases) {
      for (let attempt = 0; attempt < 3; ++attempt) {
        const answers: ConfirmationCount[] = [];
        await entry.consume(new MessageContext().bounded(10000), randomUUID(),
          new SubStreamCollectorFunc((_context, count) => {
            answers.push(count);
            return count === 0n || count === expected[expected.length - 1];
          }));
        assert.deepEqual(answers, expected);
      }
    }
  } finally {
    process.emit("SIGTERM");
    await running;
  }
});
