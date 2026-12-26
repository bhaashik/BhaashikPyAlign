import {
  segment,
  verifySegment,
  replaceText,
  units,
  editSegment,
  editToken,
} from "./structure.mjs";
export const sides = ["source", "target"];
export const statuses = ["Pending", "Approved", "Flagged", "Rejected"];
const format = "bhaashik.review/2";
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
// Older MT records can have arbitrary metadata named "parallel".
export function proposal(o) {
  const m = o.parallel;
  if (!string(m?.format) || !m.format.startsWith("bhaashik.parallel/"))
    return null;
  check(
    m.format === "bhaashik.parallel/1" &&
      string(m.corpus) &&
      m.corpus.trim() &&
      ["line", "preserve", "dp"].includes(m.method) &&
      Array.isArray(m.flags) &&
      m.flags.every(string) &&
      (m.score === null || Number.isFinite(m.score)),
    "Invalid or unsupported parallel metadata",
  );
  return m;
}
const compatible = (a, b) =>
  proposal(a)?.corpus === proposal(b)?.corpus &&
  metadata.every((k) => JSON.stringify(a[k]) === JSON.stringify(b[k]));

export function project(originals, predictions = false) {
  const rows = originals.map((o, i) => {
    const id = o.id ?? String(i + 1);
    const r = { id, origin: id, status: "Pending", note: "", reviewer: "" };
    for (const k of sides) {
      const text = predictions && k === "target" ? o.prediction : (o[k] ?? "");
      check(string(text), "Expected text at row " + (i + 1));
      r[k] = text ? [{ origin: id, text }] : [];
      const meta = proposal(o);
      if (meta && !predictions) {
        const parts = meta[k];
        check(Array.isArray(parts), "Invalid parallel proposal " + id);
        const preserve = meta.method === "preserve";
        r[k] = parts.map((part) => {
          check(
            part.document_id === o.document_id &&
              string(part.id) &&
              part.id &&
              string(part.raw) &&
              part.raw.normalize("NFC") === part.text &&
              Number.isInteger(part.start) &&
              part.start >= 0 &&
              part.end === part.start + Array.from(part.raw).length,
            "Invalid proposal segment " + id,
          );
          return {
            origin: id,
            id: part.id,
            text: preserve ? part.text : part.text.trim(),
          };
        });
        check(
          r[k].map((s) => s.text).join(preserve ? "" : " ") === text,
          "Proposal text mismatch " + id,
        );
      }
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
  return initialize({ format, originals, rows, history: [] });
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
  for (const stack of [p.undo, p.redo])
    check(
      Array.isArray(stack) &&
        stack.every(
          (i) => Number.isInteger(i) && i >= 0 && i < p.history.length,
        ),
      "Invalid history stack",
    );
  const objectIds = new Set();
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
    for (const side of sides)
      for (const s of r[side]) verifySegment(s, objectIds);
    check(
      levels.every((k) => statuses.includes(r.decisions[k])),
      "Invalid decisions",
    );
    const derived = { ...r };
    summary(derived);
    check(
      derived.status === r.status &&
        derived.wordsApproved === r.wordsApproved &&
        (!r.wordsApproved || Array.isArray(r.links)),
      "Inconsistent approval",
    );
    check(
      !Object.values(r.decisions).includes("Approved") || complete(r),
      "Approval requires both texts",
    );
    check(same(r.linkIds, linkIds(r)), "Word links no longer match tokens");
    if (r.links !== undefined) validateLinks(r, r.links);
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
    if (obj?.format === "bhaashik.review/1") return initialize(obj);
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
          check(
            [2, 3].includes(a.length),
            "Expected two or three TSV columns at row " + (i + 1),
          );
          return {
            source: a[0],
            target: a[1],
            ...(a.length === 3 ? { links: parsePharaoh(a[2]) } : {}),
          };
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

const levels = ["translation", "sentence", "tokenization", "word"];
const same = (a, b) => JSON.stringify(a) === JSON.stringify(b);
function summary(r) {
  const { translation, sentence, word } = r.decisions;
  r.status =
    ["Rejected", "Flagged", "Pending"].find((s) =>
      [translation, sentence].includes(s),
    ) ?? "Approved";
  r.wordsApproved = word === "Approved";
}
function initialize(p) {
  for (const r of p.rows) {
    if (r.wordsApproved)
      check(
        r.status === "Approved" && Array.isArray(r.links),
        "Inconsistent legacy word approval",
      );
    for (const side of sides)
      r[side] = r[side].map((s) => segment(s.origin, s.text, s.id));
    r.decisions = {
      translation: r.status,
      sentence: r.status,
      tokenization: "Pending",
      word: r.wordsApproved ? "Approved" : "Pending",
    };
    summary(r);
    syncLinks(r);
  }
  p.format = format;
  p.undo = [];
  p.redo = [];
  return validate(p);
}
function linkIds(r) {
  const [src, tgt] = sides.map((k) => units(r, k));
  return (r.links ?? []).map(([s, t]) => [src[s]?.id, tgt[t]?.id]);
}
function syncLinks(r) {
  r.linkIds = linkIds(r);
}
function remap(r, pairs) {
  const [source, target] = sides.map(
    (k) => new Map(units(r, k).map((t, i) => [t.id, i])),
  );
  const links = pairs
    .filter(([s, t]) => source.has(s) && target.has(t))
    .map(([s, t]) => [source.get(s), target.get(t)]);
  if (links.length) r.links = links;
  else delete r.links;
  r.decisions = Object.fromEntries(levels.map((k) => [k, "Pending"]));
}
export function allowed(mode, action) {
  if (["Note", "Decide", ...statuses, "Approve words"].includes(action))
    return true;
  if (action === "Link" || action === "Import links") return mode === "links";
  if (action === "Edit") return mode === "text";
  return mode === "structure";
}
function commit(p, i, before, after, action, actor, stacks) {
  const rows = p.rows.slice();
  rows.splice(i, before.length, ...after);
  const entry = {
    time: new Date().toISOString(),
    actor: actor.trim() || "Anonymous",
    action,
    i,
    before,
    after: structuredClone(after),
  };
  const next = { ...p, rows, history: [...p.history, entry], ...stacks };
  validate(next);
  Object.assign(p, next);
}
export function restore(p, direction, actor, mode = "verify") {
  check(["undo", "redo"].includes(direction), "Invalid history operation");
  const index = p[direction].at(-1),
    h = p.history[index];
  check(
    h && allowed(mode, h.action),
    "Select the original editing mode to " + direction,
  );
  const undo = direction === "undo",
    from = undo ? h.after : h.before,
    to = undo ? h.before : h.after;
  check(same(p.rows.slice(h.i, h.i + from.length), from), "History mismatch");
  const other = undo ? "redo" : "undo";
  commit(p, h.i, from, structuredClone(to), direction + " " + h.action, actor, {
    [direction]: p[direction].slice(0, -1),
    [other]: [...p[other], index],
  });
  return Math.min(h.i, p.rows.length - 1);
}
// The UI always passes its session mode. Direct legacy callers use the
// original change signature with an explicit operation.
export function change(p, i, action, actor, values = {}, mode) {
  if (mode !== undefined)
    check(allowed(mode, action), "Enable the appropriate editing mode first");
  check(Number.isInteger(i) && p.rows[i], "Invalid row");
  const paired = ["Merge", "Swap", "Move source", "Move target"].includes(
    action,
  );
  const before = p.rows.slice(i, i + (paired ? 2 : 1)),
    after = structuredClone(before);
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
    const index = a.links.findIndex((pair) => same(link, pair));
    if (index < 0) a.links.push([...link]);
    else a.links.splice(index, 1);
    a.decisions.word = "Pending";
  } else if (action === "Note") a.note = values.note;
  else if (action === "Edit") {
    for (const k of sides) {
      check(
        Array.isArray(values[k]) &&
          values[k].length <= Math.max(a[k].length, 1) &&
          values[k].length >= a[k].length,
        "Use structural editing to change segment count",
      );
      a[k] = values[k].flatMap((text, j) => {
        check(string(text), "Invalid text");
        const s = a[k][j];
        if (!s) return text.trim() ? [segment(a.origin, text)] : [];
        check(
          text.trim() || text === s.text,
          "Use Remove segment to delete text",
        );
        return [replaceText(s, text)];
      });
    }
    if (values.note !== undefined) a.note = values.note;
  } else if (action === "Merge") {
    for (const k of sides) a[k].push(...b[k]);
    a.note = [a.note, b.note].filter(Boolean).join("\n");
    after.pop();
  } else if (action === "Swap") [a.target, b.target] = [b.target, a.target];
  else if (["Move source", "Move target"].includes(action)) {
    const k = action.split(" ")[1];
    check(a[k].length, "No segment to move");
    b[k].unshift(a[k].pop());
  } else if (action === "Insert") {
    after.push({
      id: crypto.randomUUID(),
      origin: a.origin,
      source: [],
      target: [],
      note: "",
    });
  } else if (action === "Remove row") {
    check(p.rows.length > 1, "Keep at least one row");
    after.pop();
  } else if (action === "Split" || / segments?$/.test(action))
    editSegment(a, action, values);
  else if (/ tokens?$/.test(action)) editToken(a, action, values);
  else {
    const targets =
      action === "Decide"
        ? [values.level]
        : action === "Approve words"
          ? ["word"]
          : ["translation", "sentence"];
    const status =
      action === "Decide"
        ? values.status
        : action === "Approve words"
          ? "Approved"
          : action;
    check(
      statuses.includes(status) && targets.every((k) => levels.includes(k)),
      "Invalid decision",
    );
    check(
      status !== "Approved" || complete(a),
      "Supply both texts before approval",
    );
    for (const level of targets) a.decisions[level] = status;
    if (a.decisions.word === "Approved") a.links ??= [];
  }
  if (same(before, after)) return;
  for (const [n, r] of after.entries()) {
    const prior = before[n];
    if (!prior || sides.some((k) => !same(r[k], prior[k]))) {
      remap(
        r,
        before.flatMap((row) => row.linkIds),
      );
      if (
        prior &&
        ["Split token", "Join tokens"].includes(action) &&
        sides.every((k) =>
          same(
            r[k].map((s) => s.text),
            prior[k].map((s) => s.text),
          ),
        )
      ) {
        r.decisions.translation = prior.decisions.translation;
        r.decisions.sentence = prior.decisions.sentence;
      }
    }
    summary(r);
    syncLinks(r);
    r.reviewer = actor.trim() || "Anonymous";
  }
  commit(p, i, before, after, action, actor, {
    undo: [...p.undo, p.history.length],
    redo: [],
  });
}
export function parsePharaoh(text) {
  if (!text.trim()) return [];
  return text
    .trim()
    .split(/\s+/)
    .map((x) => {
      check(/^\d+-\d+$/.test(x), "Expected Pharaoh links such as 0-1 1-2");
      return x.split("-").map(Number);
    });
}
export function approvedPharaoh(p, withText = false) {
  validate(p);
  return p.rows
    .filter((r) => r.wordsApproved)
    .map((r) => {
      const links = r.links.map((l) => l.join("-")).join(" ");
      return (
        (withText
          ? [...sides.map((k) => tokens(r, k).join(" ")), links].join("\t")
          : links) + "\n"
      );
    })
    .join("");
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

export function tokens(row, side) {
  return row[side].flatMap((s) =>
    s.units ? s.units.map((t) => t.text) : (s.text.match(/\S+/gu) ?? []),
  );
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
    .filter((r) => r.wordsApproved)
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

export function importLinks(p, text, actor, mode) {
  check(mode === "links", "Enable link correction first");
  const lines = text.replace(/\r?\n$/, "").split(/\r?\n/);
  check(
    lines.length === p.rows.length,
    "Pharaoh must contain one line per row, including empty links",
  );
  const after = structuredClone(p.rows);
  after.forEach((r, i) => {
    r.links = parsePharaoh(lines[i]);
    validateLinks(r, r.links);
    syncLinks(r);
    r.decisions.word = "Pending";
    r.reviewer = actor.trim() || "Anonymous";
    summary(r);
  });
  commit(p, 0, p.rows, after, "Import links", actor, {
    undo: [...p.undo, p.history.length],
    redo: [],
  });
}
