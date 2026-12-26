// Offline companion to the browser. Run through bhaashik-parallel finalize.
import { readFileSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { parse, approved } from "./model.mjs";
const dir = process.argv[2];
const p = parse(readFileSync(join(dir, "review.json"), "utf8"));
const write = (file, text) =>
  writeFileSync(join(dir, file), text, { flag: "wx" });
const lines = (name, rows) =>
  write(name + ".jsonl", rows.map((x) => JSON.stringify(x) + "\n").join(""));
const counts = { originals: p.originals.length, rows: p.rows.length };
const mt = approved(p);
write("approved.jsonl", mt ? mt + "\n" : "");
lines("sentence-reviewed", p.rows);
lines("sentence-proposals", p.originals);
lines("revisions", p.history);
for (const status of ["Approved", "Rejected", "Flagged", "Pending"]) {
  const rows = p.rows.filter((r) => r.status === status);
  const key = status.toLowerCase();
  counts[key] = rows.length;
  if (status !== "Approved") lines(key, rows);
}
const unmatched = p.rows.filter(
  (r) =>
    !r.source.some((s) => s.text.trim()) ||
    !r.target.some((s) => s.text.trim()),
);
counts.unmatched = unmatched.length;
lines("unmatched", unmatched);
write("counts.json", JSON.stringify(counts) + "\n");
