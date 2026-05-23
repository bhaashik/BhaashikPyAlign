#!/usr/bin/env python3
"""
Check whether batch word-alignment outputs cover all expected input data.

The checker mirrors scripts/current/batch_word_align.py for pair discovery,
mixed CoNLL-U/plain-text input reading, and reconstructed output paths.
"""

from __future__ import annotations

import argparse
import csv
import importlib.util
import json
import re
import sys
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Optional, Sequence

SCRIPT_DIR = Path(__file__).resolve().parent
BATCH_SCRIPT = SCRIPT_DIR / "batch_word_align.py"


def _load_batch_module():
    spec = importlib.util.spec_from_file_location("batch_word_align", BATCH_SCRIPT)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Could not load {BATCH_SCRIPT}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


batch = _load_batch_module()

A3_METADATA_RE = re.compile(r"^# Sentence pair \((\d+)\) source length (\d+) target length (\d+) alignment score :")


@dataclass
class Issue:
    kind: str
    pair: str
    message: str
    file: Optional[str] = None
    direction: Optional[str] = None
    expected: Optional[int] = None
    actual: Optional[int] = None
    path: Optional[str] = None


@dataclass
class FileCoverage:
    source: str
    target: str
    output_rel_path: str
    expected_sentence_pairs: int
    forward_sentence_pairs: Optional[int] = None
    backward_sentence_pairs: Optional[int] = None
    sym_sentence_pairs: Optional[int] = None


@dataclass
class PairCoverage:
    pair: str
    pair_dir: Optional[str] = None
    expected_files: int = 0
    expected_sentence_pairs: int = 0
    complete_files: int = 0
    issues: list[Issue] = field(default_factory=list)
    files: list[FileCoverage] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.issues and self.complete_files == self.expected_files

    @property
    def missing_files(self) -> int:
        issue_files = {
            issue.file
            for issue in self.issues
            if issue.file and issue.kind.startswith("missing-")
        }
        return len(issue_files)

    @property
    def incomplete_files(self) -> int:
        issue_files = {
            issue.file
            for issue in self.issues
            if issue.file
            and (
                issue.kind.startswith("incomplete-")
                or issue.kind.startswith("malformed-")
            )
        }
        return len(issue_files)

    @property
    def missing_or_incomplete_sentence_pairs(self) -> int:
        total = 0
        for issue in self.issues:
            if issue.expected is None:
                continue
            actual = issue.actual if issue.actual is not None else 0
            total += max(issue.expected - actual, 0)
        return total


class SilentAudit:
    def __init__(self) -> None:
        self.records: list[dict[str, object]] = []

    def record(self, kind: str, message: str, **fields: object) -> None:
        self.records.append({"kind": kind, "message": message, **fields})

    @property
    def count(self) -> int:
        return len(self.records)


def parse_pair(value: str):
    return batch.parse_pair(value)


def iter_selected_pairs(args: argparse.Namespace):
    pairs = []
    if args.preset:
        pairs.extend(batch.expand_pair_presets(args.preset))
    if args.pairs:
        pairs.extend(args.pairs)
    if not pairs:
        pairs.extend(batch.expand_pair_presets(["requested"]))

    unique = {}
    for pair in pairs:
        unique[pair.name] = pair
    return list(unique.values())


def inspect_a3_file(path: Path) -> tuple[Optional[int], list[str]]:
    if not path.exists():
        return None, ["missing"]
    if not path.is_file():
        return None, ["not-a-file"]

    lines = path.read_text(encoding="utf-8").splitlines()
    issues: list[str] = []
    if len(lines) % 3 != 0:
        issues.append("line-count-not-multiple-of-3")

    complete_triplets = len(lines) // 3
    metadata_count = 0
    for index in range(0, len(lines), 3):
        triplet = lines[index:index + 3]
        if len(triplet) < 3:
            issues.append(f"incomplete-triplet-at-line-{index + 1}")
            continue
        if not A3_METADATA_RE.match(triplet[0]):
            issues.append(f"missing-metadata-at-line-{index + 1}")
        else:
            metadata_count += 1
        if not triplet[1].strip():
            issues.append(f"empty-source-line-at-line-{index + 2}")
        if "({" not in triplet[2]:
            issues.append(f"missing-alignment-line-at-line-{index + 3}")

    if metadata_count != complete_triplets:
        issues.append("metadata-count-mismatch")

    return metadata_count, issues


def output_paths(output_pair_dir: Path, pair, rel_path: str, *, expect_sym: bool) -> dict[str, Path]:
    paths = {
        "forward": batch.reconstructed_output_path(
            output_pair_dir,
            pair.name,
            rel_path,
            f".{pair.name}.tok.A3.final",
        ),
        "backward": batch.reconstructed_output_path(
            output_pair_dir,
            pair.reverse_name,
            rel_path,
            f".{pair.reverse_name}.tok.A3.final",
        ),
    }
    if expect_sym:
        paths["sym"] = batch.reconstructed_output_path(
            output_pair_dir,
            f"{pair.name}.sym",
            rel_path,
            f".{pair.name}.sym.tok.A3.final",
        )
    return paths


def add_count_issue(
    coverage: PairCoverage,
    *,
    kind: str,
    pair_name: str,
    direction: str,
    rel_path: str,
    expected: int,
    actual: Optional[int],
    path: Path,
    detail: str = "",
) -> None:
    suffix = f": {detail}" if detail else ""
    coverage.issues.append(
        Issue(
            kind=kind,
            pair=pair_name,
            direction=direction,
            file=rel_path,
            expected=expected,
            actual=actual,
            path=str(path),
            message=(
                f"{direction} output for {rel_path} expected {expected} "
                f"sentence pairs, found {actual}{suffix}"
            ),
        )
    )


def check_pair(args: argparse.Namespace, pair) -> PairCoverage:
    pair_dir = batch.find_pair_dir(Path(args.data_root), pair)
    coverage = PairCoverage(pair=pair.name, pair_dir=str(pair_dir) if pair_dir else None)

    if pair_dir is None:
        coverage.issues.append(
            Issue(
                kind="missing-pair-directory",
                pair=pair.name,
                message=f"Missing pair directory for {pair.name}",
            )
        )
        return coverage

    audit = SilentAudit()
    parallel_files = batch.find_parallel_files(pair_dir, pair, audit=audit)
    for record in audit.records:
        coverage.issues.append(
            Issue(
                kind=str(record["kind"]),
                pair=pair.name,
                message=str(record["message"]),
                path=str(record.get("expected_target") or record.get("source") or ""),
            )
        )

    output_pair_dir = Path(args.output_root) / pair.name

    for src_path, tgt_path, src_rel_path, tgt_rel_path in parallel_files:
        file_audit = SilentAudit()
        try:
            src_lines, tgt_lines = batch._read_parallel_lines(
                src_path,
                tgt_path,
                encoding=args.encoding,
                strict=False,
                audit=file_audit,
                pair=pair,
            )
        except Exception as exc:
            coverage.issues.append(
                Issue(
                    kind="input-read-error",
                    pair=pair.name,
                    file=str(src_rel_path),
                    path=str(src_path),
                    message=f"Could not read input pair {src_path} / {tgt_path}: {exc}",
                )
            )
            continue

        for record in file_audit.records:
            coverage.issues.append(
                Issue(
                    kind=str(record["kind"]),
                    pair=pair.name,
                    file=str(src_rel_path),
                    path=str(record.get("source") or src_path),
                    message=str(record["message"]),
                )
            )

        expected = len(src_lines)
        if expected == 0:
            continue

        coverage.expected_files += 1
        coverage.expected_sentence_pairs += expected
        rel_path = str(batch.output_base_relative_path(str(src_rel_path)))
        file_cov = FileCoverage(
            source=str(src_rel_path),
            target=str(tgt_rel_path),
            output_rel_path=rel_path,
            expected_sentence_pairs=expected,
        )

        file_complete = True
        for direction, path in output_paths(
            output_pair_dir,
            pair,
            rel_path,
            expect_sym=args.expect_sym,
        ).items():
            actual, a3_issues = inspect_a3_file(path)
            if direction == "forward":
                file_cov.forward_sentence_pairs = actual
            elif direction == "backward":
                file_cov.backward_sentence_pairs = actual
            else:
                file_cov.sym_sentence_pairs = actual

            if actual is None:
                add_count_issue(
                    coverage,
                    kind=f"missing-{direction}-alignment",
                    pair_name=pair.name,
                    direction=direction,
                    rel_path=rel_path,
                    expected=expected,
                    actual=actual,
                    path=path,
                    detail=", ".join(a3_issues),
                )
                file_complete = False
                continue

            malformed = [issue for issue in a3_issues if issue != "missing"]
            if malformed:
                coverage.issues.append(
                    Issue(
                        kind=f"malformed-{direction}-alignment",
                        pair=pair.name,
                        direction=direction,
                        file=rel_path,
                        expected=expected,
                        actual=actual,
                        path=str(path),
                        message=f"{direction} output for {rel_path} is malformed: {', '.join(malformed)}",
                    )
                )
                file_complete = False

            if actual != expected:
                add_count_issue(
                    coverage,
                    kind=f"incomplete-{direction}-alignment",
                    pair_name=pair.name,
                    direction=direction,
                    rel_path=rel_path,
                    expected=expected,
                    actual=actual,
                    path=path,
                )
                file_complete = False

        if file_complete:
            coverage.complete_files += 1
        coverage.files.append(file_cov)

    if args.concat_root:
        check_concatenated_outputs(args, pair, coverage)

    return coverage


def check_concatenated_outputs(args: argparse.Namespace, pair, coverage: PairCoverage) -> None:
    concat_pair_dir = Path(args.concat_root) / pair.name
    paths = {
        "forward-concat": concat_pair_dir / f"{pair.name}.tok.A3.final",
        "backward-concat": concat_pair_dir / f"{pair.reverse_name}.tok.A3.final",
    }
    if args.expect_sym:
        paths["sym-concat"] = concat_pair_dir / f"{pair.name}.sym.tok.A3.final"

    for direction, path in paths.items():
        actual, a3_issues = inspect_a3_file(path)
        expected = coverage.expected_sentence_pairs
        if actual is None or actual != expected or a3_issues:
            coverage.issues.append(
                Issue(
                    kind=f"incomplete-{direction}",
                    pair=pair.name,
                    direction=direction,
                    expected=expected,
                    actual=actual,
                    path=str(path),
                    message=(
                        f"{direction} expected {expected} sentence pairs, "
                        f"found {actual}; issues={', '.join(a3_issues) or 'none'}"
                    ),
                )
            )


def write_reports(args: argparse.Namespace, pair_coverages: list[PairCoverage]) -> None:
    if args.report_json:
        report_path = Path(args.report_json)
        report_path.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "ok": all(pair.ok for pair in pair_coverages),
            "pairs_checked": len(pair_coverages),
            "total_expected_files": sum(pair.expected_files for pair in pair_coverages),
            "total_complete_files": sum(pair.complete_files for pair in pair_coverages),
            "total_expected_sentence_pairs": sum(
                pair.expected_sentence_pairs for pair in pair_coverages
            ),
            "total_issues": sum(len(pair.issues) for pair in pair_coverages),
            "pairs": [asdict(pair) for pair in pair_coverages],
        }
        report_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    if args.report_jsonl:
        report_path = Path(args.report_jsonl)
        report_path.parent.mkdir(parents=True, exist_ok=True)
        lines = [
            json.dumps(asdict(issue), ensure_ascii=False)
            for pair in pair_coverages
            for issue in pair.issues
        ]
        report_path.write_text("\n".join(lines) + ("\n" if lines else ""), encoding="utf-8")

    if args.pair_csv:
        write_pair_csv(Path(args.pair_csv), pair_coverages)

    if args.missing_csv:
        write_missing_csv(Path(args.missing_csv), pair_coverages)


def write_pair_csv(path: Path, pair_coverages: list[PairCoverage]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(
            handle,
            fieldnames=[
                "pair",
                "status",
                "pair_dir",
                "expected_files",
                "complete_files",
                "missing_files",
                "incomplete_files",
                "expected_sentence_pairs",
                "missing_or_incomplete_sentence_pairs",
                "issue_count",
            ],
        )
        writer.writeheader()
        for coverage in pair_coverages:
            writer.writerow(
                {
                    "pair": coverage.pair,
                    "status": "complete" if coverage.ok else "incomplete",
                    "pair_dir": coverage.pair_dir or "",
                    "expected_files": coverage.expected_files,
                    "complete_files": coverage.complete_files,
                    "missing_files": coverage.missing_files,
                    "incomplete_files": coverage.incomplete_files,
                    "expected_sentence_pairs": coverage.expected_sentence_pairs,
                    "missing_or_incomplete_sentence_pairs": (
                        coverage.missing_or_incomplete_sentence_pairs
                    ),
                    "issue_count": len(coverage.issues),
                }
            )


def write_missing_csv(path: Path, pair_coverages: list[PairCoverage]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(
            handle,
            fieldnames=[
                "pair",
                "kind",
                "direction",
                "file",
                "expected_sentence_pairs",
                "actual_sentence_pairs",
                "missing_sentence_pairs",
                "path",
                "message",
            ],
        )
        writer.writeheader()
        for coverage in pair_coverages:
            for issue in coverage.issues:
                expected = issue.expected
                actual = issue.actual if issue.actual is not None else 0
                missing = max(expected - actual, 0) if expected is not None else ""
                writer.writerow(
                    {
                        "pair": issue.pair,
                        "kind": issue.kind,
                        "direction": issue.direction or "",
                        "file": issue.file or "",
                        "expected_sentence_pairs": expected if expected is not None else "",
                        "actual_sentence_pairs": issue.actual if issue.actual is not None else "",
                        "missing_sentence_pairs": missing,
                        "path": issue.path or "",
                        "message": issue.message,
                    }
                )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Check whether reconstructed word-alignment outputs fully cover "
            "the expected source/target data for selected language pairs."
        )
    )
    parser.add_argument("--data-root", required=True, help="Root containing src-tgt input directories")
    parser.add_argument("--output-root", required=True, help="Root containing reconstructed word-aligned output")
    parser.add_argument("--concat-root", help="Optional root containing concatenated .A3.final files")
    parser.add_argument(
        "--preset",
        action="append",
        choices=[
            "requested",
            "hindi-low-resource",
            "low-resource-to-hindi",
            "scheduled-all",
        ],
        default=None,
        help="Pair preset to check. Default is 'requested'.",
    )
    parser.add_argument("--pairs", nargs="*", type=parse_pair, help="Explicit src-tgt pairs to check")
    parser.add_argument("--encoding", default="utf-8")
    parser.add_argument("--expect-sym", action="store_true", help="Also require symmetrized per-file and concat outputs")
    parser.add_argument("--report-json", help="Write full JSON coverage report")
    parser.add_argument("--report-jsonl", help="Write issue records as JSON Lines")
    parser.add_argument(
        "--pair-csv",
        help=(
            "Write readable pair-level CSV statistics for pairs with missing "
            "files and/or missing word-aligned sentence pairs"
        ),
    )
    parser.add_argument(
        "--missing-csv",
        help=(
            "Write readable CSV listing pairs/files/directions whose sentence "
            "pairs have not been fully word aligned"
        ),
    )
    parser.add_argument("--quiet", action="store_true")
    return parser


def run(args: argparse.Namespace) -> int:
    pair_coverages: list[PairCoverage] = []
    for pair in iter_selected_pairs(args):
        coverage = check_pair(args, pair)
        pair_coverages.append(coverage)
        if not args.quiet:
            status = "ok" if coverage.ok else "issues"
            print(
                f"[{status}] {coverage.pair}: "
                f"{coverage.complete_files}/{coverage.expected_files} files, "
                f"{coverage.expected_sentence_pairs} sentence pairs, "
                f"{len(coverage.issues)} issues"
            )
            for issue in coverage.issues[:10]:
                print(f"  - {issue.kind}: {issue.message}", file=sys.stderr)
            if len(coverage.issues) > 10:
                print(f"  - ... {len(coverage.issues) - 10} more issues", file=sys.stderr)

    write_reports(args, pair_coverages)
    total_issues = sum(len(pair.issues) for pair in pair_coverages)
    incomplete_pairs = [pair.pair for pair in pair_coverages if not pair.ok]
    if not args.quiet:
        print(
            "[summary] "
            f"pairs={len(pair_coverages)}, incomplete_pairs={len(incomplete_pairs)}, "
            f"issues={total_issues}"
        )
    return 1 if incomplete_pairs or total_issues else 0


def main(argv: Optional[Sequence[str]] = None) -> None:
    parser = build_parser()
    args = parser.parse_args(argv)
    raise SystemExit(run(args))


if __name__ == "__main__":
    main()
