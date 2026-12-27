import assert from "node:assert/strict";
import { test } from "node:test";

import {
  MessageContext,
  TransactionConflict,
  TransactionDecision,
  type Stream
} from "@gorundebug/tsservicelib/runtime/graph";

import { RunTransfer } from "#internal/functions/run-transfer.js";
import type { TransferResult } from "#internal/types/index.generated.js";

await test("a completed result is not an answer when the commit fails", async () => {
  const completed = { kind: "completed", requestId: "one", balance: 1, detail: "" } as const;
  const decisions: TransactionDecision[] = [];
  const answers: TransferResult[] = [];
  const run = new RunTransfer({
    async consume(context, _value, collector) {
      decisions.push(await collector.out(context, completed));
      throw new TransactionConflict("Transfer");
    }
  });
  const value = { requestId: "one", source: "a", destination: "b", amount: 1 };
  await run.process(new MessageContext(), {} as Stream, value, {
    out: (_context, answer) => {
      answers.push(answer);
    }
  });
  assert.deepEqual(decisions, [TransactionDecision.Commit]);
  assert.deepEqual(
    answers.map(({ kind, requestId }) => [kind, requestId]),
    [["failed", "one"]]
  );
});
