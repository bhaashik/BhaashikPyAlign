// Positions are UTF-16 offsets, as used by textarea.selectionStart.
export function check(ok, message) {
  if (!ok) throw Error(message);
}
const uid = () => crypto.randomUUID();
function boundary(text, pos) {
  check(
    Number.isInteger(pos) &&
      pos > 0 &&
      pos < text.length &&
      new Intl.Segmenter(undefined, { granularity: "grapheme" })
        .segment(text)
        .containing(pos).index === pos,
    "Place the cursor between complete characters",
  );
}
function token(text, start, id = uid()) {
  return { id, text, start, end: start + text.length };
}
export function segment(origin, text, id = uid()) {
  return {
    origin,
    text,
    id,
    units: Array.from(text.matchAll(/\S+/gu), (m) => token(m[0], m.index)),
  };
}
export const units = (r, k) => r[k].flatMap((s) => s.units);
export function verifySegment(s, ids) {
  function add(id) {
    check(
      typeof id === "string" && id.length && !ids.has(id),
      "Missing or duplicate segment or token ID",
    );
    ids.add(id);
  }
  add(s.id);
  let pos = 0;
  check(Array.isArray(s.units), "Missing tokens");
  for (const t of s.units) {
    add(t.id);
    check(
      Number.isInteger(t.start) &&
        t.start >= pos &&
        t.end === t.start + t.text.length &&
        typeof t.text === "string" &&
        /^\S+$/u.test(t.text) &&
        !s.text.slice(pos, t.start).trim() &&
        s.text.slice(t.start, t.end) === t.text,
      "Token does not match text in " + s.id,
    );
    if (pos === t.start && pos) boundary(s.text, pos);
    pos = t.end;
  }
  check(!s.text.slice(pos).trim(), "Missing token in " + s.id);
}
// Retain exact, unambiguous anchors outside a free-text replacement.
// Ambiguous repeats are deliberately left for human review.
export function replaceText(s, text) {
  if (text === s.text) return s;
  const next = segment(s.origin, text, s.id);
  let left = 0,
    right = 0;
  while (
    left < Math.min(text.length, s.text.length) &&
    text[left] === s.text[left]
  )
    left++;
  while (
    right < Math.min(text.length, s.text.length) &&
    text.at(-1 - right) === s.text.at(-1 - right)
  )
    right++;
  // In a run of identical words deletion/insertion can yield several
  // equally valid mappings. Exclude the entire overlap on both sides.
  const shorter = Math.min(text.length, s.text.length);
  const overlap = Math.max(0, left + right - shorter);
  left -= overlap;
  right -= overlap;
  const delta = text.length - s.text.length;
  const retained = [];
  for (const t of s.units) {
    const prefix = t.end <= left,
      suffix = t.start >= s.text.length - right;
    if ((!prefix && !suffix) || (prefix && suffix && delta)) continue;
    const start = t.start + (prefix ? 0 : delta);
    // Keep custom token boundaries only when the entire enclosing word survives.
    const word = next.units.find(
      (w) => w.start <= start && w.end >= start + t.text.length,
    );
    if (!word) continue;
    const oldStart = word.start - (start - t.start);
    if (
      oldStart < 0 ||
      s.text.slice(oldStart, oldStart + word.text.length) !== word.text ||
      (oldStart && /\S/u.test(s.text[oldStart - 1])) ||
      /\S/u.test(s.text[oldStart + word.text.length] ?? "")
    )
      continue;
    retained.push(token(t.text, start, t.id));
  }
  next.units = next.units.flatMap((w) => {
    const candidates = retained
      .filter((t) => t.start >= w.start && t.end <= w.end)
      .sort((a, b) => a.start - b.start);
    return candidates.length &&
      candidates[0].start === w.start &&
      candidates.at(-1).end === w.end &&
      candidates.every((t, i) => !i || candidates[i - 1].end === t.start)
      ? candidates
      : [w];
  });
  return next;
}
function rebase(list, delta) {
  return list.map((t) => token(t.text, t.start + delta, t.id));
}
export function editToken(r, action, { side, index, text, offset }) {
  check(
    ["source", "target"].includes(side) &&
      Number.isInteger(index) &&
      index >= 0,
    "Select a word",
  );
  let s;
  for (const part of r[side]) {
    if (index < part.units.length) {
      s = part;
      break;
    }
    index -= part.units.length;
  }
  check(s, "Select a word");
  const list = s.units,
    t = list[index],
    next = list[index + 1];
  let start = t.start,
    end = t.end,
    count = 1,
    replacement = [],
    value = "";
  if (action === "Split token") {
    boundary(t.text, offset);
    list.splice(
      index,
      1,
      token(t.text.slice(0, offset), start),
      token(t.text.slice(offset), start + offset),
    );
    return;
  }
  if (action === "Join tokens") {
    check(next, "Choose a word with a following word in the same segment");
    value = t.text + next.text;
    end = next.end;
    count = 2;
    replacement = [token(value, start)];
  } else if (action === "Remove token") {
    check(list.length > 1, "Remove the sentence to remove its only word");
    if (next) end = next.start;
    else start = list[index - 1].end;
  } else if (action === "Move token") {
    check(next, "No following word in this segment");
    const gap = s.text.slice(end, next.start);
    value = next.text + gap + t.text;
    end = next.end;
    count = 2;
    replacement = [
      token(next.text, start, next.id),
      token(t.text, start + next.text.length + gap.length, t.id),
    ];
  } else {
    check(
      typeof text === "string" && /^\S+$/u.test(text),
      "Enter a single non-empty word",
    );
    if (action === "Insert token") {
      start = end;
      count = 0;
      index++;
      value = " " + text;
      replacement = [token(text, start + 1)];
    } else {
      check(action === "Edit token", "Unknown token action");
      if (text === t.text) return;
      value = text;
      replacement = [token(text, start)];
    }
  }
  s.text = s.text.slice(0, start) + value + s.text.slice(end);
  s.units = [
    ...list.slice(0, index),
    ...replacement,
    ...rebase(list.slice(index + count), value.length - (end - start)),
  ];
}
export function editSegment(r, action, { side, index, offset, text }) {
  check(
    ["source", "target"].includes(side) &&
      Number.isInteger(index) &&
      index >= 0,
    "Select a sentence",
  );
  const list = r[side],
    s = list[index],
    next = list[index + 1];
  if (action === "Insert segment") {
    check(
      (s || (!list.length && !index)) &&
        typeof text === "string" &&
        text.trim(),
      "Enter a sentence",
    );
    list.splice(index + 1, 0, segment(r.origin, text));
    return;
  }
  check(s, "Select a sentence");
  if (action === "Remove segment") list.splice(index, 1);
  else if (action === "Split") {
    boundary(s.text, offset);
    const left = s.text.slice(0, offset),
      right = s.text.slice(offset);
    check(left.trim() && right.trim(), "Place the cursor between sentences");
    const a = segment(s.origin, left, s.id),
      b = segment(s.origin, right);
    a.units = s.units.filter((t) => t.end <= offset);
    b.units = rebase(
      s.units.filter((t) => t.start >= offset),
      -offset,
    );
    const cut = s.units.find((t) => t.start < offset && offset < t.end);
    if (cut) {
      a.units.push(token(left.slice(cut.start), cut.start));
      b.units.unshift(token(right.slice(0, cut.end - offset), 0));
    }
    list.splice(index, 1, a, b);
  } else {
    check(next, "Select a sentence with another segment after it");
    if (action === "Move segment") list.splice(index, 2, next, s);
    else {
      check(action === "Join segments", "Unknown sentence operation");
      const gap = /\s$/u.test(s.text) || /^\s/u.test(next.text) ? "" : " ";
      s.units.push(...rebase(next.units, s.text.length + gap.length));
      s.text += gap + next.text;
      list.splice(index + 1, 1);
    }
  }
}
