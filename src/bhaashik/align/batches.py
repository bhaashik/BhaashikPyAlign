"""Make private review queues by route and frozen split without approving rows."""

import argparse
from collections import defaultdict, Counter
import json
from pathlib import Path
import re
import unicodedata
from .parallel import digest, output_dir, manifest, write_lines, VERSION


def batches(plan, sources, out):
    raw = plan.read_bytes()
    spec = json.loads(raw)
    if spec.get("format") != "bhaashik.release/1" or spec.get("mode") != "plan":
        raise ValueError("Expected an MT split plan")
    if len(sources) != len(spec["sources"]):
        raise ValueError("Missing plan sources")
    index = {}
    for split in ("train", "dev", "test", "excluded"):
        for rid in (spec["excluded_ids"] if split == "excluded" else spec["assignments"][split]):
            if rid in index:
                raise ValueError("Overlapping assignments")
            index[rid] = split
    groups = defaultdict(list)
    seen = {}
    for path, expected in zip(sources, spec["sources"]):
        data = path.read_bytes()
        if digest(data) != expected:
            raise ValueError("Source checksum mismatch")
        for line in data.splitlines():
            if not line.strip():
                continue
            r = json.loads(line)
            split = index.pop(r["id"], None)
            if split is None:
                raise ValueError("Unexpected ID")
            if split == "excluded":
                continue
            for field in ("document_id", "source", "target"):
                text = " ".join(unicodedata.normalize("NFC", r[field]).casefold().split())
                k = ("doc" if field == "document_id" else "text", text)
                if not text or seen.setdefault(k, split) != split:
                    raise ValueError("Empty or overlapping document/text")
            tags = [r[k + "_lang"] for k in ("source", "target")]
            if r["parallel"]["format"] != VERSION or not all(
                re.fullmatch("[a-z]{3}_[A-Z][a-z]{3}", t) for t in tags
            ):
                raise ValueError("Expected tagged proposals")
            groups["-".join(tags), split].append(r)
    if index:
        raise ValueError("Missing assigned ID")
    with output_dir(out) as folder:
        summary = {}
        for (route, split), items in sorted(groups.items()):
            name = route + "/" + split + "-pending.jsonl"
            write_lines(folder / name, items)
            summary[name] = dict(
                rows=len(items),
                warnings=dict(Counter(f for r in items for f in r["parallel"]["flags"])),
            )
        manifest(
            folder, format="bhaashik.review-batches/1", plan_sha256=digest(raw), queues=summary
        )
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("source", type=Path, nargs="+")
    args = parser.parse_args()
    print(json.dumps(batches(args.plan, args.source, args.output), indent=2))


if __name__ == "__main__":
    main()
