"""Coverage checks for reconstructed word-alignment output trees."""

from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Optional, Sequence

from bhaashik.align.formats.conllu import CoNLLUParser
from bhaashik.align.utils.frequent_collocations import (
    PairSpec,
    aliases_for,
    expand_pair_presets,
    parse_pair,
)

A3_METADATA_RE = re.compile(
    r"^# Sentence pair \((\d+)\) source length (\d+) target length (\d+) alignment score :"
)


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


def candidate_pair_dir_names(pair: PairSpec) -> list[str]:
    names: list[str] = []
    for src_name in aliases_for(pair.src):
        for tgt_name in aliases_for(pair.tgt):
            names.append(f"{src_name}-{tgt_name}")
    return list(dict.fromkeys(names))


def find_pair_dir(data_root: Path, pair: PairSpec) -> Optional[Path]:
    for name in candidate_pair_dir_names(pair):
        candidate = data_root / name
        if candidate.is_dir():
            return candidate
    return None


def find_language_root(pair_dir: Path, lang: str) -> Optional[Path]:
    aliases = {alias.lower() for alias in aliases_for(lang)}
    for child in sorted(pair_dir.iterdir()):
        if child.is_dir() and child.name.lower() in aliases:
            return child
    return None


def output_base_relative_path(src_rel_path: str) -> Path:
    return Path(src_rel_path)


def candidate_target_relative_paths(src_rel_path: Path, pair: PairSpec) -> list[Path]:
    candidates = [src_rel_path]
    src_aliases = aliases_for(pair.src)
    tgt_aliases = aliases_for(pair.tgt)
    rel_text = src_rel_path.as_posix()
    rel_variants = [rel_text]

    for src_alias in src_aliases:
        for tgt_alias in tgt_aliases:
            if src_alias == tgt_alias:
                continue
            for pattern, replacement in (
                (f"-{src_alias}_", f"-{tgt_alias}_"),
                (f"_{src_alias}_", f"_{tgt_alias}_"),
                (f"-{src_alias}-", f"-{tgt_alias}-"),
                (f"_{src_alias}-", f"_{tgt_alias}-"),
                (f"-{src_alias}.", f"-{tgt_alias}."),
                (f"_{src_alias}.", f"_{tgt_alias}."),
            ):
                if pattern in rel_text:
                    rel_variants.append(rel_text.replace(pattern, replacement))

    for variant in rel_variants:
        variant_path = Path(variant)
        candidates.append(variant_path)
        if variant_path.suffix.lower() == ".conllu":
            candidates.append(variant_path.with_suffix(".txt"))
        elif variant_path.suffix.lower() == ".txt":
            candidates.append(variant_path.with_suffix(".conllu"))

    return list(dict.fromkeys(candidates))


def find_target_file(
    tgt_root: Path,
    src_rel_path: Path,
    pair: PairSpec,
) -> tuple[Optional[Path], Path]:
    candidate_rels = candidate_target_relative_paths(src_rel_path, pair)
    for tgt_rel_path in candidate_rels:
        tgt_path = tgt_root / tgt_rel_path
        if tgt_path.exists() and tgt_path.is_file():
            return tgt_path, tgt_rel_path
    return None, candidate_rels[-1]


def should_skip_source_file(src_path: Path) -> bool:
    return src_path.suffix.lower() == ".txt" and src_path.with_suffix(".conllu").exists()


def _read_plain_or_conllu_lines(path: Path, *, encoding: str) -> list[str]:
    if path.suffix.lower() != ".conllu":
        return [line.strip() for line in path.read_text(encoding=encoding).splitlines()]

    parser = CoNLLUParser()
    sentences = parser.parse_file(str(path))
    return [sentence.get_text().strip() for sentence in sentences]


def find_parallel_files(
    pair_dir: Path,
    pair: PairSpec,
    *,
    audit: Optional[SilentAudit] = None,
) -> list[tuple[Path, Path, Path, Path]]:
    src_root = find_language_root(pair_dir, pair.src)
    tgt_root = find_language_root(pair_dir, pair.tgt)
    if src_root is None or tgt_root is None:
        if audit is not None:
            audit.record(
                "missing-language-root",
                f"Could not find source/target language roots in {pair_dir}",
                pair=pair.name,
                src_lang=pair.src,
                tgt_lang=pair.tgt,
            )
        return []

    candidates: list[tuple[Path, Path, Path, Path]] = []
    for src_path in sorted(src_root.rglob("*")):
        if not src_path.is_file():
            continue
        if should_skip_source_file(src_path):
            continue
        src_rel_path = src_path.relative_to(src_root)
        tgt_path, tgt_rel_path = find_target_file(tgt_root, src_rel_path, pair)
        if tgt_path is not None:
            candidates.append((src_path, tgt_path, src_rel_path, tgt_rel_path))
        elif audit is not None:
            audit.record(
                "missing-translation-file",
                f"Missing target file for {src_path}",
                pair=pair.name,
                source=str(src_path),
                expected_target=str(tgt_root / tgt_rel_path),
            )
    return candidates


def _read_parallel_lines(
    src_path: Path,
    tgt_path: Path,
    *,
    encoding: str,
    strict: bool,
    audit: SilentAudit,
    pair: PairSpec,
) -> tuple[list[str], list[str]]:
    src_raw = _read_plain_or_conllu_lines(src_path, encoding=encoding)
    tgt_raw = _read_plain_or_conllu_lines(tgt_path, encoding=encoding)
    if len(src_raw) != len(tgt_raw):
        message = (
            f"Line count mismatch for {src_path} and {tgt_path}: "
            f"{len(src_raw)} != {len(tgt_raw)}"
        )
        audit.record(
            "line-count-mismatch",
            message,
            pair=pair.name,
            source=str(src_path),
            target=str(tgt_path),
            source_lines=len(src_raw),
            target_lines=len(tgt_raw),
        )
        if strict:
            raise ValueError(message)
        return [], []

    src_lines: list[str] = []
    tgt_lines: list[str] = []
    for line_no, (src, tgt) in enumerate(zip(src_raw, tgt_raw), 1):
        if not src and not tgt:
            continue
        if not src or not tgt:
            audit.record(
                "partial-translation-line",
                f"Blank/nonblank mismatch at line {line_no}",
                pair=pair.name,
                source=str(src_path),
                target=str(tgt_path),
                line=line_no,
            )
            if strict:
                raise ValueError(f"Blank/nonblank mismatch at {src_path}:{line_no}")
            continue
        src_lines.append(src)
        tgt_lines.append(tgt)
    return src_lines, tgt_lines


def reconstructed_output_path(root: Path, direction: str, rel_path: str, suffix: str) -> Path:
    rel = Path(rel_path)
    return root / direction / rel.parent / f"{rel.name}{suffix}"


def iter_selected_pairs(args: argparse.Namespace) -> list[PairSpec]:
    pairs: list[PairSpec] = []
    if args.preset:
        pairs.extend(expand_pair_presets(args.preset))
    if args.pairs:
        pairs.extend(args.pairs)
    if not pairs:
        pairs.extend(expand_pair_presets(["requested"]))

    unique: dict[str, PairSpec] = {}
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
        triplet = lines[index : index + 3]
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


def output_paths(output_pair_dir: Path, pair: PairSpec, rel_path: str, *, expect_sym: bool) -> dict[str, Path]:
    paths = {
        "forward": reconstructed_output_path(
            output_pair_dir,
            pair.name,
            rel_path,
            f".{pair.name}.tok.A3.final",
        ),
        "backward": reconstructed_output_path(
            output_pair_dir,
            pair.reverse_name,
            rel_path,
            f".{pair.reverse_name}.tok.A3.final",
        ),
    }
    if expect_sym:
        paths["sym"] = reconstructed_output_path(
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


def check_pair(args: argparse.Namespace, pair: PairSpec) -> PairCoverage:
    pair_dir = find_pair_dir(Path(args.data_root), pair)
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
    parallel_files = find_parallel_files(pair_dir, pair, audit=audit)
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
            src_lines, tgt_lines = _read_parallel_lines(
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
        rel_path = str(output_base_relative_path(str(src_rel_path)))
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


def check_concatenated_outputs(
    args: argparse.Namespace,
    pair: PairSpec,
    coverage: PairCoverage,
) -> None:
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
        report_path.write_text(
            json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )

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
    add_coverage_arguments(parser)
    return parser


def add_coverage_arguments(parser: argparse.ArgumentParser) -> None:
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
    parser.add_argument("--encoding", default="utf-8", help="Input text encoding (default: utf-8)")
    parser.add_argument(
        "--expect-sym",
        action="store_true",
        help="Also require symmetrized per-file and concatenated outputs",
    )
    parser.add_argument("--report-json", help="Write full JSON coverage report")
    parser.add_argument("--report-jsonl", help="Write issue records as JSON Lines")
    parser.add_argument(
        "--pair-csv",
        help="Write pair-level CSV statistics for complete and incomplete pairs",
    )
    parser.add_argument(
        "--missing-csv",
        help="Write CSV details for missing or incomplete files/sentence pairs",
    )
    parser.add_argument("--quiet", action="store_true", help="Suppress per-pair progress output")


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
