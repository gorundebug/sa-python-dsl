import assert from "node:assert/strict";
import test from "node:test";
import { FunctionCollector, MessageContext, noopLogger, type Stream } from "@gorundebug/tsservicelib/runtime/graph";
import { CountConfirmationTriple } from "#internal/functions/count-confirmation-triple.js";

void test("triple waits for every confirmation", async () => {
  const handler = new CountConfirmationTriple(noopLogger);
  const context = new MessageContext();
  const stream: Stream = { id: 1, name: "Triple", transformationName: "MultiJoin", runtimeEnvironment: () => { throw new Error("unexpected environment access"); } };
  const counts: bigint[] = [];
  const out = new FunctionCollector<bigint>((_context, value) => { counts.push(value); });
  assert.equal(await handler.multiJoin(context, stream, "order", [["order"], [], ["order"]], out, undefined), false);
  assert.deepEqual(counts, []);
  assert.equal(await handler.multiJoin(context, stream, "order", [["order"], ["order"], ["order"]], out, undefined), true);
  assert.equal(await handler.multiJoin(context, stream, "order", [[]], out, new Error("storage unavailable")), true);
  assert.deepEqual(counts, [3n, 0n]);
});
