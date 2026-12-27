// Keep direction judgments independent of translation and link approvals.
const fields = [
  "id",
  "document_id",
  "source",
  "target",
  "source_lang",
  "target_lang",
];
const labels = ["expected", "reversed", "mixed", "uncertain"];
const pair = (r) =>
  [r.source_lang, r.target_lang].map((x) => x.split("_")[0]).join("-");
const lines = (text) =>
  text
    .split(/\r?\n/)
    .filter((x) => x.trim())
    .map((x) => JSON.parse(x));
export function sample(text, limit) {
  if (!Number.isSafeInteger(limit) || limit < 1)
    throw Error("Choose a positive sample size");
  const groups = new Map(),
    ids = new Set();
  for (const r of lines(text)) {
    if (!r.source?.trim() || !r.target?.trim()) continue;
    const d = r.parallel?.direction;
    if (
      fields.some((k) => typeof r[k] !== "string" || !r[k]) ||
      ids.has(r.id) ||
      !/^((bho|mai|mag)-hin|hin-(bho|mai|mag))$/.test(pair(r)) ||
      d?.method !== "markers-v1" ||
      ![d.source_vote, d.target_vote].every(Number.isSafeInteger)
    )
      throw Error("Use unique IDs and direction-checked BMM proposals");
    ids.add(r.id);
    const key = pair(r);
    if (!groups.has(key)) groups.set(key, []);
    groups
      .get(key)
      .push({
        ...Object.fromEntries(fields.map((k) => [k, r[k]])),
        votes: [d.source_vote, d.target_vote],
      });
  }
  if (!groups.size) throw Error("No complete pairs");
  let seed = 42;
  return [...groups.values()].flatMap((group) => {
    for (let i = group.length - 1; i > 0; i--) {
      seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0;
      const j = Math.floor((seed / 4294967296) * (i + 1));
      [group[i], group[j]] = [group[j], group[i]];
    }
    return group.slice(0, limit);
  });
}
export function resume(rows, text) {
  const byId = new Map(rows.map((r) => [r.id, r])),
    updates = new Map();
  for (const item of lines(text)) {
    const row = byId.get(item.id);
    if (
      !row ||
      fields.some((k) => row[k] !== item[k]) ||
      updates.has(row) ||
      !labels.includes(item.label) ||
      (row.label && row.label !== item.label)
    )
      throw Error(
        "Labels conflict or sample differs. Use the original file and sample size.",
      );
    updates.set(row, item.label);
  }
  for (const [r, label] of updates) r.label = label;
}
export function fit(rows, minimum, precision) {
  if (
    !rows.length ||
    rows.some((r) => !labels.includes(r.label)) ||
    !Number.isSafeInteger(minimum) ||
    minimum < 1 ||
    !(precision > 0 && precision <= 1)
  )
    throw Error("Finish all labels and check the fit settings");
  const pairs = {};
  for (const key of new Set(rows.map(pair))) {
    const group = rows.filter((r) => pair(r) === key);
    const result = (pairs[key] = {
      threshold: null,
      samples: group.length,
      calls: 0,
      correct: 0,
    });
    const decisive = group.filter(({ votes: [a, b] }) => a * b > 0);
    for (const limit of [
      ...new Set(decisive.map(({ votes: [a, b] }) => Math.abs(a + b))),
    ].sort((a, b) => a - b)) {
      const calls = decisive.filter(
        ({ votes: [a, b] }) => Math.abs(a + b) >= limit,
      );
      const correct = calls.filter(
        (r) => r.label === (r.votes[0] > 0 ? "expected" : "reversed"),
      ).length;
      if (calls.length >= minimum && correct / calls.length >= precision) {
        Object.assign(result, {
          threshold: limit,
          calls: calls.length,
          correct,
        });
        break;
      }
    }
  }
  return { format: "direction/1", minimum, precision, pairs };
}
export function setupCalibration(download) {
  const el = (id) => document.getElementById(id);
  let rows = [],
    index = 0,
    dirty = false;
  const jsonl = () =>
    rows
      .filter((r) => r.label)
      .map(({ votes, ...r }) => JSON.stringify(r) + "\n")
      .join("");
  el("calibrate").onclick = () => el("direction").showModal();
  el("leave").onclick = () => el("direction").close();
  window.addEventListener("beforeunload", (e) => {
    if (dirty) {
      e.preventDefault();
      e.returnValue = true;
    }
  });
  function show() {
    const r = rows[index],
      done = rows.filter((r) => r.label).length;
    el("blindWork").hidden = false;
    el("position").textContent =
      `Pair ${index + 1} of ${rows.length} · ${done} labeled` +
      (dirty ? " · Export to save" : "");
    for (const [side, prefix] of [
      ["source", "from"],
      ["target", "to"],
    ]) {
      el(prefix + "Tag").textContent = r[side + "_lang"];
      el(prefix + "Text").textContent = r[side];
    }
    for (const button of el("choices").children)
      button.setAttribute(
        "aria-pressed",
        String(button.dataset.label === r.label),
      );
    el("backItem").disabled = !index;
    el("nextItem").disabled = index === rows.length - 1;
    el("labels").disabled = !done;
    el("fit").disabled = done !== rows.length;
    el("unrated").disabled = done === rows.length;
    el("blindStatus").textContent = "";
  }
  function advance() {
    for (let n = 1; n <= rows.length; n++) {
      const j = (index + n) % rows.length;
      if (!rows[j].label) {
        index = j;
        break;
      }
    }
    show();
  }
  for (const id of ["blindFile", "resumeLabels"]) {
    el(id).onchange = async (e) => {
      const file = e.target.files[0];
      e.target.value = "";
      if (!file) return;
      try {
        const text = await file.text();
        if (id === "blindFile") {
          const next = sample(text, Number(el("quota").value));
          if (dirty && !confirm("Discard unexported direction labels?")) return;
          rows = next;
          index = 0;
          dirty = false;
        } else {
          resume(rows, text);
          index = rows.findIndex((r) => !r.label);
          if (index < 0) index = 0;
        }
        el("metrics").textContent = "";
        show();
      } catch (error) {
        el("blindStatus").textContent = error.message;
      }
    };
  }
  for (const button of el("choices").children)
    button.onclick = () => {
      rows[index].label = button.dataset.label;
      dirty = true;
      el("metrics").textContent = "";
      advance();
    };
  el("backItem").onclick = () => {
    index--;
    show();
  };
  el("nextItem").onclick = () => {
    index++;
    show();
  };
  el("unrated").onclick = advance;
  el("labels").onclick = () => {
    download("labels.jsonl", jsonl());
    dirty = false;
    show();
  };
  el("fit").onclick = async () => {
    try {
      const profile = fit(
        rows,
        Number(el("support").value),
        Number(el("precision").value) / 100,
      );
      const digest = await crypto.subtle.digest(
        "SHA-256",
        new TextEncoder().encode(jsonl()),
      );
      profile.labels_sha256 = Array.from(new Uint8Array(digest), (b) =>
        b.toString(16).padStart(2, "0"),
      ).join("");
      download("profile.json", JSON.stringify(profile, null, 2));
      el("metrics").textContent =
        "Calibration sample only. Check separate documents before use.\n" +
        Object.entries(profile.pairs)
          .map(
            ([key, r]) =>
              key +
              " · " +
              (r.threshold === null
                ? "No qualifying threshold. Abstain."
                : `threshold ${r.threshold} · ${r.correct}/${r.calls} correct from ${r.samples} examples`),
          )
          .join("\n");
    } catch (error) {
      el("blindStatus").textContent = error.message;
    }
  };
}
