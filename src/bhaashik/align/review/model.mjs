export const sides = ["source", "target"];
export const statuses = ["Pending", "Approved", "Flagged", "Rejected"];
const format = "bhaashik.review/1";
const metadata = [
  "source_lang",
  "target_lang",
  "document_id",
  "license",
  "domain",
  "provenance",
];
function check(ok, message) {
  if (!ok) throw Error(message);
}
const string = (x) => typeof x === "string";
export const complete = (r) =>
  sides.every((k) => r[k].length && r[k].every((s) => s.text.trim()));
const compatible = (a, b) =>
  metadata.every((k) => JSON.stringify(a[k]) === JSON.stringify(b[k]));

export function project(originals, predictions = false) {
  const rows = originals.map((o, i) => {
    const id = o.id ?? String(i + 1);
    const r = { id, origin: id, status: "Pending", note: "", reviewer: "" };
    for (const k of sides) {
      const text = predictions && k === "target" ? o.prediction : (o[k] ?? "");
      check(string(text), "Expected text at row " + (i + 1));
      r[k] = text ? [{ origin: id, text }] : [];
    }
    if (!predictions && o.links !== undefined) {
      check(Array.isArray(o.links), "Expected word links");
      // Legacy JSON can explicitly mark unaligned words using null.
      r.links = o.links.filter((link) => {
        if (!Array.isArray(link) || link.length !== 2 || !link.includes(null))
          return true;
        check(
          link.some(Number.isInteger) &&
            link.every(
              (x, i) =>
                x === null ||
                (Number.isInteger(x) &&
                  x >= 0 &&
                  x < tokens(r, sides[i]).length),
            ),
          "Invalid NULL link",
        );
        return false;
      });
    }
    return r;
  });
  return validate({ format, originals, rows, history: [] });
}
function validate(p) {
  check(
    p.format === format && p.rows.length && Array.isArray(p.history),
    "Invalid review project",
  );
  check(
    Array.isArray(p.rows) &&
      Array.isArray(p.originals) &&
      p.history.every(
        (h) =>
          Array.isArray(h.before) &&
          Array.isArray(h.after) &&
          [...h.before, ...h.after].every((x) => string(x?.id)),
      ),
    "Invalid history or records",
  );
  const originals = new Map();
  for (const [i, o] of p.originals.entries()) {
    const id = o.id ?? String(i + 1);
    check(
      string(id) && id.trim() && !originals.has(id),
      "Missing or duplicate ID at row " + (i + 1),
    );
    for (const key of ["document_id", "domain"])
      if (key in o) check(string(o[key]) && o[key].trim(), "Invalid " + key);
    if (o.source_lang != null || o.target_lang != null)
      check(
        sides.every((k) => /^[a-z]{3}_[A-Z][a-z]{3}$/.test(o[k + "_lang"])),
        "Supply both language tags, e.g. bho_Deva and hin_Deva",
      );
    originals.set(id, o);
  }
  const ids = new Set();
  for (const r of p.rows) {
    const o = originals.get(r.origin);
    check(
      o &&
        string(r.id) &&
        r.id.trim() &&
        !ids.has(r.id) &&
        statuses.includes(r.status) &&
        string(r.note) &&
        string(r.reviewer),
      "Invalid review row",
    );
    ids.add(r.id);
    if (r.links !== undefined) validateLinks(r, r.links);
    if (r.wordsApproved !== undefined)
      check(
        typeof r.wordsApproved === "boolean" &&
          (!r.wordsApproved ||
            (r.status === "Approved" && Array.isArray(r.links))),
        "Invalid word decision",
      );
    for (const k of sides)
      check(
        Array.isArray(r[k]) &&
          r[k].every(
            (s) =>
              string(s.text) &&
              originals.has(s.origin) &&
              compatible(o, originals.get(s.origin)),
          ),
        "Invalid segment or incompatible metadata",
      );
    check(
      r.status !== "Approved" || complete(r),
      "Approved rows require both sides",
    );
  }
  return p;
}
export function parse(text, tsv = false) {
  if (!tsv && text.trimStart().startsWith("# Sentence pair"))
    return readA3(text);
  const lines = text.trimStart().startsWith("{") && !tsv ? text : null;
  if (lines) {
    let obj;
    try {
      obj = JSON.parse(lines);
    } catch {}
    if (obj?.format === format) return validate(obj);
  }
  return project(
    text
      .replace(/^\uFEFF/, "")
      .split(/\r?\n/)
      .filter((l) => l.trim())
      .map((l, i) => {
        if (tsv) {
          const a = l.split("\t");
          check(a.length === 2, "Expected two TSV columns at row " + (i + 1));
          return { source: a[0], target: a[1] };
        }
        const o = JSON.parse(l);
        check(
          o && ("source" in o || "target" in o),
          "Expected source or target at row " + (i + 1),
        );
        return o;
      }),
  );
}

// A transaction replaces only the affected window. Keep before/after snapshots for audit.
export function change(p, i, action, actor, values = {}) {
  const paired = ["Merge", "Swap", "Move source", "Move target"].includes(
    action,
  );
  const before = p.rows.slice(i, i + (paired ? 2 : 1));
  const after = structuredClone(before);
  const [a, b] = after;
  if (paired) {
    check(b, "No following pair");
    const original = (r) =>
      p.originals.find((o, j) => (o.id ?? String(j + 1)) === r.origin);
    check(
      compatible(original(a), original(b)),
      "Document, languages or provenance differ",
    );
  }
  if (action === "Link") {
    const link = values.link;
    validateLinks(a, [link]);
    a.links ??= [];
    const index = a.links.findIndex(([s, t]) => s === link[0] && t === link[1]);
    if (index < 0) a.links.push(link);
    else a.links.splice(index, 1);
  } else if (action === "Approve words") {
    check(complete(a), "Supply both texts before approval");
    a.links ??= [];
    a.wordsApproved = true;
  } else if (action === "Edit") {
    for (const k of sides)
      a[k] = values[k]
        .map((text, j) => ({ origin: a[k][j]?.origin ?? a.origin, text }))
        .filter((s, _, all) => all.length > 1 || s.text !== "");
    a.note = values.note;
    if (JSON.stringify(a) === JSON.stringify(before[0])) return;
  } else if (action === "Merge") {
    for (const k of sides) a[k].push(...b[k]);
    a.note = [a.note, b.note].filter(Boolean).join("\n");
    after.pop();
  } else if (action === "Swap") {
    [a.target, b.target] = [b.target, a.target];
  } else if (action.startsWith("Move ")) {
    const k = action.split(" ")[1];
    check(a[k]?.length, "No segment to move");
    b[k].unshift(a[k].pop());
  } else if (action === "Split") {
    const { side, index, offset } = values;
    check(sides.includes(side), "Place the cursor between two sentences");
    const items = a[side],
      s = items[index];
    check(
      s && s.text.slice(0, offset).trim() && s.text.slice(offset).trim(),
      "Place the cursor between two sentences",
    );
    items.splice(index + 1, 0, { ...s, text: s.text.slice(offset) });
    s.text = s.text.slice(0, offset);
  } else if (action === "Insert") {
    let id;
    do {
      id = a.id + "-" + crypto.randomUUID();
    } while (p.rows.some((r) => r.id === id));
    after.push({ id, origin: a.origin, source: [], target: [], note: "" });
  } else {
    check(statuses.includes(action), "Unknown action");
    check(
      action !== "Approved" || complete(a),
      "Supply both texts before approval",
    );
  }
  for (const r of after) {
    const prior = before.find((x) => x.id === r.id);
    if (
      prior &&
      sides.some((k) => JSON.stringify(prior[k]) !== JSON.stringify(r[k]))
    )
      delete r.links;
    if (action !== "Approve words") delete r.wordsApproved;
    r.status =
      action === "Approve words"
        ? "Approved"
        : statuses.includes(action)
          ? action
          : "Pending";
    r.reviewer = actor.trim() || "Anonymous";
  }
  p.history.push({
    time: new Date().toISOString(),
    actor: a.reviewer,
    action,
    before,
    after: structuredClone(after),
  });
  p.rows.splice(i, before.length, ...after);
}
export function approved(p) {
  validate(p);
  const records = new Map(
    p.originals.map((o, i) => [o.id ?? String(i + 1), o]),
  );
  return p.rows
    .filter((r) => r.status === "Approved")
    .map((r) => {
      const out = { id: r.id },
        o = records.get(r.origin);
      for (const k of sides) out[k] = r[k].map((s) => s.text.trim()).join(" ");
      for (const k of metadata) if (o[k] != null) out[k] = o[k];
      return JSON.stringify(out);
    })
    .join("\n");
}

// Position, never spelling, identifies a token within one row revision.
export function tokens(row, side) {
  return row[side].flatMap((s) => s.text.match(/\S+/gu) ?? []);
}
function validateLinks(row, links) {
  const [n, m] = sides.map((k) => tokens(row, k).length);
  check(Array.isArray(links), "Expected a list of word links");
  const seen = new Set();
  for (const link of links) {
    check(
      Array.isArray(link) &&
        link.length === 2 &&
        link.every(Number.isInteger) &&
        link[0] >= 0 &&
        link[0] < n &&
        link[1] >= 0 &&
        link[1] < m &&
        !seen.has(String(link)),
      "Invalid or duplicate word link in " + row.id,
    );
    seen.add(String(link));
  }
}
function readA3(text) {
  const lines = text
    .trim()
    .split(/\r?\n/)
    .filter((l) => l.trim());
  check(lines.length % 3 === 0, "Incomplete A3 record");
  const records = [];
  for (let i = 0; i < lines.length; i += 3) {
    const [header, target, groups] = lines.slice(i, i + 3);
    const meta = header
      .trim()
      .match(
        /^# Sentence pair \((\d+)\) source length (\d+) target length (\d+) alignment score\s*:\s*\S+$/,
      );
    const pattern = /(\S+)\s+\(\{([\s\d]*)\}\)/g;
    const entries = [...groups.matchAll(pattern)];
    const message = "Invalid explicit-NULL A3 record " + (i / 3 + 1);
    check(
      meta &&
        entries[0]?.[1] === "NULL" &&
        !groups.replace(pattern, "").trim() &&
        entries.length === Number(meta[2]) + 1 &&
        target.trim().split(/\s+/).length === Number(meta[3]),
      message,
    );
    const links = [],
      missing = new Set(),
      linked = new Set();
    entries.forEach((entry, s) => {
      for (const index of entry[2].match(/\d+/g) ?? []) {
        const j = Number(index) - 1;
        check(j >= 0 && j < Number(meta[3]), message);
        if (s === 0) missing.add(j);
        else {
          links.push([s - 1, j]);
          linked.add(j);
        }
      }
    });
    for (let j = 0; j < Number(meta[3]); j++)
      check(missing.has(j) !== linked.has(j), message + " (NULL coverage)");
    records.push({
      id: meta[1],
      source: entries
        .slice(1)
        .map((e) => e[1])
        .join(" "),
      target,
      links,
      header,
    });
  }
  return project(records);
}
export function approvedA3(p) {
  validate(p);
  return p.rows
    .filter((r) => r.status === "Approved" && r.wordsApproved)
    .map((r, i) => {
      const [src, tgt] = sides.map((k) => tokens(r, k));
      const groups = src.map(() => []),
        missing = new Set(tgt.map((_, j) => j + 1));
      for (const [s, t] of r.links) {
        groups[s].push(t + 1);
        missing.delete(t + 1);
      }
      const positions = [[...missing], ...groups];
      const line = ["NULL", ...src]
        .map(
          (word, j) =>
            word +
            " ({ " +
            positions[j].sort((a, b) => a - b).join(" ") +
            " })",
        )
        .join(" ");
      return (
        "# Sentence pair (" +
        (i + 1) +
        ") source length " +
        src.length +
        " target length " +
        tgt.length +
        " alignment score : 1.000000\n" +
        tgt.join(" ") +
        "\n" +
        line +
        "\n"
      );
    })
    .join("");
}
