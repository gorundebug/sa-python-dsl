import assert from "node:assert/strict";
import test from "node:test";
import { FunctionCollector, MessageContext, noopLogger, type Stream } from "@gorundebug/tsservicelib/runtime/graph";
import { CountConfirmationPair } from "#internal/functions/count-confirmation-pair.js";

void test("provisional pair and storage failure", async () => {
  const handler = new CountConfirmationPair(noopLogger);
  const context = new MessageContext();
  const stream: Stream = { id: 1, name: "Pair", transformationName: "Join", runtimeEnvironment: () => { throw new Error("unexpected environment access"); } };
  const counts: bigint[] = [];
  const out = new FunctionCollector<bigint>((_context, value) => { counts.push(value); });
  assert.equal(await handler.join(context, stream, "order", ["order"], [], out, undefined), false);
  assert.equal(await handler.join(context, stream, "order", ["order"], ["order"], out, undefined), true);
  assert.equal(await handler.join(context, stream, "order", [], [], out, new Error("storage unavailable")), true);
  assert.deepEqual(counts, [1n, 2n, 0n]);
});
