import { parse, sides } from "./model.mjs";
import { compare, equal } from "./comparison.mjs";
const el = (id) => document.getElementById(id);
function add(parent, tag, text) {
  const child = document.createElement(tag);
  child.textContent = text;
  parent.append(child);
  return child;
}
function panel(id, title, items) {
  const node = el(id);
  node.replaceChildren();
  add(node, "b", title);
  if (!items.length) add(node, "p", "Removed");
  for (const { row, reviewer, note, id } of items) {
    const card = add(node, "article", "");
    add(card, "b", id + " · " + (reviewer || "Unnamed"));
    add(
      card,
      "div",
      ["translation", "sentence", "word"]
        .filter((k) => row[k])
        .map((k) => k + " " + row[k])
        .join(" · "),
    );
    for (const side of sides) {
      const segments = row[side];
      add(
        card,
        "p",
        side + "\n" + (segments.map((s) => s.text).join("\n│ ") || "∅"),
      );
      if (row.word)
        add(
          card,
          "div",
          segments
            .flatMap((s) => s.tokens)
            .map(([t], j) => String(j + 1) + " " + t)
            .join(" · "),
        );
    }
    if (row.word)
      add(
        card,
        "p",
        "Links · " +
          (row.links.map(([s, t]) => s + 1 + "↔" + (t + 1)).join(", ") ||
            "none"),
      );
    if (note) add(card, "p", "Note · " + note);
  }
}
const labels = ["", "expected", "reversed", "mixed", "uncertain"];
export function conflicts(text) {
  const rows = text
    .split(/\r?\n/)
    .filter((s) => s.trim())
    .map((s) => JSON.parse(s));
  const ids = new Set();
  for (const r of rows) {
    if (
      ![
        "id",
        "source",
        "target",
        "source_lang",
        "target_lang",
        "document_id",
      ].every((k) => typeof r[k] === "string" && r[k].trim()) ||
      ids.has(r.id) ||
      ![r.reviewers, r.votes].every(
        (a) =>
          Array.isArray(a) &&
          a.length === 2 &&
          a.every((x) => typeof x === "string" && x.trim()) &&
          a[0] !== a[1],
      ) ||
      !r.votes.every((v) => labels.includes(v)) ||
      !labels.includes(r.label) ||
      typeof r.reason !== "string"
    )
      throw Error("Invalid or repeated direction conflict");
    ids.add(r.id);
  }
  if (!rows.length) throw Error("Empty conflict file");
  return rows;
}
export function setupAdjudication(download, working, locate) {
  const modal = el("judge"),
    message = el("judgeMessage"),
    filter = el("reasonFilter");
  let report,
    originals,
    shown,
    index,
    revision = 0;
  el("adjudicate").onclick = () => modal.showModal();
  el("judgeClose").onclick = () => modal.close();
  function clear() {
    revision++;
    el("cases").hidden = true;
    message.textContent = "";
  }
  for (const id of ["firstProject", "secondProject", "includeWords"])
    el(id).onchange = clear;
  function display() {
    const issue = shown[index];
    el("issueTitle").textContent =
      index +
      1 +
      " / " +
      shown.length +
      " · " +
      issue.origin +
      " · " +
      issue.reasons.join(", ");
    const original = originals.find(
      (o, j) => (o.id ?? String(j + 1)) === issue.origin,
    );
    el("frozenText").textContent = original.source + "\n" + original.target;
    panel("leftReview", "First review", issue.first);
    panel("rightReview", "Second review", issue.second);
    el("priorIssue").disabled = index === 0;
    el("nextIssue").disabled = index === shown.length - 1;
    message.textContent =
      report.issues.length +
      " of " +
      report.origins +
      " origins need attention";
  }
  filter.onchange = () => {
    shown = report.issues.filter(
      (r) => !filter.value || r.reasons.includes(filter.value),
    );
    index = 0;
    display();
  };
  el("priorIssue").onclick = () => {
    index--;
    display();
  };
  el("nextIssue").onclick = () => {
    index++;
    display();
  };
  el("saveIssues").onclick = () =>
    download("issues.json", JSON.stringify(report, null, 2));
  el("runCompare").onclick = async () => {
    clear();
    const version = revision;
    try {
      const [a, b] = await Promise.all(
        ["firstProject", "secondProject"].map(async (id) => {
          const file = el(id).files[0];
          if (!file) throw Error("Select both review files");
          const data = await file.text();
          if (JSON.parse(data).format !== "bhaashik.review/2")
            throw Error("Open saved version 2 projects");
          return parse(data);
        }),
      );
      if (version !== revision) return;
      report = compare(a, b, el("includeWords").checked);
      originals = a.originals;
      if (!report.issues.length) {
        message.textContent =
          "No outstanding differences in the selected levels";
        return;
      }
      filter.replaceChildren(new Option("All differences", ""));
      for (const key of new Set(report.issues.flatMap((i) => i.reasons)))
        filter.add(new Option(key, key));
      el("cases").hidden = false;
      filter.onchange();
    } catch (e) {
      if (version === revision) message.textContent = e.message;
    }
  };
  el("openOrigin").onclick = () => {
    const p = working(),
      origin = shown[index].origin;
    if (!equal(p.originals, originals)) {
      message.textContent =
        "Open a working project from these same proposals first";
      return;
    }
    const n = p.rows.findIndex(
      (r) =>
        r.origin === origin ||
        sides.some((k) => r[k].some((s) => s.origin === origin)),
    );
    if (n < 0) {
      message.textContent = "Origin removed from the working project";
      return;
    }
    modal.close();
    locate(n);
  };
  let records = [],
    at = 0,
    dirty = false;
  window.addEventListener("beforeunload", (e) => {
    if (dirty) {
      e.preventDefault();
      e.returnValue = true;
    }
  });
  const complete = (r) => r.label && r.reason.trim();
  function status() {
    const done = records.filter(complete).length;
    el("conflictStatus").textContent =
      done +
      " of " +
      records.length +
      " explained" +
      (dirty ? " · Unsaved" : "");
    el("saveResolution").textContent =
      done === records.length ? "Export resolutions" : "Save draft";
  }
  function show() {
    const r = records[at];
    el("conflictText").textContent = [
      at + 1 + " / " + records.length + " · " + r.id,
      r.source_lang + " · " + r.source,
      r.target_lang + " · " + r.target,
      r.reviewers.map((s, i) => s + " — " + r.votes[i]).join(" / "),
    ].join("\n");
    el("verdict").value = r.label;
    el("explain").value = r.reason;
    el("priorConflict").disabled = !at;
    el("nextConflict").disabled = at === records.length - 1;
    el("resolution").hidden = false;
    status();
  }
  el("conflictFile").onchange = async (e) => {
    const file = e.target.files[0];
    e.target.value = "";
    if (!file) return;
    try {
      const next = conflicts(await file.text());
      if (dirty && !confirm("Replace unsaved direction decisions?")) return;
      records = next;
      dirty = false;
      at = Math.max(
        0,
        records.findIndex((r) => !complete(r)),
      );
      show();
    } catch (err) {
      el("conflictStatus").textContent = err.message;
    }
  };
  el("priorConflict").onclick = () => {
    at--;
    show();
  };
  el("nextConflict").onclick = () => {
    at++;
    show();
  };
  el("verdict").onchange = el("explain").oninput = () => {
    records[at].label = el("verdict").value;
    records[at].reason = el("explain").value;
    dirty = true;
    status();
  };
  el("saveResolution").onclick = () => {
    download(
      records.every(complete) ? "resolved.jsonl" : "draft.jsonl",
      records.map((r) => JSON.stringify(r) + "\n").join(""),
    );
    dirty = false;
    status();
  };
}
