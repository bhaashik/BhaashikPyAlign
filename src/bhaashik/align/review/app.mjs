import { setupAdjudication } from "./adjudication.mjs";
import { setupCalibration } from "./calibrate.mjs";
import { openStore } from "./storage.mjs";
import {
  tokens,
  proposal,
  restore,
  allowed,
  approvedPharaoh,
  importLinks,
  approvedA3,
  parse,
  project,
  sides,
  statuses,
  change,
  approved,
} from "./model.mjs";
const $ = (s) => document.querySelector(s);
const key = "bhaashik.review.v1";
let p = project(
  [
    ["रउआ कइसन बानी?", "आप कैसे हैं?"],
    ["हम घरे जात बानी।", "मैं घर जा रहा हूँ।"],
    ["हमनी के गाँव दूर बा।", "हमारा गाँव दूर है।"],
  ].map(([source, target], i) => ({
    id: "demo-" + (i + 1),
    source,
    target,
    links:
      i === 0
        ? [
            [0, 0],
            [1, 1],
            [2, 2],
          ]
        : [],
    source_lang: "bho_Deva",
    target_lang: "hin_Deva",
    provenance: "Illustrative demo",
  })),
);
let name = "Example · Bhojpuri to Hindi",
  i = 0,
  words = false,
  selected = 0,
  alignment = false,
  tokenView = false,
  dirty = false;
let store,
  serial = 0;
function notice(message, problem = false) {
  $("#saved").textContent = message;
  $("#saved").classList.toggle("warning", problem);
}
function persist() {
  const revision = ++serial;
  dirty = true;
  if (!store) {
    notice("Autosave unavailable. Save project to disk before leaving.", true);
    return;
  }
  notice("Saving…");
  store
    .save({ p, name, i, actor: $("#actor").value })
    .then(() => {
      if (serial !== revision) return;
      dirty = false;
      notice("Saved in this browser");
    })
    .catch((error) => {
      if (serial === revision)
        notice(error.message + " · Save project to disk before leaving.", true);
    });
}
async function startup() {
  document.body.inert = true;
  try {
    store = await openStore();
    let cache = store.cache;
    if (!cache) {
      const legacy = localStorage.getItem(key);
      if (legacy) cache = JSON.parse(legacy);
    }
    if (cache) {
      p = parse(JSON.stringify(cache.p));
      name = cache.name;
      i = p.rows[cache.i] ? cache.i : 0;
      $("#actor").value = cache.actor;
      if (store.cache) {
        store.resume(p);
        notice("Restored from this browser");
      } else persist();
    }
  } catch (error) {
    store = null;
    notice("Could not restore autosave. Save to disk. " + error.message, true);
  } finally {
    document.body.inert = false;
  }
}
window.onbeforeunload = (e) => {
  if (document.activeElement === $("#note")) $("#note").onchange();
  if (dirty) {
    e.preventDefault();
    e.returnValue = true;
  }
};
let recordIndex, originalIndex;
function original(r) {
  if (recordIndex !== p.originals) {
    recordIndex = p.originals;
    originalIndex = new Map(
      recordIndex.map((o, j) => [o.id ?? String(j + 1), o]),
    );
  }
  return originalIndex.get(r.origin);
}
function queues(r) {
  const o = original(r),
    meta = proposal(o);
  const items = ["Group " + r.source.length + " ↔ " + r.target.length];
  if (o.document_id) items.push("Document · " + o.document_id);
  if (meta) items.push(...meta.flags.map((f) => "Proposal · " + f));
  if (Object.values(r.decisions).includes("Flagged"))
    items.push("Reviewer flagged");
  if (r.reviewer && Object.values(r.decisions).includes("Pending"))
    items.push("Reviewed with pending decisions");
  return items;
}
function refreshQueues() {
  const box = $("#queue"),
    value = box.value;
  const items = new Set(p.rows.flatMap(queues));
  box.replaceChildren(new Option("All proposals", ""));
  for (const item of [...items].sort()) box.add(new Option(item, item));
  if (items.has(value)) box.value = value;
}
$("#queue").onchange = () => {
  const j = p.rows.findIndex(matches);
  if (j >= 0) i = j;
  render();
};
$("#sample").onclick = () => {
  const candidates = p.rows.flatMap((r, j) => (matches(r) ? [j] : []));
  if (!candidates.length) return;
  i = candidates[Math.floor(Math.random() * candidates.length)];
  render();
};
function matches(r) {
  const q = $("#search").value.toLowerCase();
  return (
    (!$("#queue").value || queues(r).includes($("#queue").value)) &&
    (!$("#filter").selectedIndex || decision(r) === $("#filter").value) &&
    [r.id, ...sides.flatMap((k) => r[k].map((s) => s.text))].some((t) =>
      t.toLowerCase().includes(q),
    )
  );
}
function queue() {
  refreshQueues();
  const nav = $("nav");
  nav.replaceChildren();
  tally();
  populate(nav);
}
function tally() {
  const count = p.rows.filter((r) => decision(r) === "Approved").length;
  $("#count").textContent =
    count + " of " + p.rows.length + " approved · " + level();
  $("progress").max = p.rows.length;
  $("progress").value = count;
}
const pageSize = 50;
function populate(nav) {
  const hits = [];
  p.rows.forEach((r, j) => {
    if (matches(r)) hits.push(j);
  });
  const start = Math.floor(Math.max(0, hits.indexOf(i)) / pageSize) * pageSize;
  $("#range").textContent = hits.length
    ? start +
      1 +
      "–" +
      Math.min(start + pageSize, hits.length) +
      " of " +
      hits.length
    : "No matches";
  for (const [id, d] of [
    ["older", -1],
    ["newer", 1],
  ]) {
    const index = hits[start + d * pageSize];
    $("#" + id).disabled = index === undefined;
    $("#" + id).onclick = () => {
      i = index;
      render();
    };
  }
  hits.slice(start, start + pageSize).forEach((j) => {
    const r = p.rows[j];
    const btn = document.createElement("button");
    const label = document.createElement("small");
    label.textContent = j + 1 + "  ·  " + decision(r);
    btn.append(
      label,
      document.createElement("br"),
      r.source[0]?.text || r.target[0]?.text || "Empty",
    );
    btn.classList.toggle("active", i === j);
    btn.onclick = () => {
      i = j;
      render();
    };
    nav.append(btn);
  });
  if (!nav.childElementCount) nav.textContent = "No matches";
}
function details() {
  const d = decision(p.rows[i]);
  $("#workload").textContent = ["Pending", "Flagged", "Rejected"]
    .map(
      (s) =>
        p.rows.filter((r) => decision(r) === s).length + " " + s.toLowerCase(),
    )
    .join(" · ");
  drawContext();

  const r = p.rows[i];
  const o = original(r),
    meta = proposal(o);
  $("#proposal").hidden = !meta;
  if (meta)
    $("#proposal").textContent = [
      "Original proposal",
      o.document_id,
      ...(o.recovery?.line
        ? [
            `Provisional line ${o.recovery.line} · ${o.recovery.method} · check ${Array.isArray(o.recovery.documents) ? o.recovery.documents.join(", ") : o.document_id}`,
          ]
        : []),
      meta.method,
      meta.score == null ? "unscored" : "score " + meta.score.toFixed(3),
      ...(meta.direction
        ? [
            "direction " +
              meta.direction.label +
              " (" +
              meta.direction.source_vote +
              ", " +
              meta.direction.target_vote +
              ")",
          ]
        : []),
      ...meta.flags,
    ].join(" · ");
  $("#decisions").textContent = Object.entries(r.decisions)
    .map(([k, v]) => k + " · " + v)
    .join("  /  ");
  $("#status").textContent =
    decision(r) + (r.reviewer ? " · " + r.reviewer : "");
  const ids = new Set([
    r.origin,
    ...sides.flatMap((k) => r[k].map((s) => s.origin)),
  ]);
  if (!$("#audit").open) return;
  $("pre").textContent = JSON.stringify(
    {
      originals: p.originals.filter((o, j) => ids.has(o.id ?? String(j + 1))),
      history: p.history.filter((h) =>
        [...h.before, ...h.after].some((x) => x.id === r.id),
      ),
    },
    null,
    2,
  );
}
$("#audit").ontoggle = () => {
  if ($("#audit").open) details();
};
let contextPosition = { source: 0, target: 0 };
$("#context").ontoggle = () => drawContext();
function drawContext() {
  if (!$("#context").open) return;
  const current = p.rows[i],
    doc = original(current).document_id;
  for (const side of sides) {
    const index = i + contextPosition[side],
      r = p.rows[index];
    const section = $("#" + side + "Context");
    const related = (j) =>
      p.rows[j] &&
      original(p.rows[j]).document_id === doc &&
      original(p.rows[j]).parallel?.corpus ===
        original(current).parallel?.corpus;
    for (const [id, d] of [
      ["back", -1],
      ["forward", 1],
    ]) {
      const button = section.querySelector("." + id);
      button.disabled = !related(index + d);
      button.onclick = () => {
        contextPosition[side] += d;
        drawContext();
      };
    }
    section.querySelector("b").textContent = side + " · " + (index + 1);
    section.querySelector(".raw").textContent = original(r)[side] || "∅";
    section.querySelector(".working").textContent =
      r[side].map((s) => s.text).join(" / ") || "∅";
    section.querySelector(".neighbors").textContent = [index - 1, index + 1]
      .map((j) =>
        related(j)
          ? j +
            1 +
            " · " +
            (p.rows[j][side].map((s) => s.text).join(" / ") || "∅")
          : "—",
      )
      .join("\n");
  }
}
document.addEventListener("keydown", (e) => {
  if (
    !e.altKey ||
    e.ctrlKey ||
    e.metaKey ||
    e.repeat ||
    $("#editor").open ||
    $("#direction").open ||
    $("#judge").open ||
    e.target.closest("input,textarea,select")
  )
    return;
  const selector = {
    ArrowLeft: "#prev",
    ArrowRight: "#next",
    a: '[data-action="Approved"]',
    f: '[data-action="Flagged"]',
  }[e.key];
  if (selector) {
    e.preventDefault();
    $(selector).click();
  }
});
function render() {
  contextPosition = { source: 0, target: 0 };
  selected = 0;
  controls();
  const r = p.rows[i],
    b = p.rows[i + 1];
  $("#filename").textContent = name;
  $("#pair").textContent =
    r.id + "  ·  " + r.source.length + " ↔ " + r.target.length;
  $("#translation").classList.toggle("active", !alignment && !words);
  $("#alignment").classList.toggle("active", alignment);
  $("#wordTab").classList.toggle("active", words && !tokenView);
  $("#tokenTab").classList.toggle("active", tokenView);
  $("#words").hidden = !words;
  $("#texts").hidden = words;
  $('[data-action="Approved"]').textContent =
    "Approve " + level() + " & next →";
  if (words) drawWords();
  $("#following").textContent = b
    ? "Next · " +
      b.id +
      "   " +
      sides.map((k) => b[k].map((s) => s.text).join(" ") || "∅").join(" ↔ ")
    : "Last pair";
  $("#texts").replaceChildren();
  const o = p.originals.find((o, j) => (o.id ?? String(j + 1)) === r.origin);
  for (const k of sides) {
    const col = document.createElement("div");
    const parts = r[k].length ? r[k] : [{ text: "" }];
    parts.forEach((s, j) => {
      const label = document.createElement("label");
      label.textContent =
        (k === "source" ? "Source" : "Translation") +
        " · " +
        (o[k + "_lang"] || k) +
        " / " +
        (j + 1);
      const t = document.createElement("textarea");
      t.value = s.text;
      t.dir = "auto";
      t.rows = alignment ? 3 : 5;
      t.className = k;
      t.readOnly = true;
      label.append(t);
      col.append(label);
    });
    $("#texts").append(col);
  }
  $("#note").value = r.note;
  queue();
  details();
  const nav = $("nav"),
    active = $("nav .active");
  if (active)
    nav.scrollTop +=
      active.getBoundingClientRect().top - nav.getBoundingClientRect().top;
}
const mode = () => $("#mode").value;
const level = () =>
  tokenView
    ? "tokenization"
    : words
      ? "word"
      : alignment
        ? "sentence"
        : "translation";
const decision = (r) => r.decisions[level()];
const actor = () => $("#actor").value;
function apply(action, values) {
  change(p, i, action, actor(), values, mode());
  i = Math.min(i, p.rows.length - 1);
  persist();
}
function guarded(fn) {
  return (...args) => {
    try {
      fn(...args);
    } catch (error) {
      alert(error.message);
    }
  };
}
function controls() {
  const structural = mode() === "structure";
  $("#hint").textContent = {
    verify:
      "Review only · Choose a tab to record its decision. MT export requires translation and sentence approval.",
    text: "Edit the text before annotating. Preview link changes before applying.",
    links:
      "Choose Word alignment to toggle links. Text and boundaries stay locked.",
    structure:
      "Structural editing enabled · Check the selected object before changing it.",
  }[mode()];
  $("#tools").hidden = !alignment || !structural;
  $("#editText").hidden = mode() !== "text";
  $("#objects").hidden = !structural || (!words && !alignment);
  if (!$("#objects").hidden) objects();
  $("#wordHelp").textContent = tokenView
    ? "Review numbered tokens on both sides."
    : (mode() === "links"
        ? "Select a source word and toggle its translations."
        : "Select a source word to inspect its translations.") +
      " Dashed words are unlinked.";
  for (const id of ["a3", "pharaoh", "triples", "attach"])
    $("#" + id).hidden = tokenView || (id === "attach" && mode() !== "links");
  for (const direction of ["undo", "redo"]) {
    const h = p.history[p[direction].at(-1)];
    const button = $("#" + direction);
    button.disabled = !h || !allowed(mode(), h.action);
    button.title = h ? direction + " " + h.action : "No action";
    if (h && button.disabled)
      $("#hint").textContent +=
        " Switch to the original mode to " + direction + " “" + h.action + "”.";
  }
}
for (const direction of ["undo", "redo"])
  $("#" + direction).onclick = guarded(() => {
    i = restore(p, direction, actor(), mode());
    persist();
    render();
  });
$("#mode").value = "verify";
$("#mode").onchange = () => {
  if (mode() === "links") view("word");
  else if (mode() === "text") view("translation");
  else if (mode() === "structure" && !words) view("sentence");
  else render();
};
$("#note").onchange = guarded(() => {
  apply("Note", { note: $("#note").value });
  details();
  controls();
});
$("#actor").onchange = persist;

// Text is staged in an isolated modal. Neither a blur nor a navigation
// event can silently commit or discard partially edited annotations.
let staged;
$("#editText").onclick = () => {
  const box = $("#draft");
  box.replaceChildren();
  for (const k of sides) {
    const parts = p.rows[i][k];
    for (const [index, s] of (parts.length
      ? parts
      : [{ text: "" }]
    ).entries()) {
      const label = document.createElement("label"),
        t = document.createElement("textarea");
      t.rows = 2;
      t.value = s.text;
      t.dir = "auto";
      t.dataset.side = k;
      label.append(k + " " + (index + 1), t);
      box.append(label);
    }
  }
  preview();
  $("#editor").showModal();
};
function preview() {
  const r = p.rows[i];
  const values = { note: r.note };
  for (const k of sides)
    values[k] = Array.from(
      document.querySelectorAll('#draft [data-side="' + k + '"]'),
      (t, j) => {
        const original = r[k][j]?.text ?? "";
        return original.replace(/\r\n?/g, "\n") === t.value
          ? original
          : t.value;
      },
    );
  const btn = $("#commit");
  btn.disabled = true;
  staged = null;
  try {
    const next = { ...p };
    change(next, i, "Edit", actor(), values, mode());
    if (next.rows === p.rows) {
      $("#impact").textContent = "No changes";
      return;
    }
    const after = next.rows[i];
    const kept = after.linkIds.length;
    const removed = r.linkIds.filter(
      (pair) =>
        !after.linkIds.some(
          (other) => pair[0] === other[0] && pair[1] === other[1],
        ),
    );
    const [src, tgt] = sides.map((k) => tokens(r, k));
    const lost = (r.links ?? []).flatMap(([s, t], j) =>
      removed.includes(r.linkIds[j])
        ? [s + 1 + " " + src[s] + " → " + (t + 1) + " " + tgt[t]]
        : [],
    );
    $("#impact").textContent =
      kept +
      " links retained · " +
      removed.length +
      " removed. All four decisions return to Pending. " +
      lost.join(", ");
    staged = next;
    btn.disabled = false;
  } catch (e) {
    $("#impact").textContent = e.message;
  }
}
$("#draft").oninput = preview;
$("#cancel").onclick = () => $("#editor").close();
$("#editor").onclose = () => {
  staged = null;
};
$("#commit").onclick = () => {
  if (staged && mode() === "text") {
    p = staged;
    $("#editor").close();
    persist();
    render();
  }
};
window.addEventListener("beforeunload", (e) => {
  if (staged) {
    e.preventDefault();
    e.returnValue = true;
  }
});

function objects() {
  const box = $("#object"),
    actions = $("#actions");
  box.replaceChildren();
  actions.replaceChildren();
  for (const k of sides) {
    const list = words ? tokens(p.rows[i], k) : p.rows[i][k].map((s) => s.text);
    if (!words && !list.length) list.push("");
    list.forEach((text, index) =>
      box.add(
        new Option(
          k + " " + (index + 1) + " · " + (text || "Empty"),
          JSON.stringify({ side: k, index, text }),
        ),
      ),
    );
  }
  const selection = () => JSON.parse(box.value);
  box.onchange = () => ($("#value").value = box.value ? selection().text : "");
  box.onchange();
  if (!box.value) {
    actions.textContent = "Add text first.";
    return;
  }
  const names = words
    ? [
        "Edit token",
        "Insert token",
        "Remove token",
        "Split token",
        "Join tokens",
        "Move token",
      ]
    : [
        "Insert segment",
        "Remove segment",
        "Split",
        "Join segments",
        "Move segment",
      ];
  for (const action of names) {
    const button = document.createElement("button");
    button.textContent = action.startsWith("Join")
      ? "Merge with next"
      : action.startsWith("Move")
        ? "Swap with next"
        : action === "Split"
          ? "Split segment"
          : action;
    button.onclick = guarded(() => {
      const info = selection(),
        field = $("#value");
      if (action.startsWith("Split") && field.value !== info.text)
        throw Error("Restore the selected text before splitting");
      if (
        action.startsWith("Remove") &&
        !confirm("Remove the selected object and its links?")
      )
        return;
      if (
        action === "Join tokens" &&
        !confirm(
          "Join adjacent words and remove any space between them? This may change the sentence text.",
        )
      )
        return;
      apply(action, {
        ...info,
        text: field.value,
        offset: field.selectionStart,
      });
      render();
    });
    actions.append(button, " ");
  }
}
function step(direction, pending = false) {
  for (let n = 1; n <= p.rows.length; n++) {
    const j = (i + direction * n + p.rows.length) % p.rows.length;
    if (matches(p.rows[j]) && (!pending || decision(p.rows[j]) === "Pending")) {
      i = j;
      break;
    }
  }
  render();
}
$("#prev").onclick = () => step(-1);
$("#next").onclick = () => step(1);
function view(k) {
  tokenView = k === "tokenization";
  words = tokenView || k === "word";
  alignment = k === "sentence";
  render();
}
for (const [id, k] of Object.entries({
  translation: "translation",
  alignment: "sentence",
  wordTab: "word",
  tokenTab: "tokenization",
}))
  $("#" + id).onclick = () => view(k);
for (const btn of document.querySelectorAll("[data-action]"))
  btn.onclick = guarded(() => {
    const action = btn.dataset.action;
    if (statuses.includes(action)) {
      if (
        level() === "word" &&
        action === "Approved" &&
        !p.rows[i].links?.length &&
        !confirm("Approve this pair with every word unlinked?")
      )
        return;
      apply("Decide", { level: level(), status: action });
      if (action !== "Pending") step(1, true);
      else render();
    } else {
      if (
        action === "Remove row" &&
        !confirm("Remove this pair? You can undo it in Structural editing.")
      )
        return;
      apply(action);
      render();
    }
  });
for (const status of statuses) $("#filter").add(new Option(status));
$("#search").oninput = $("#filter").onchange = queue;
$("#load").onclick = () => $("#file").click();
$("#file").onchange = async (e) => {
  const file = e.target.files[0];
  if (!file) return;
  e.target.value = "";
  try {
    let next = parse(await file.text(), /\.tsv$/i.test(file.name));
    if (
      !file.name.endsWith(".json") &&
      !next.history.length &&
      next.originals.every((o) => typeof o.prediction === "string") &&
      confirm(
        "Review model predictions instead of reference targets? Cancel to use targets.",
      )
    )
      next = project(next.originals, true);
    if (
      !confirm(
        "Replace the current browser project? Save it to disk first if needed.",
      )
    )
      return;
    p = next;
    $("#mode").value = "verify";
    words = alignment = tokenView = false;
    if (next.originals[0]?.header?.startsWith?.("# Sentence pair")) {
      words = true;
      alignment = false;
    }
    name = file.name;
    i = 0;
    $("#search").value = "";
    $("#filter").selectedIndex = 0;
    $("#queue").selectedIndex = 0;
    render();
    persist();
  } catch (e) {
    alert(e.message);
  }
};
function download(filename, text) {
  const a = document.createElement("a");
  a.href = URL.createObjectURL(
    new Blob([text], { type: "application/octet-stream" }),
  );
  a.download = filename;
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 30000);
}
$("#save").onclick = () => download("review.json", JSON.stringify(p, null, 2));
$("#export").onclick = () => {
  const text = approved(p);
  if (text) download("approved.jsonl", text + "\n");
  else
    alert("Approve both translation and sentence alignment on a pair first.");
};
await startup();
setupCalibration(download);
setupAdjudication(
  download,
  () => p,
  (index) => {
    i = index;
    $("#mode").value = "verify";
    view("translation");
  },
);
render();

for (const key of ["pharaoh", "triples"])
  $("#" + key).onclick = () => {
    const triple = key === "triples",
      data = approvedPharaoh(p, triple);
    if (data) download(triple ? "approved.tsv" : "approved.pharaoh", data);
    else alert("Approve word alignment first");
  };
$("#attach").onclick = () => $("#linksFile").click();
$("#linksFile").onchange = async (e) => {
  const file = e.target.files[0];
  e.target.value = "";
  if (!file) return;
  try {
    const original = p.rows,
      text = await file.text();
    if (p.rows !== original || mode() !== "links")
      throw Error("Project changed. Open the file again.");
    if (
      !confirm(
        "Replace word links for all rows in project order, including filtered rows? Check that tokenization and row order match. Word approvals will reopen.",
      )
    )
      return;
    importLinks(p, text, actor(), mode());
    persist();
    render();
  } catch (err) {
    alert(err.message);
  }
};
$("#a3").onclick = () => {
  const text = approvedA3(p);
  if (text) download("approved.A3.final", text);
  else alert("Use Approve words on at least one pair first.");
};
function drawWords() {
  const r = p.rows[i],
    links = r.links ?? [];
  const [src, tgt] = sides.map((k) => tokens(r, k));
  const chosen = links.filter(([s]) => s === selected).map(([, t]) => t);
  function row(container, list, side) {
    const box = $(container);
    box.replaceChildren();
    list.forEach((word, index) => {
      const b = document.createElement("button");
      b.className = "token";
      const linked = links.some((pair) => pair[side] === index);
      const active = side ? chosen.includes(index) : index === selected;
      b.classList.toggle("free", !linked);
      b.setAttribute("aria-pressed", active);
      b.disabled =
        side === 1 &&
        mode() !== "structure" &&
        (mode() !== "links" || tokenView || !src.length);
      const n = document.createElement("span");
      n.textContent = index + 1;
      b.append(n, word, side && active ? " ✓" : "");
      b.onclick = () => {
        if (mode() === "structure") {
          const box = $("#object");
          box.selectedIndex = index + (side ? src.length : 0);
          box.onchange();
        }
        if (side && mode() === "links" && !tokenView)
          apply("Link", { link: [selected, index] });
        else if (side) return;
        else selected = index;
        drawWords();
        if (side) {
          details();
          queue();
          controls();
        }
        box.children[index].focus({ preventScroll: true });
      };
      box.append(b);
    });
  }
  row("#sources", src, 0);
  row("#targets", tgt, 1);
  $("#summary").textContent =
    !src.length || !tgt.length
      ? "Add both texts in Translation first."
      : (r.wordsApproved ? "Words approved · " : "") +
        (selected + 1) +
        " " +
        src[selected] +
        " → " +
        (chosen.map((j) => j + 1 + " " + tgt[j]).join(", ") || "NULL") +
        " · " +
        links.length +
        " links · " +
        (tgt.length - new Set(links.map((l) => l[1])).size) +
        " unlinked target words";
}
