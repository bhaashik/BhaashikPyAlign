import { test } from "node:test";
import assert from "node:assert/strict";
import {
  sample,
  fit,
  resume,
} from "../src/bhaashik/align/review/calibrate.mjs";
const data = Array.from({ length: 12 }, (_, i) =>
  JSON.stringify({
    id: String(i),
    document_id: "doc",
    source: "ई बा",
    target: "यह है",
    source_lang: i < 6 ? "bho_Deva" : "mai_Deva",
    target_lang: "hin_Deva",
    parallel: {
      direction: {
        method: "markers-v1",
        source_vote: 2,
        target_vote: 2,
        label: "expected",
      },
    },
  }),
).join("\n");
test("balanced deterministic sample and atomic label resume", () => {
  const rows = sample(data, 2);
  assert.equal(rows.length, 4);
  assert.deepEqual(rows, sample(data, 2));
  assert.ok(!rows[0].label);
  assert.throws(() => sample(data + "\n" + data, 1));
  assert.throws(() => fit(rows, 1, 0.95));
  const lines = rows.map((r) => JSON.stringify({ ...r, label: "expected" }));
  assert.throws(() => resume(rows, lines.concat(lines[0]).join("\n")));
  assert.ok(!rows[0].label);
  resume(rows, lines.join("\n"));
  assert.equal(fit(rows, 2, 1).pairs["bho-hin"].threshold, 4);
  assert.equal(fit(rows, 3, 1).pairs["mai-hin"].threshold, null);
});
test("abstain on a precision miss and include reverse votes", () => {
  const group = [
    {
      source_lang: "mag",
      target_lang: "hin",
      votes: [-2, -2],
      label: "reversed",
    },
    { source_lang: "mag", target_lang: "hin", votes: [1, 1], label: "mixed" },
  ];
  assert.equal(fit(group, 1, 0.95).pairs["mag-hin"].threshold, 4);
  assert.equal(fit(group, 2, 0.95).pairs["mag-hin"].threshold, null);
});
