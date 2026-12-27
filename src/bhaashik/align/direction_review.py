"""Blind direction review of a repeatable sample of parallel proposals."""

import argparse
import json
import random
from pathlib import Path

LABELS = dict(e="expected", r="reversed", m="mixed", u="uncertain")


def review(rows, output, limit=100, seed=42, ask=input):
    if limit < 1:
        raise ValueError("Use a positive sample size")
    groups = {}
    seen = set()
    for row in rows:
        if row["id"] in seen:
            raise ValueError("Duplicate proposal ID")
        seen.add(row["id"])
        if row["source"].strip() and row["target"].strip():
            groups.setdefault((row["source_lang"], row["target_lang"]), []).append(row)
    rng = random.Random(seed)
    with output.open("x", encoding="utf8") as stream:
        for (src, tgt), group in sorted(groups.items()):
            for row in rng.sample(group, min(len(group), limit)):
                item = {
                    k: row[k]
                    for k in ("id", "document_id", "source", "target", "source_lang", "target_lang")
                }
                prompt = f"\n{src}  {row['source']!r}\n{tgt}  {row['target']!r}\n[e]xpected [r]eversed [m]ixed [u]ncertain [q]uit > "
                while True:
                    choice = ask(prompt).strip().lower()
                    if choice == "q":
                        return
                    if choice in LABELS:
                        break
                item["label"] = LABELS[choice]
                print(json.dumps(item, ensure_ascii=False), file=stream, flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("proposals", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--limit", type=int, default=100)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()
    with args.proposals.open(encoding="utf8") as stream:
        review(
            (json.loads(line) for line in stream if line.strip()),
            args.output,
            args.limit,
            args.seed,
        )


if __name__ == "__main__":
    main()
