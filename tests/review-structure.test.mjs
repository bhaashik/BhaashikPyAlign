import test from "node:test";
import assert from "node:assert/strict";
import {
  parse,
  project,
  change,
  approved,
  approvedA3,
  approvedPharaoh,
  importLinks,
  restore,
  tokens,
} from "../src/bhaashik/align/review/model.mjs";
const sample = () =>
  project([
    {
      id: "p",
      source: "go go home",
      target: "a b c",
      links: [
        [0, 1],
        [1, 0],
        [2, 2],
      ],
    },
  ]);
const round = (p) => parse(JSON.stringify(p));
const decide = (p, level, status = "Approved") =>
  change(p, 0, "Decide", "A", { level, status }, "verify");
const edit = (p, source) =>
  change(p, 0, "Edit", "T", { source: [source], target: ["a b c"] }, "text");
const structure = (p, action, options = {}) =>
  change(
    p,
    0,
    action,
    "S",
    { side: "source", index: 0, ...options },
    "structure",
  );

test("verification locks edits and links, including undo and redo", () => {
  const p = sample();
  for (const action of [
    "Merge",
    "Split token",
    "Edit",
    "Link",
    "Remove row",
    "Insert",
  ])
    assert.throws(
      () => change(p, 0, action, "V", {}, "verify"),
      /editing mode/,
    );
  assert.equal(p.history.length, 0);
  structure(p, "Insert");
  assert.throws(() => restore(p, "undo", "V"));
  restore(p, "undo", "S", "structure");
  assert.throws(() => restore(p, "redo", "T", "text"));
  restore(p, "redo", "S", "structure");
  assert.equal(p.rows.length, 2);
});
test("decisions are independent, notes never change them and links only reopen word review", () => {
  const p = sample();
  decide(p, "word");
  assert.ok(approvedA3(p));
  assert.equal(approved(p), "");
  for (const level of ["translation", "sentence", "tokenization"])
    decide(p, level);
  change(p, 0, "Note", "A", { note: "comment" }, "verify");
  assert.ok(approvedA3(p) && approved(p));
  change(p, 0, "Link", "B", { link: [0, 1] }, "links");
  assert.equal(approvedA3(p), "");
  assert.ok(approved(p));
  assert.equal(p.rows[0].decisions.tokenization, "Approved");
  decide(p, "sentence", "Rejected");
  assert.equal(approved(p), "");
});
test("annotated edits retain unique unaffected links and remove ambiguous repeats", () => {
  const p = sample();
  decide(p, "word");
  const last = p.rows[0].source[0].units[2].id;
  edit(p, "go home");
  assert.deepEqual(p.rows[0].links, [[1, 2]]);
  assert.equal(p.rows[0].source[0].units[1].id, last);
  assert.equal(approvedA3(p), "");
  const q = round(p);
  restore(q, "undo", "T", "text");
  assert.ok(approvedA3(q));
  restore(q, "redo", "T", "text");
  assert.deepEqual(q.rows, p.rows);
  edit(q, "please go home");
  assert.deepEqual(q.rows[0].links, [[2, 2]]);
  assert.equal(q.originals[0].source, "go go home");
});
test("explicit token operations preserve IDs, text offsets, links and adjacency", () => {
  const p = sample();
  structure(p, "Insert token", { text: "now" });
  assert.deepEqual(p.rows[0].links, [
    [0, 1],
    [2, 0],
    [3, 2],
  ]);
  structure(p, "Move token");
  structure(p, "Remove token");
  structure(p, "Edit token", { text: "stay" });
  assert.deepEqual(p.rows[0].links, [
    [1, 0],
    [2, 2],
  ]);
  structure(p, "Split token", { offset: 2 });
  assert.equal(p.rows[0].source[0].text, "stay go home");
  assert.deepEqual(tokens(p.rows[0], "source"), ["st", "ay", "go", "home"]);
  structure(p, "Join tokens");
  assert.deepEqual(tokens(round(p).rows[0], "source"), ["stay", "go", "home"]);
  structure(p, "Join tokens");
  assert.equal(p.rows[0].source[0].text, "staygo home");
  assert.deepEqual(p.rows[0].links, [[1, 2]]);
});
test("segment operations, grouped pairs and removal are reversible", () => {
  const p = sample();
  const original = structuredClone(p.rows);
  structure(p, "Split", { offset: 3 });
  structure(p, "Insert segment", { text: "another" });
  structure(p, "Move segment", { index: 1 });
  structure(p, "Remove segment", { index: 2 });
  structure(p, "Join segments");
  assert.deepEqual(p.rows[0].links, original[0].links);
  structure(p, "Insert");
  structure(p, "Move target");
  assert.equal(p.rows[0].links, undefined);
  structure(p, "Merge");
  structure(p, "Insert");
  structure(p, "Remove row");
  const saved = round(p);
  while (saved.undo.length) restore(saved, "undo", "S", "structure");
  assert.deepEqual(saved.rows, original);
  while (saved.redo.length) restore(saved, "redo", "S", "structure");
  assert.deepEqual(saved.rows, p.rows);
});
test("no partial writes after malformed token, history, link or grapheme changes", () => {
  const p = project([{ source: "किसान", target: "farmer", links: [[0, 0]] }]);
  const initial = JSON.stringify(p);
  assert.throws(() => structure(p, "Split token", { offset: 1 }));
  assert.throws(() => structure(p, "Remove token"));
  assert.equal(JSON.stringify(p), initial);
  for (const corrupt of [
    (r) => (r.source[0].text = "different"),
    (r) => r.source[0].units[0].end++,
    (r) => (r.target[0].units[0].id = r.source[0].units[0].id),
    (r) => r.linkIds[0].reverse(),
    (r) => (r.status = "Approved"),
  ]) {
    const q = round(p);
    corrupt(q.rows[0]);
    assert.throws(() => round(q));
  }
});
test("legacy review migration keeps old history, approvals and reference metadata", () => {
  const o = { id: "old", source: "go", target: "जा" };
  const r = {
    id: "old",
    origin: "old",
    source: [{ origin: "old", text: "go" }],
    target: [{ origin: "old", text: "जा" }],
    status: "Approved",
    wordsApproved: true,
    links: [[0, 0]],
    note: "done",
    reviewer: "M",
  };
  const p = parse(
    JSON.stringify({
      format: "bhaashik.review/1",
      rows: [r],
      originals: [o],
      history: [{ before: [r], after: [r] }],
    }),
  );
  assert.deepEqual(JSON.parse(approved(p)), o);
  assert.ok(approvedA3(p));
  assert.equal(round(p).history.length, 1);
});
test("Pharaoh import is atomic, preserves null lines and supports EmbedAlign triples", () => {
  const p = parse("go go\tx y\t0-1 1-0\nnext\tother\t\n", true);
  const original = JSON.stringify(p);
  assert.throws(() => importLinks(p, "0-1\n2-0", "R", "links"));
  assert.equal(JSON.stringify(p), original);
  importLinks(p, "0-0 1-1\n\n", "R", "links");
  for (let i = 0; i < 2; i++) change(p, i, "Approve words", "R");
  assert.equal(approvedPharaoh(p), "0-0 1-1\n\n");
  assert.deepEqual(
    parse(approvedPharaoh(p, true), true).rows.map((r) => r.links),
    [
      [
        [0, 0],
        [1, 1],
      ],
      [],
    ],
  );
});

test("overlapping runs cannot reassign a repeated token on insertion or deletion", () => {
  for (const text of ["go go home", "go go go go home"]) {
    const p = project([
      {
        source: "go go go home",
        target: "a b c",
        links: [
          [0, 0],
          [1, 1],
          [2, 1],
          [3, 2],
        ],
      },
    ]);
    edit(p, text);
    assert.deepEqual(p.rows[0].links, [[text.split(" ").length - 1, 2]]);
  }
});
test("identical target text from different pairs does not carry over a decision", () => {
  const p = parse("hello\tworld\nhello\tworld", true);
  change(p, 0, "Approved", "R");
  structure(p, "Swap");
  assert.equal(approved(p), "");
});
test("subword boundaries survive project reload, MT preserves original spacing and A3 uses the tokens", () => {
  const p = project([
    { source: "घर।  जाओ", target: "go home", links: [[1, 0]] },
  ]);
  change(p, 0, "Approved", "A");
  structure(p, "Split token", { offset: 2 });
  decide(p, "word");
  assert.equal(JSON.parse(approved(round(p))).source, "घर।  जाओ");
  assert.deepEqual(parse(approvedA3(p)).rows[0].links, [[2, 0]]);
  assert.equal(approvedPharaoh(p, true), "घर । जाओ\tgo home\t2-0\n");
});

test("parallel proposal identities survive review without reserving unrelated metadata", () => {
  const legacy = { source: "yes", target: "oui", parallel: true };
  assert.deepEqual(round(project([legacy])).originals, [legacy]);
  const s = {
    id: "stable",
    document_id: "d",
    raw: "yes",
    text: "yes",
    start: 0,
    end: 3,
  };
  const info = {
    format: "bhaashik.parallel/1",
    method: "line",
    flags: ["unmatched"],
    corpus: "demo",
    source: [s],
    target: [],
    score: null,
  };
  const make = () =>
    project([{ source: "yes", document_id: "d", parallel: info }]);
  assert.equal(round(make()).rows[0].source[0].id, "stable");
  s.end = 4;
  assert.throws(make, /Invalid proposal segment/);
  s.end = 3;
  s.raw = s.text = "new";
  assert.throws(make, /Proposal text mismatch/);
});
