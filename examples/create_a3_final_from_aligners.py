"""
Create a GIZA++ A3.final file from awesome-align or fast_align outputs.

Input: a parallel text file with one sentence pair per line separated by a tab
       (default) or a custom delimiter.

Usage:
    python examples/create_a3_final_from_aligners.py \\
        --input data/parallel.txt \\
        --output output.A3.final \\
        --aligner awesome \\
        --awesome-model bert-base-multilingual-cased

    python examples/create_a3_final_from_aligners.py \\
        --input data/parallel.txt \\
        --output output.A3.final \\
        --aligner fast \\
        --fast-align-bin /path/to/fast_align

    # With IndicNLP tokenizer (requires indic-nlp-library)
    python examples/create_a3_final_from_aligners.py \\
        --input data/parallel.txt \\
        --output output.A3.final \\
        --tokenizer indicnlp --src-lang-code hi --tgt-lang-code bho

Notes:
- awesome-align will download a model on first run (~700MB) and requires PyTorch.
- fast_align must be compiled separately; set FAST_ALIGN_BIN env var or --fast-align-bin.
"""

from __future__ import annotations

import argparse
import os
from pathlib import Path
from typing import List, Tuple, Optional

from bhaashik_py_align import (
    AwesomeAlignWrapper,
    FastAlignWrapper,
    GIZAPPA3FinalFile,
    GIZAPPUtils,
    Pair,
    WordAlignedSentenceStringPair,
    WordTokenizer,
    TokenizerChoice,
)


def read_parallel_file(path: Path, delimiter: str) -> List[Tuple[str, str]]:
    """Read parallel lines separated by delimiter; skip blanks/comments."""
    pairs: List[Tuple[str, str]] = []
    with path.open(encoding="utf-8") as fh:
        for line_num, line in enumerate(fh, 1):
            line = line.rstrip("\n")
            if not line or line.lstrip().startswith("#"):
                continue
            if delimiter in line:
                src, tgt = line.split(delimiter, 1)
            else:
                raise ValueError(f"Line {line_num} missing delimiter '{delimiter}': {line!r}")
            pairs.append((src.strip(), tgt.strip()))
    return pairs


def build_aligner(args):
    """Instantiate the requested aligner."""
    if args.aligner == "awesome":
        return AwesomeAlignWrapper(
            model_name_or_path=args.awesome_model,
            cache_dir=args.cache_dir,
            align_layer=args.align_layer,
            extraction=args.extraction,
            softmax_threshold=args.softmax_threshold,
            device=args.device,
        )

    # fast_align
    binary_path = args.fast_align_bin or os.getenv("FAST_ALIGN_BIN", "fast_align")
    extra_args = args.fast_align_args.split() if args.fast_align_args else None
    return FastAlignWrapper(binary_path=binary_path, extra_args=extra_args)


def _blank_target_line(target_tokens: List[str]) -> str:
    """Return a GIZA++ target line with empty alignments."""
    return " ".join(f"{tok} ({{ }})" for tok in target_tokens)


def _symmetrize_pair(
    forward_pair: WordAlignedSentenceStringPair,
    backward_pair: WordAlignedSentenceStringPair,
) -> WordAlignedSentenceStringPair:
    """Create a symmetrized WordAlignedSentenceStringPair via GDFA."""
    src_to_tgt = forward_pair.get_aligned_indices_for_sentence_pair()

    # Reverse backward alignments to match original orientation
    tgt_to_src_original = {
        Pair(p.second, p.first) for p in backward_pair.get_aligned_indices_for_sentence_pair()
    }

    sym_indices = GIZAPPUtils.symmetrize_alignment_indices_gdfa(src_to_tgt, tgt_to_src_original)

    src_sentence = forward_pair.get_src_sentence() or ""
    target_tokens = [forward_pair.get_target_unit(i) for i in range(forward_pair.tgt_sentence_length)]
    target_tokens = [tok for tok in target_tokens if tok is not None]

    sym_pair = WordAlignedSentenceStringPair(
        forward_pair.get_metadata() or "",
        src_sentence,
        _blank_target_line(target_tokens),
    )

    for pair in sym_indices:
        sym_pair.add_alignment(pair.first, pair.second)

    return sym_pair


def process_parallel_directories(
    src_dir: Path,
    tgt_dir: Path,
    output_root: Path,
    src_lang: str,
    tgt_lang: str,
    aligner,
    verbose: bool = False,
    dry_run: bool = False,
    word_tokenizer: Optional[WordTokenizer] = None,
    src_lang_code: Optional[str] = None,
    tgt_lang_code: Optional[str] = None,
) -> None:
    """
    Traverse parallel nested directories and recreate structure under output_root/src-tgt.

    For each matching file (same relative path) it will:
    1. Create a parallel input file (tab-separated) for aligners.
    2. Produce forward, backward, and symmetrized .A3.final files.
    """
    base_dir = output_root / f"{src_lang}-{tgt_lang}"
    parallel_dir = base_dir / "parallel"
    align_dir = base_dir / "alignments"
    align_dir.mkdir(parents=True, exist_ok=True)
    parallel_dir.mkdir(parents=True, exist_ok=True)

    processed_files = 0
    skipped_files = 0

    for src_file in src_dir.rglob("*"):
        if not src_file.is_file():
            continue
        rel_path = src_file.relative_to(src_dir)
        tgt_file = tgt_dir / rel_path
        if not tgt_file.exists() or not tgt_file.is_file():
            if verbose:
                print(f"[skip] No matching target file for {rel_path}")
            continue  # skip unmatched files

        src_lines = src_file.read_text(encoding="utf-8").splitlines()
        tgt_lines = tgt_file.read_text(encoding="utf-8").splitlines()
        if len(src_lines) != len(tgt_lines):
            raise ValueError(f"Line count mismatch for {rel_path}: {len(src_lines)} vs {len(tgt_lines)}")

        # Write parallel input file
        parallel_out = parallel_dir / rel_path
        parallel_out.parent.mkdir(parents=True, exist_ok=True)
        if not dry_run:
            parallel_out.write_text(
                "\n".join(f"{s}\t{t}" for s, t in zip(src_lines, tgt_lines)) + "\n",
                encoding="utf-8",
            )

        # Prepare GIZA containers
        forward_out = (align_dir / rel_path).with_suffix(".A3.final")
        backward_out = (align_dir / rel_path).with_name(f"{forward_out.stem}.tgt-src.A3.final")
        sym_out = (align_dir / rel_path).with_name(f"{forward_out.stem}.sym.A3.final")
        forward_out.parent.mkdir(parents=True, exist_ok=True)

        forward_giza = GIZAPPA3FinalFile(str(forward_out))
        backward_giza = GIZAPPA3FinalFile(str(backward_out))
        sym_giza = GIZAPPA3FinalFile(str(sym_out))

        if not dry_run:
            for idx, (src_sentence, tgt_sentence) in enumerate(zip(src_lines, tgt_lines), 1):
                tokenized_src = " ".join(word_tokenizer.tokenize(src_sentence, src_lang_code)) if word_tokenizer else src_sentence
                tokenized_tgt = " ".join(word_tokenizer.tokenize(tgt_sentence, tgt_lang_code)) if word_tokenizer else tgt_sentence

                fwd_pair = aligner.align_sentences(tokenized_src, tokenized_tgt, sentence_pair_position=idx)
                bwd_pair = aligner.align_sentences(tokenized_tgt, tokenized_src, sentence_pair_position=idx)
                forward_giza.add_sentence_pair(idx, fwd_pair)
                backward_giza.add_sentence_pair(idx, bwd_pair)
                sym_pair = _symmetrize_pair(fwd_pair, bwd_pair)
                sym_giza.add_sentence_pair(idx, sym_pair)

            forward_giza.save_file_as(str(forward_out), "utf-8")
            backward_giza.save_file_as(str(backward_out), "utf-8")
            sym_giza.save_file_as(str(sym_out), "utf-8")

        if verbose:
            print(
                f"[ok] {rel_path}: {len(src_lines)} pairs -> "
                f"{forward_out.name}, {backward_out.name}, {sym_out.name}"
            )
        processed_files += 1

    summary = f"[summary] processed={processed_files}, skipped={skipped_files}"
    if verbose or dry_run:
        print(summary)



def main():
    parser = argparse.ArgumentParser(
        description="Create a GIZA++ A3.final file using awesome-align or fast_align."
    )
    parser.add_argument("--input", help="Parallel text file (src<delimiter>tgt per line).")
    parser.add_argument("--output", help="Path to write .A3.final file.")
    parser.add_argument(
        "--delimiter",
        default="\\t",
        help="Delimiter between source and target sentences (default: tab).",
    )
    parser.add_argument(
        "--aligner",
        choices=["awesome", "fast"],
        default="awesome",
        help="Which aligner to use.",
    )

    # awesome-align options
    parser.add_argument("--awesome-model", default="bert-base-multilingual-cased", help="Model name/path.")
    parser.add_argument("--cache-dir", default=None, help="Cache directory for models.")
    parser.add_argument("--align-layer", type=int, default=8, help="Transformer layer to extract alignments from.")
    parser.add_argument("--extraction", choices=["softmax", "entmax15"], default="softmax", help="Extraction method.")
    parser.add_argument("--softmax-threshold", type=float, default=0.001, help="Softmax threshold.")
    parser.add_argument("--device", default=None, help="Device for awesome-align (e.g., cuda or cpu).")

    # fast_align options
    parser.add_argument("--fast-align-bin", default=None, help="Path to fast_align binary (uses FAST_ALIGN_BIN env var if set).")
    parser.add_argument("--fast-align-args", default="", help="Extra CLI args for fast_align (e.g., '-v').")

    # Tokenizer options
    parser.add_argument(
        "--tokenizer",
        choices=[c.value for c in TokenizerChoice],
        default=TokenizerChoice.WHITESPACE.value,
        help="Tokenization strategy for input sentences (whitespace default).",
    )
    parser.add_argument("--src-lang-code", default=None, help="Source language code (for IndicNLP tokenizer).")
    parser.add_argument("--tgt-lang-code", default=None, help="Target language code (for IndicNLP tokenizer).")

    # Parallel directory options
    parser.add_argument("--src-dir", default=None, help="Source language directory (for parallel dir processing).")
    parser.add_argument("--tgt-dir", default=None, help="Target language directory (for parallel dir processing).")
    parser.add_argument("--output-root", default=None, help="Root output directory for recreated structure.")
    parser.add_argument("--src-lang", default=None, help="3-letter source language code (e.g., eng).")
    parser.add_argument("--tgt-lang", default=None, help="3-letter target language code (e.g., fra).")
    parser.add_argument("-v", "--verbose", action="store_true", help="Enable verbose logging.")
    parser.add_argument("--dry-run", action="store_true", help="Traverse and report without writing outputs.")

    args = parser.parse_args()
    word_tokenizer = WordTokenizer(TokenizerChoice(args.tokenizer))

    # Directory mode: traverse parallel dirs, build inputs and A3.final outputs.
    if args.src_dir and args.tgt_dir and args.output_root and args.src_lang and args.tgt_lang:
        aligner = build_aligner(args)
        process_parallel_directories(
            Path(args.src_dir),
            Path(args.tgt_dir),
            Path(args.output_root),
            args.src_lang,
            args.tgt_lang,
            aligner,
            verbose=args.verbose,
            dry_run=args.dry_run,
            word_tokenizer=word_tokenizer,
            src_lang_code=args.src_lang_code,
            tgt_lang_code=args.tgt_lang_code,
        )
        return

    if not args.input or not args.output:
        raise SystemExit("Provide --input and --output for single-file mode, or directory args for traversal.")

    delimiter = args.delimiter.encode("utf-8").decode("unicode_escape")  # allow \\t, \\uXXXX etc.
    input_path = Path(args.input)
    output_path = Path(args.output)

    pairs = read_parallel_file(input_path, delimiter)
    if not pairs:
        raise SystemExit("No sentence pairs found in input.")

    aligner = build_aligner(args)

    giza = GIZAPPA3FinalFile(str(output_path))

    for idx, (src, tgt) in enumerate(pairs, 1):
        tokenized_src = " ".join(word_tokenizer.tokenize(src, args.src_lang_code))
        tokenized_tgt = " ".join(word_tokenizer.tokenize(tgt, args.tgt_lang_code))
        aligned_pair: WordAlignedSentenceStringPair = aligner.align_sentences(
            tokenized_src, tokenized_tgt, sentence_pair_position=idx
        )
        giza.add_sentence_pair(idx, aligned_pair)

    rc = giza.save_file_as(str(output_path), "utf-8")
    if rc != 0:
        raise SystemExit(f"Failed to save A3.final file to {output_path}")

    print(f"Wrote {len(pairs)} sentence pairs to {output_path}")


if __name__ == "__main__":
    main()
