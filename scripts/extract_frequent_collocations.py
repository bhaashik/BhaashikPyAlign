#!/usr/bin/env python3
"""Extract frequent aligned word/word-group collocations from A3.final data."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Optional, Sequence

REPO_ROOT = Path(__file__).resolve().parents[2]
SRC_DIR = REPO_ROOT / "src"
if SRC_DIR.exists() and str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from bhaashik.align.utils.frequent_collocations import (  # noqa: E402
    FrequentCollocationExtractor,
    PairSpec,
    expand_pair_presets,
    parse_pair,
)


def selected_pairs(args: argparse.Namespace) -> list[PairSpec]:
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


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Extract frequent one-to-one, many-to-one, one-to-many, and "
            "many-to-many word-group alignments from reconstructed .A3.final files."
        )
    )
    parser.add_argument(
        "--alignment-root",
        required=True,
        help="Root containing per-pair word-aligned output directories",
    )
    parser.add_argument(
        "--output-root",
        required=True,
        help="Directory where per-pair collocation CSVs and reports will be written",
    )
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
        help="Pair preset to extract. Default is 'requested'.",
    )
    parser.add_argument("--pairs", nargs="*", type=parse_pair, help="Explicit src-tgt pairs")
    parser.add_argument("--threshold", type=int, default=5, help="Minimum occurrence count")
    parser.add_argument(
        "--direction",
        choices=["forward", "backward", "both"],
        default="both",
        help="Direction(s) to parse; backward is normalized back to src-tgt order",
    )
    parser.add_argument("--quiet", action="store_true")
    return parser


def run(args: argparse.Namespace) -> int:
    extractor = FrequentCollocationExtractor(threshold=args.threshold)
    output_root = Path(args.output_root)
    reports = extractor.extract_all(
        Path(args.alignment_root),
        selected_pairs(args),
        direction=args.direction,
    )
    for report in reports:
        extractor.write_pair_outputs(report, output_root)
        if not args.quiet:
            print(
                f"[{report.pair.name}] {len(report.alignments)} frequent, "
                f"{len(report.bidirectional_alignments)} bidirectional, "
                f"{len(report.direction_specific_alignments)} direction-specific"
            )
    return 0


def main(argv: Optional[Sequence[str]] = None) -> None:
    parser = build_parser()
    args = parser.parse_args(argv)
    raise SystemExit(run(args))


if __name__ == "__main__":
    main()
