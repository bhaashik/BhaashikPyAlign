"""
Unified entry script for BhaashikPyAlign word alignment tasks.

This script exposes sentence, file, and directory alignment (forward/backward/sym)
with optional tokenizer selection (whitespace or IndicNLP) and fast_align/awesome-align backends.

Usage examples:
    python run_word_aligner.py sentence --src "the cat sat" --tgt "le chat assis"
    python run_word_aligner.py file --src-file data/src.txt --tgt-file data/tgt.txt --output-dir out
    python run_word_aligner.py dir --src-dir data/eng --tgt-dir data/fra --output-root out --src-lang eng --tgt-lang fra
    python run_word_aligner.py sentence --src "मैं घर जाता हूं" --tgt "हम घर जाईं" --tokenizer indicnlp --src-lang-code hi --tgt-lang-code bho
"""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Iterable, Optional

# Use the old API from align_pipeline (handles tokenization internally)
from bhaashik_py_align.align.word.align_pipeline import (
    WordAligner,
    WordAlignmentModel,
    FileWordAligner,
    DirectoryWordAligner,
)
from bhaashik_py_align.align.word.tokenizer import WordTokenizer, TokenizerChoice


def _parse_fast_align_args(arg_string: Optional[str]) -> Optional[Iterable[str]]:
    """Split extra fast_align args string into a list."""
    return arg_string.split() if arg_string else None


def _build_tokenizer(choice: str, custom: Optional[WordTokenizer] = None) -> WordTokenizer:
    """Construct a tokenizer from choice or pass through an existing one."""
    if custom:
        return custom
    return WordTokenizer(tokenizer=TokenizerChoice(choice))


def _make_aligner(args) -> WordAligner:
    """Instantiate a WordAligner from CLI args."""
    tokenizer = _build_tokenizer(args.tokenizer)
    return WordAligner(
        model=WordAlignmentModel(args.aligner),
        awesome_model=args.awesome_model,
        cache_dir=args.cache_dir,
        align_layer=args.align_layer,
        extraction=args.extraction,
        softmax_threshold=args.softmax_threshold,
        device=args.device,
        fast_align_bin=args.fast_align_bin,
        fast_align_args=_parse_fast_align_args(args.fast_align_args),
        tokenizer=tokenizer,
        tokenizer_choice=TokenizerChoice(args.tokenizer),
        src_lang_code=args.src_lang_code,
        tgt_lang_code=args.tgt_lang_code,
    )


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Run word alignment (awesome-align / fast_align) with tokenization.")
    subparsers = parser.add_subparsers(dest="command", required=True)

    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--aligner", choices=[m.value for m in WordAlignmentModel], default="awesome")
    common.add_argument("--awesome-model", default="bert-base-multilingual-cased")
    common.add_argument("--cache-dir", default=None)
    common.add_argument("--align-layer", type=int, default=8)
    common.add_argument("--extraction", choices=["softmax", "entmax15"], default="softmax")
    common.add_argument("--softmax-threshold", type=float, default=0.001)
    common.add_argument("--device", default=None)
    common.add_argument("--fast-align-bin", default=None)
    common.add_argument("--fast-align-args", default="")
    common.add_argument(
        "--tokenizer",
        choices=[c.value for c in TokenizerChoice],
        default=TokenizerChoice.WHITESPACE.value,
        help="Tokenization strategy (whitespace or indicnlp).",
    )
    common.add_argument("--src-lang-code", default=None, help="Source language code (for IndicNLP tokenizer).")
    common.add_argument("--tgt-lang-code", default=None, help="Target language code (for IndicNLP tokenizer).")

    p_sentence = subparsers.add_parser("sentence", parents=[common], help="Align a single sentence pair.")
    p_sentence.add_argument("--src", required=True, help="Source sentence.")
    p_sentence.add_argument("--tgt", required=True, help="Target sentence.")

    p_file = subparsers.add_parser("file", parents=[common], help="Align a single file pair (one sentence per line).")
    p_file.add_argument("--src-file", required=True)
    p_file.add_argument("--tgt-file", required=True)
    p_file.add_argument("--output-dir", required=True)
    p_file.add_argument("--base-name", default=None)
    p_file.add_argument("--verbose", action="store_true")

    p_dir = subparsers.add_parser(
        "dir",
        parents=[common],
        help=(
            "Align nested parallel directories (separate source/target files). "
            "Writes forward/backward/sym .A3.final under <output_root>/alignments/<src-lang>-<tgt-lang>/..."
        ),
        description=(
            "Traverse two directory trees that mirror each other (e.g., data/src/<...> and data/tgt/<...>). "
            "Each file pair is aligned line-by-line; no delimiter is required because source and target sentences "
            "live in separate files. Outputs are forward (.A3.final), backward (.tgt-src.A3.final), and symmetrized "
            "(.sym.A3.final) files preserving the relative paths under <output_root>/alignments/<src-lang>-<tgt-lang>/."
        ),
    )
    p_dir.add_argument("--src-dir", required=True)
    p_dir.add_argument("--tgt-dir", required=True)
    p_dir.add_argument("--output-root", required=True)
    p_dir.add_argument("--src-lang", required=True)
    p_dir.add_argument("--tgt-lang", required=True)
    p_dir.add_argument("--verbose", action="store_true")
    p_dir.add_argument("--dry-run", action="store_true")
    p_dir.add_argument(
        "--allow-length-mismatch",
        action="store_true",
        help="Skip files with mismatched line counts instead of raising an error.",
    )

    return parser


def main(argv: Optional[list[str]] = None) -> None:
    parser = _build_parser()
    args = parser.parse_args(argv)
    aligner = _make_aligner(args)

    if args.command == "sentence":
        fwd, bwd, sym = aligner.align_bidirectional(args.src, args.tgt, position=1)
        print("=== Forward ===")
        print(str(fwd).strip())
        print("\n=== Backward ===")
        print(str(bwd).strip())
        print("\n=== Symmetrized ===")
        print(str(sym).strip())
        return

    if args.command == "file":
        file_aligner = FileWordAligner(aligner)
        file_aligner.align_file(
            Path(args.src_file),
            Path(args.tgt_file),
            Path(args.output_dir),
            base_name=args.base_name,
            verbose=args.verbose,
        )
        return

    if args.command == "dir":
        dir_aligner = DirectoryWordAligner(aligner, strict_lengths=not args.allow_length_mismatch)
        dir_aligner.align_directories(
            Path(args.src_dir),
            Path(args.tgt_dir),
            Path(args.output_root),
            args.src_lang,
            args.tgt_lang,
            verbose=args.verbose,
            dry_run=args.dry_run,
        )
        return

    parser.error("Unknown command")


if __name__ == "__main__":
    main()
