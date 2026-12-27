"""Portable parallel corpus preparation. Only the standard library is required."""

import argparse
import csv
import hashlib
import io
import itertools
import json
from pathlib import Path
import re
import subprocess
import tempfile
import unicodedata
import xml.etree.ElementTree as ET
from collections import Counter
from contextlib import contextmanager

SIDES = ("source", "target")
VERSION = "bhaashik.parallel/1"
FIELDS = (
    "source_lang",
    "target_lang",
    "document_id",
    "domain",
    "license",
    "provenance",
)


def encode(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, allow_nan=False)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def write_lines(path, items):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", encoding="utf8", newline="\n") as stream:
        for item in items:
            stream.write(encode(item) + "\n")


@contextmanager
def output_dir(path):
    path = Path(path)
    if path.exists():
        raise FileExistsError(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=path.parent) as tmp:
        folder = Path(tmp) / "bundle"
        folder.mkdir()
        yield folder
        if path.exists():
            raise FileExistsError(path)
        folder.rename(path)


def manifest(folder, **details):
    details["sha256"] = {
        p.relative_to(folder).as_posix(): digest(p.read_bytes())
        for p in folder.rglob("*")
        if p.is_file()
    }
    (folder / "manifest.json").write_text(encode(details) + "\n", encoding="utf8")


def xml_rows(text, kind, languages):
    def tag(elem):
        return elem.tag.split("}")[-1]

    root = ET.fromstring(text)
    for unit in root.iter():
        if kind == "tmx" and tag(unit) == "tu":
            values = {}
            for variant in unit:
                if tag(variant) != "tuv":
                    continue
                language = variant.get(
                    "{http://www.w3.org/XML/1998/namespace}lang",
                    variant.get("lang", ""),
                ).lower()
                if language in values:
                    raise ValueError("Duplicate TMX language")
                values[language] = next(
                    ("".join(el.itertext()) for el in variant if tag(el) == "seg"), ""
                )
            if not all(languages) or not any(k in values for k in languages):
                raise ValueError("Specify matching TMX languages with --tmx-languages")
            yield dict(zip(SIDES, (values.get(k, "") for k in languages)))
        elif kind == "xliff" and tag(unit) in ("trans-unit", "segment"):
            yield {tag(el): "".join(el.itertext()) for el in unit if tag(el) in SIDES}


def read_records(text, kind, target=None, languages=()):
    if kind == "paired":
        if target is None:
            raise ValueError("Supply a target file")
        for pair in itertools.zip_longest(text.splitlines(), target.splitlines()):
            yield dict(zip(SIDES, pair))
    elif kind in ("csv", "tsv"):
        for n, cols in enumerate(
            csv.reader(
                io.StringIO(text, newline=""),
                delimiter="," if kind == "csv" else "\t",
                strict=True,
            ),
            1,
        ):
            if not cols:
                cols = ["", ""]
            if len(cols) != 2:
                raise ValueError(f"Expected two columns at record {n}")
            yield dict(zip(SIDES, cols))
    elif kind == "jsonl":
        for line in text.split("\n"):
            if line.strip():
                yield json.loads(line)
    elif kind == "json":
        data = json.loads(text)
        if not isinstance(data, list):
            raise ValueError("Expected a JSON array")
        yield from data
    elif kind in ("tmx", "xliff"):
        yield from xml_rows(text, kind, languages)
    else:
        raise ValueError("Unknown input format")


def segment_text(text, mode="line"):
    """Offsets are Unicode code points within the decoded input field."""
    if text is None:
        return
    start = 0
    if mode == "indic":
        for match in re.finditer(r"(?<=[।॥.!?])\s+(?=\S)", text):
            yield start, match.end(), text[start : match.end()]
            start = match.end()
    elif mode != "line":
        raise ValueError("Unknown segmentation")
    yield start, len(text), text[start:]


def diagnostics(row, language_detector=None):
    flags = []
    a, b = (row[k] for k in SIDES)
    if not a.strip() or not b.strip():
        flags.append("unmatched")
    else:
        if a.strip() == b.strip():
            flags.append("identical")
        if max(len(a), len(b)) > 3 * min(len(a), len(b)):
            flags.append("length-ratio")
        if sorted(re.findall(r"\d+", a)) != sorted(re.findall(r"\d+", b)):
            flags.append("numbers")
    for k in SIDES:
        lang = row.get(k + "_lang", "")
        if (
            lang.endswith("_Deva")
            and row[k].strip()
            and not re.search("[\u0900-\u097f]", row[k])
        ):
            flags.append(k + "-script")
        if (
            language_detector
            and lang
            and row[k].strip()
            and language_detector(row[k]) != lang
        ):
            flags.append(k + "-language")
        for s in row["parallel"][k]:
            if s["raw"] != s["text"]:
                flags.append("unicode")
            if s["raw"] != s["raw"].strip() or re.search(r"\s{2,}", s["raw"]):
                flags.append("whitespace")
    if any(len(row["parallel"][k]) != 1 for k in SIDES):
        flags.append("segmentation")
    return sorted(set(flags))


def prepare(
    records, corpus, segmentation="line", defaults=None, language_detector=None
):
    """Build lossless proposals without discarding duplicates or gaps."""
    if not isinstance(corpus, str) or not corpus.strip():
        raise ValueError("Supply a corpus name")
    rows = []
    ids = set()
    paragraph = 1
    for n, record in enumerate(records, 1):
        if (
            not isinstance(record, dict)
            or not any(k in record for k in SIDES)
            or "parallel" in record
        ):
            raise ValueError(f"Invalid record {n}")
        row = {**(defaults or {}), **record}
        rid = row.setdefault("id", f"{corpus}:{n}")
        row.setdefault("document_id", corpus)
        row.setdefault("provenance", corpus)
        if (
            any(
                not isinstance(row[k], str) or not row[k].strip()
                for k in ("id", "document_id")
            )
            or rid in ids
        ):
            raise ValueError(f"Missing or duplicate identity at record {n}")
        ids.add(rid)
        if any(k + "_lang" in row for k in SIDES) and not all(
            re.fullmatch("[a-z]{3}_[A-Z][a-z]{3}", row.get(k + "_lang") or "")
            for k in SIDES
        ):
            raise ValueError("Supply both language_Script tags")
        if not any(row.get(k) is not None for k in SIDES) or any(
            row.get(k) is not None and not isinstance(row[k], str) for k in SIDES
        ):
            raise ValueError(f"Expected source or target text at record {n}")
        if "domain" in row and (
            not isinstance(row["domain"], str) or not row["domain"].strip()
        ):
            raise ValueError("Invalid domain")
        info = dict(format=VERSION, corpus=corpus, method="preserve", score=None)
        row["parallel"] = info
        for k in SIDES:
            parts = []
            for start, end, raw in segment_text(row.get(k), segmentation):
                parts.append(
                    dict(
                        id=encode([corpus, rid, k, start]),
                        record_id=rid,
                        document_id=row["document_id"],
                        paragraph=row.get("paragraph_id", paragraph),
                        start=start,
                        end=end,
                        raw=raw,
                        text=unicodedata.normalize("NFC", raw),
                    )
                )
            info[k] = parts
            row[k] = "".join(s["text"] for s in parts)
        if not any(row[k].strip() for k in SIDES):
            paragraph += 1
        info["flags"] = diagnostics(row, language_detector)
        if isinstance(row.get("recovery"), dict) and "documents" in row["recovery"]:
            info["flags"].append("trace-provisional")
        rows.append(row)
    if not rows:
        raise ValueError("Empty input")
    counts = Counter((r["source"].strip(), r["target"].strip()) for r in rows)
    for r in rows:
        if counts[r["source"].strip(), r["target"].strip()] > 1:
            r["parallel"]["flags"].append("duplicate")
    duplicates = {doc for group in duplicate_documents(rows) for doc in group}
    for row in rows:
        if row["document_id"] in duplicates:
            row["parallel"]["flags"].append("duplicate-document")
    return rows


def duplicate_documents(rows):
    """Group distinct IDs with the same ordered NFC sentence pairs and language tags."""
    docs = {}
    for r in rows:
        docs.setdefault(r["document_id"], []).append(
            tuple((r.get(k + "_lang"), " ".join(r[k].split())) for k in SIDES)
        )
    groups = {}
    for doc, pairs in docs.items():
        groups.setdefault(tuple(pairs), []).append(doc)
    return [group for group in groups.values() if len(group) > 1]


def ingest(
    source,
    out,
    *,
    corpus,
    kind="jsonl",
    target=None,
    segmentation="line",
    defaults=None,
    languages=(),
):
    if not corpus.strip() or (kind == "paired") != (target is not None):
        raise ValueError("Check corpus name and paired input paths")
    inputs = [Path(source)] + ([Path(target)] if target else [])
    data = [x.read_bytes() for x in inputs]
    text = [x.decode("utf-8-sig") for x in data]
    rows = prepare(
        read_records(text[0], kind, text[1] if target else None, languages),
        corpus,
        segmentation,
        defaults,
    )
    with output_dir(out) as folder:
        (folder / "originals").mkdir()
        for i, content in enumerate(data):
            (folder / "originals" / SIDES[i]).write_bytes(content)
        for k in SIDES:
            write_lines(
                folder / f"segments/{k}.jsonl",
                (s for r in rows for s in r["parallel"][k]),
            )
        write_lines(folder / "proposals.jsonl", rows)
        write_lines(
            folder / "unmatched.jsonl",
            (r for r in rows if "unmatched" in r["parallel"]["flags"]),
        )
        counts = Counter(flag for r in rows for flag in r["parallel"]["flags"])
        (folder / "diagnostics.json").write_text(encode(counts), encoding="utf8")
        manifest(
            folder,
            format=VERSION,
            corpus=corpus,
            kind=kind,
            segmentation=segmentation,
            records=len(rows),
            duplicate_documents=duplicate_documents(rows),
            inputs=[x.name for x in inputs],
            defaults=defaults,
            languages=languages,
        )


def finalize(project, out):
    """Reuse the exact browser validator and export predicates, offline."""
    script = Path(__file__).with_name("review") / "finalize.mjs"
    with output_dir(out) as folder:
        data = json.loads(Path(project).read_text(encoding="utf8"))
        if data.get("format") != "bhaashik.review/2":
            raise ValueError(
                "Open and save this project in PyAlign review version 2 first"
            )
        (folder / "review.json").write_text(encode(data), encoding="utf8")
        subprocess.run(["node", str(script), str(folder)], check=True)
        counts = json.loads((folder / "counts.json").read_text(encoding="utf8"))
        manifest(folder, format="bhaashik.review-export/1", counts=counts)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    run = sub.add_parser("prepare")
    run.add_argument("source")
    run.add_argument("out")
    run.add_argument("--corpus", required=True)
    run.add_argument(
        "--kind",
        choices=["paired", "json", "jsonl", "csv", "tsv", "tmx", "xliff"],
        default="jsonl",
    )
    run.add_argument("--target")
    run.add_argument("--tmx-languages", nargs=2, default=[], type=str.lower)
    run.add_argument("--segmentation", choices=["line", "indic"], default="line")
    for key in FIELDS:
        run.add_argument("--" + key.replace("_", "-"))
    review = sub.add_parser("start-review")
    review.add_argument("proposals")
    review.add_argument("output")
    review.add_argument(
        "--accept-min-score",
        type=float,
        help="Opt in to automated MT approvals for clean DP 1:1 matches",
    )
    finish = sub.add_parser("finalize")
    finish.add_argument("project")
    finish.add_argument("out")
    args = parser.parse_args()
    if args.command == "start-review":
        script = Path(__file__).with_name("review") / "start-review.mjs"
        cmd = ["node", str(script), args.proposals, args.output]
        if args.accept_min_score is not None:
            cmd.append(str(args.accept_min_score))
        subprocess.run(cmd, check=True)
    elif args.command == "finalize":
        finalize(args.project, args.out)
    else:
        ingest(
            args.source,
            args.out,
            corpus=args.corpus,
            kind=args.kind,
            target=args.target,
            segmentation=args.segmentation,
            defaults={k: vars(args)[k] for k in FIELDS if vars(args)[k]},
            languages=args.tmx_languages,
        )


if __name__ == "__main__":
    main()
