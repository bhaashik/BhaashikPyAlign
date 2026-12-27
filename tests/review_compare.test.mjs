import { test } from "node:test";
import assert from "node:assert/strict";
import { project, change } from "../src/bhaashik/align/review/model.mjs";
import { compare } from "../src/bhaashik/align/review/compare.mjs";
test("independent reviews and optional word comparison", () => {
  const make = () => project([{ id: "x", source: "a b", target: "c d" }]);
  const a = make(),
    b = make();
  assert.deepEqual(compare(a, b).issues[0].reasons, ["unresolved"]);
  for (const [p, name] of [
    [a, "A"],
    [b, "B"],
  ])
    change(p, 0, "Approved", name, {}, "verify");
  assert.equal(compare(a, b).issues.length, 0);
  assert.equal(compare(a, b, true).issues.length, 1);
  change(b, 0, "Rejected", "B", {}, "verify");
  assert.ok(compare(a, b).issues[0].reasons.includes("translation"));
  b.originals[0].source = "changed";
  assert.throws(() => compare(a, b));
});
