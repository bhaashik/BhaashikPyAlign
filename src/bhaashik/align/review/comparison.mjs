import { sides } from "./model.mjs";
// Project data has already passed JSON parsing and model validation.
export function equal(a, b) {
  if (a === b) return true;
  if (
    !a ||
    !b ||
    typeof a !== "object" ||
    typeof b !== "object" ||
    Array.isArray(a) !== Array.isArray(b)
  )
    return false;
  const keys = Object.keys(a);
  return (
    keys.length === Object.keys(b).length &&
    keys.every((k) => Object.hasOwn(b, k) && equal(a[k], b[k]))
  );
}
function byOrigin(project, words) {
  const result = new Map(
    project.originals.map((o, i) => [o.id ?? String(i + 1), []]),
  );
  for (const r of project.rows) {
    const origins = new Set([
      r.origin,
      ...sides.flatMap((k) => r[k].map((s) => s.origin)),
    ]);
    const row = {
      translation: r.decisions.translation,
      sentence: r.decisions.sentence,
    };
    for (const k of sides)
      row[k] = r[k].map((s) => ({
        origin: s.origin,
        text: s.text,
        ...(words
          ? { tokens: s.units.map((u) => [u.text, u.start, u.end]) }
          : {}),
      }));
    if (words) {
      row.word = r.decisions.word;
      row.links = (r.links ?? [])
        .map((pair) => [...pair])
        .sort((a, b) => a[0] - b[0] || a[1] - b[1]);
    }
    for (const id of origins) {
      if (!result.has(id)) throw Error("Missing segment origin");
      result
        .get(id)
        .push({ id: r.id, reviewer: r.reviewer, note: r.note, row });
    }
  }
  return result;
}
export function compare(a, b, words = false) {
  if (!equal(a.originals, b.originals))
    throw Error("Reviewers must start from the same frozen proposals");
  const left = byOrigin(a, words),
    right = byOrigin(b, words),
    issues = [];
  const levels = words
    ? ["translation", "sentence", "word"]
    : ["translation", "sentence"];
  for (const [origin, first] of left) {
    const second = right.get(origin);
    const reasons = [];
    if (!first.length || !second.length) reasons.push("removed");
    if (
      [...first, ...second].some(({ row }) =>
        levels.some((k) => ["Pending", "Flagged"].includes(row[k])),
      )
    )
      reasons.push("unresolved");
    if (first.length !== second.length) reasons.push("row-count");
    for (const key of [...levels, ...sides, ...(words ? ["links"] : [])]) {
      if (
        !equal(
          first.map((x) => x.row[key]),
          second.map((x) => x.row[key]),
        )
      )
        reasons.push(key);
    }
    if (reasons.length) issues.push({ origin, reasons, first, second });
  }
  return { origins: left.size, words, issues };
}
