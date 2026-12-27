import assert from "node:assert/strict";
import { test } from "node:test";

import { MessageContext, type Stream } from "@gorundebug/tsservicelib/runtime/graph";

import { Record } from "#internal/functions/record.js";
import { failed } from "#internal/types/transfer-result.js";
import type { TransferResult } from "#internal/types/index.generated.js";

await test("the result of Journal is passed on", async () => {
  const answers: TransferResult[] = [];
  const record = new Record({
    async consume(context, _value, collector) {
      await collector.out(context, failed("repeated"));
    }
  });
  await record.process(new MessageContext(), {} as Stream, failed("entry"), {
    out: (_context, answer) => {
      answers.push(answer);
    }
  });
  assert.deepEqual(answers, [failed("repeated")]);
});
