import { parse, project, sides, statuses, change, approved } from "./model.mjs";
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
    source_lang: "bho_Deva",
    target_lang: "hin_Deva",
    provenance: "Illustrative demo",
  })),
);
let name = "Example · Bhojpuri to Hindi",
  i = 0,
  alignment = false,
  focused,
  dirty = false,
  blocked = false;
try {
  const cache = JSON.parse(localStorage.getItem(key));
  if (cache) {
    p = parse(JSON.stringify(cache.p));
    name = cache.name;
    i = cache.i;
    $("#actor").value = cache.actor;
  }
} catch {
  blocked = true;
  $("#saved").textContent = "Could not restore cache. Save projects to disk.";
}
function persist() {
  try {
    if (blocked) throw Error();
    localStorage.setItem(
      key,
      JSON.stringify({ p, name, i, actor: $("#actor").value }),
    );
    $("#saved").textContent = "Saved in this browser";
    dirty = false;
  } catch {
    dirty = true;
    $("#saved").textContent =
      "Browser save unavailable. Save project to disk before leaving.";
  }
}
window.onbeforeunload = (e) => {
  if (document.activeElement.matches("textarea, #note")) edit();
  if (dirty) {
    e.preventDefault();
    e.returnValue = true;
  }
};
function matches(r) {
  const q = $("#search").value.toLowerCase();
  return (
    (!$("#filter").selectedIndex || r.status === $("#filter").value) &&
    [r.id, ...sides.flatMap((k) => r[k].map((s) => s.text))].some((t) =>
      t.toLowerCase().includes(q),
    )
  );
}
function queue() {
  const nav = $("nav");
  nav.replaceChildren();
  tally();
  populate(nav);
}
function tally() {
  const count = p.rows.filter((r) => r.status === "Approved").length;
  $("#count").textContent = count + " of " + p.rows.length + " approved";
  $("progress").max = p.rows.length;
  $("progress").value = count;
}
function populate(nav) {
  p.rows.forEach((r, j) => {
    if (!matches(r)) return;
    const btn = document.createElement("button");
    const label = document.createElement("small");
    label.textContent = j + 1 + "  ·  " + r.status;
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
  const r = p.rows[i];
  $("#status").textContent = r.status + (r.reviewer ? " · " + r.reviewer : "");
  const ids = new Set([
    r.origin,
    ...sides.flatMap((k) => r[k].map((s) => s.origin)),
  ]);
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
function render() {
  focused = null;
  const r = p.rows[i],
    b = p.rows[i + 1];
  $("#filename").textContent = name;
  $("#pair").textContent =
    r.id + "  ·  " + r.source.length + " ↔ " + r.target.length;
  $("#translation").classList.toggle("active", !alignment);
  $("#alignment").classList.toggle("active", alignment);
  $("#tools").hidden = !alignment;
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
      t.onfocus = () => (focused = { side: k, index: j, t });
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
function apply(action, values) {
  change(p, i, action, $("#actor").value, values);
  persist();
}
function edit() {
  if (focused) focused.offset = focused.t.selectionStart;
  const values = { note: $("#note").value };
  for (const k of sides)
    values[k] = Array.from(document.querySelectorAll("." + k), (t) => t.value);
  apply("Edit", values);
  tally();
  const active = $("nav .active");
  if (active) {
    active.firstChild.textContent = i + 1 + " · " + p.rows[i].status;
    active.lastChild.textContent =
      p.rows[i].source[0]?.text || p.rows[i].target[0]?.text || "Empty";
  }
  $("#pair").textContent =
    p.rows[i].id +
    "  ·  " +
    p.rows[i].source.length +
    " ↔ " +
    p.rows[i].target.length;
  details();
}
$("#texts").onchange = edit;
$("#note").onchange = edit;
$("#actor").onchange = persist;
function step(direction, pending = false) {
  for (let n = 1; n <= p.rows.length; n++) {
    const j = (i + direction * n + p.rows.length) % p.rows.length;
    if (matches(p.rows[j]) && (!pending || p.rows[j].status === "Pending")) {
      i = j;
      break;
    }
  }
  render();
}
$("#prev").onclick = () => step(-1);
$("#next").onclick = () => step(1);
$("#alignment").onclick = () => {
  alignment = true;
  render();
};
$("#translation").onclick = () => {
  alignment = false;
  render();
};
for (const btn of document.querySelectorAll("[data-action]")) {
  btn.onclick = () => {
    try {
      const action = btn.dataset.action;
      apply(action, {
        side: focused?.side,
        index: focused?.index,
        offset: focused?.offset ?? focused?.t.selectionStart,
      });
      if (["Approved", "Rejected", "Flagged"].includes(action)) step(1, true);
      else render();
    } catch (e) {
      alert(e.message);
    }
  };
}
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
    name = file.name;
    i = 0;
    $("#search").value = "";
    $("#filter").selectedIndex = 0;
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
  else alert("Approve a pair first");
};
render();
