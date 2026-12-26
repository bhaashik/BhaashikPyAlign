import test from "node:test";
import assert from "node:assert/strict";
import {
  parse,
  project,
  change,
  approved,
} from "../src/bhaashik/align/review/model.mjs";

test("correct, save and reopen without leaking rejected records or stale links", () => {
  const p = project([
    {
      id: "1",
      source: "go go",
      target: "जा",
      links: [[0, null]],
      document_id: "doc",
    },
    { source: "two", target: "" },
  ]);
  change(p, 0, "Approved", "A");
  change(p, 0, "Edit", "B", {
    source: ["go go"],
    target: ["जाओ जाओ"],
    note: "repeat",
  });
  assert.equal(approved(p), "");
  change(p, 0, "Approved", "B");
  assert.throws(() => change(p, 1, "Approved", "A"));
  change(p, 1, "Rejected", "A");
  const copy = parse(JSON.stringify(p));
  assert.equal(copy.originals[0].target, "जा");
  assert.equal(copy.history[1].actor, "B");
  assert.deepEqual(JSON.parse(approved(copy)), {
    id: "1",
    source: "go go",
    target: "जाओ जाओ",
    document_id: "doc",
  });
});
test("split, insert, redistribute, swap and merge", () => {
  const p = parse("a b\tx y\nc\t", true);
  for (const side of ["source", "target"])
    change(p, 0, "Split", "R", { side, index: 0, offset: 1 });
  change(p, 0, "Insert", "R");
  for (const side of ["source", "target"]) change(p, 0, "Move " + side, "R");
  change(p, 1, "Approved", "R");
  change(p, 0, "Swap", "R");
  assert.equal(p.rows[1].status, "Pending");
  assert.equal(p.rows[1].target[0].text, "x");
  change(p, 0, "Merge", "R");
  assert.equal(p.rows[0].source.length, 2);
  assert.equal(p.rows[1].target.length, 0);
  assert.deepEqual(parse(JSON.stringify(p)), p);
});
test("reject unsafe joins and invalid input", () => {
  const p = project(
    ["a", "b"].map((document_id) => ({
      source: "A",
      target: "B",
      document_id,
    })),
  );
  for (const a of ["Swap", "Merge", "Move target"])
    assert.throws(() => change(p, 0, a, "A"));
  assert.equal(p.history.length, 0);
  assert.throws(() => project([{ id: "a" }, { id: "a" }]));
  assert.throws(() => project([{ source_lang: "boo" }]));
  assert.throws(() => parse("only one column", true));
});
