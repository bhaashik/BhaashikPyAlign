"""Build blind, paired translation comparisons from matched MT outputs."""

import argparse
import json
from collections import Counter
from pathlib import Path
import random
from .parallel import output_dir, write_lines, digest, manifest

FIELDS = ("source", "target", "source_lang", "target_lang", "document_id")


def load(path):
    items = {}
    for line in path.read_bytes().splitlines():
        if not line.strip():
            continue
        item = json.loads(line)
        rid = item["id"]
        if not isinstance(rid, str) or not rid.strip() or rid in items:
            raise ValueError("Duplicate or empty ID")
        items[rid] = item
    if not items:
        raise ValueError("Empty file")
    return items


def prepare(first, second, out, seed=42):
    a, b = load(first), load(second)
    if a.keys() != b.keys():
        raise ValueError("Different evaluation IDs")
    rng = random.Random(seed)
    order = sorted(a)
    rng.shuffle(order)
    blind = []
    key = []
    for i, rid in enumerate(order):
        x, y = a[rid], b[rid]
        if any(x[k] != y[k] for k in FIELDS) or not all(
            isinstance(r["prediction"], str) for r in (x, y)
        ):
            raise ValueError("Mismatched input or prediction")
        swap = bool(rng.getrandbits(1))
        left, right = (y, x) if swap else (x, y)
        item = dict(
            id=str(i + 1),
            source=x["source"],
            source_lang=x["source_lang"],
            target_lang=x["target_lang"],
            A=left["prediction"],
            B=right["prediction"],
        )
        blind.append(dict(item, choice="", reason=""))
        key.append(dict(item, origin=rid, first="B" if swap else "A"))
    with output_dir(out) as folder:
        write_lines(folder / "review.jsonl", blind)
        write_lines(folder / "private-key.jsonl", key)
        manifest(
            folder,
            format="bhaashik.preference/1",
            seed=seed,
            systems=[digest(first.read_bytes()), digest(second.read_bytes())],
        )


def tally(folder, review):
    key = folder / "private-key.jsonl"
    spec = json.loads((folder / "manifest.json").read_bytes())
    if digest(key.read_bytes()) != spec["sha256"][key.name]:
        raise ValueError("Key changed")
    expected, actual = load(key), load(review)
    if actual.keys() != expected.keys():
        raise ValueError("Incomplete review")
    counts = Counter()
    for rid, r in actual.items():
        saved = expected[rid]
        if any(r[k] != saved[k] for k in ("source", "source_lang", "target_lang", "A", "B")):
            raise ValueError("Edited prompt")
        vote = r["choice"]
        if vote not in ("A", "B", "tie", "neither", "skip"):
            raise ValueError("Invalid vote")
        if r["A"] == r["B"] and vote in ("A", "B"):
            raise ValueError("Identical outputs cannot have a winner")
        counts[
            ("first" if vote == saved["first"] else "second") if vote in ("A", "B") else vote
        ] += 1
    return dict(
        systems=spec["systems"], counts=dict(counts), review_sha256=digest(review.read_bytes())
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    subs = parser.add_subparsers(dest="mode", required=True)
    p = subs.add_parser("prepare")
    for name in ("first", "second", "output"):
        p.add_argument(name, type=Path)
    p.add_argument("--seed", type=int, default=42)
    t = subs.add_parser("tally")
    t.add_argument("folder", type=Path)
    t.add_argument("review", type=Path)
    a = parser.parse_args()
    if a.mode == "prepare":
        prepare(a.first, a.second, a.output, a.seed)
    else:
        print(json.dumps(tally(a.folder, a.review)))


if __name__ == "__main__":
    main()
