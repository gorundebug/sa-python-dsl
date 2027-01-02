import assert from "node:assert/strict";
import { test } from "node:test";
import { MessageContext, SubStreamCollectorFunc, type SubStream } from "@gorundebug/tsservicelib/runtime/graph";
import { Service } from "#internal/app/service.js";
import type { Price } from "#internal/types/index.generated.js";

async function check(entry: SubStream<Price, Price>, value: Price, expected: Price): Promise<void> {
  const answers: Price[] = [];
  await entry.consume(new MessageContext().bounded(5000), value,
    new SubStreamCollectorFunc((_context, result) => { answers.push(result); return true; }));
  assert.deepEqual(answers, [expected]);
}

await test("supplier quotes use the generated group calls", { timeout: 20000 }, async () => {
  const service = new Service();
  const running = service.run([]);
  try {
    const ready = async (): Promise<void> => {
      for (let attempt = 0; attempt < 100; ++attempt) {
        if (await fetch("http://127.0.0.1:8080/health/ready").then(response => response.ok, () => false)) return;
        await new Promise(resolve => setTimeout(resolve, 100));
      }
      throw new Error("quote service did not start");
    };
    await Promise.race([ready(), running]);
    await check(service.getComparePricesSubStream(), 100n, 99n);
    await check(service.getNegotiatePricesSubStream(), 100n, 101n);
    await check(service.getFindAcceptablePriceSubStream(), 100n, 99n);
    await check(service.getFindAcceptablePriceSubStream(), 1n, 0n);
    const references = [12n, 4n, 8n];
    const expanded: Price[] = [];
    await service.getExpandQuoteReferencesSubStream().consume(new MessageContext().bounded(5000), references,
      new SubStreamCollectorFunc((_context, price) => {
        expanded.push(price);
        return expanded.length === references.length;
      }));
    assert.deepEqual(expanded, references);
  } finally {
    process.emit("SIGTERM");
    await running;
  }
});
