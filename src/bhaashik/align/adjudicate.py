"""Reconcile two independent blind direction reviews against a frozen sample."""

import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path

from .direction_review import LABELS

FIELDS = ("id", "source", "target", "source_lang", "target_lang", "document_id")


def index(path):
    result = {}
    for line in path.read_bytes().splitlines():
        if not line.strip():
            continue
        r = json.loads(line)
        if not isinstance(r.get("id"), str) or not r["id"].strip() or r["id"] in result:
            raise ValueError("Missing or duplicate ID")
        result[r["id"]] = r
    return result


def reconcile(sample, first, second, reviewers, resolutions=None, judge=None):
    names = [s.strip().casefold() for s in reviewers]
    if judge is not None:
        names.append(judge.strip().casefold())
    if (
        len(reviewers) != 2
        or len(set(names)) != len(names)
        or any(not n or n == "anonymous" or n.startswith("automatic") for n in names)
    ):
        raise ValueError("Use distinct named reviewers")
    if (resolutions is None) != (judge is None):
        raise ValueError("Supply both resolutions and adjudicator")
    if not sample or set(first) != set(sample) or set(second) != set(sample):
        raise ValueError("Each reviewer must cover exactly the frozen sample")
    resolutions = resolutions or {}
    conflicts = []
    final = []
    counts = Counter()
    used = set()
    for key, r in sample.items():
        base = {f: r[f] for f in FIELDS}
        if any(not isinstance(v, str) or not v.strip() for v in base.values()):
            raise ValueError("Incomplete sample record")
        votes = []
        for review in (first, second):
            item = review[key]
            if (
                any(item.get(f) != v for f, v in base.items())
                or item.get("label") not in LABELS.values()
            ):
                raise ValueError(f"Invalid or changed judgment at {key}")
            votes.append(item["label"])
        counts["/".join(votes)] += 1
        result = dict(base, reviewers=list(reviewers), votes=votes)
        if votes[0] == votes[1]:
            result["label"] = votes[0]
        elif key in resolutions:
            decision = resolutions[key]
            if (
                decision.get("label") not in LABELS.values()
                or not isinstance(decision.get("reason"), str)
                or not decision["reason"].strip()
                or any(decision.get(f) != v for f, v in result.items())
            ):
                raise ValueError(f"Stale or incomplete resolution at {key}")
            result.update(label=decision["label"], reason=decision["reason"], adjudicator=judge)
            used.add(key)
        else:
            conflicts.append(dict(result, label="", reason=""))
            continue
        final.append(result)
    if used != set(resolutions):
        raise ValueError("Unexpected resolution")
    return conflicts, final, dict(counts)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("sample", "first", "second", "output"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--reviewers", nargs=2, required=True)
    parser.add_argument("--resolutions", type=Path)
    parser.add_argument("--judge")
    a = parser.parse_args()
    paths = [a.sample, a.first, a.second]
    if a.first.samefile(a.second):
        parser.error("Supply two independent exports")
    conflicts, final, counts = reconcile(
        *(index(p) for p in paths),
        a.reviewers,
        index(a.resolutions) if a.resolutions else None,
        a.judge,
    )
    if a.resolutions:
        paths.append(a.resolutions)
    a.output.mkdir()
    path = a.output / ("conflicts.jsonl" if conflicts else "labels.jsonl")
    path.write_bytes(
        b"".join(json.dumps(r, ensure_ascii=False).encode() + b"\n" for r in (conflicts or final))
    )
    digest = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
    report = dict(
        reviewers=a.reviewers,
        judge=a.judge,
        counts=counts,
        unresolved=len(conflicts),
        inputs=[digest(p) for p in paths],
        output_sha256=digest(path),
    )
    (a.output / "report.json").write_text(json.dumps(report, indent=2), encoding="utf8")
    print(path)
    if conflicts:
        raise SystemExit(2)


if __name__ == "__main__":
    main()
