"""
Word alignment pipelines for sentences, files, and nested directories.

Supports awesome-align (neural) and fast_align (statistical) backends and can
produce forward, backward, and symmetrized GIZA++ .A3.final outputs.
"""

from __future__ import annotations

import argparse
import os
from enum import Enum
from pathlib import Path
from typing import Iterable, List, Optional, Tuple

from bhaashik.align import (
    AwesomeAlignWrapper,
    FastAlignWrapper,
    GIZAPPA3FinalFile,
    GIZAPPUtils,
    Pair,
    WordAlignedSentenceStringPair,
)
from ..preprocess.tokenizer import TokenizerChoice, WordTokenizer


class WordAlignmentModel(str, Enum):
    """Supported word alignment backends."""

    AWESOME = "awesome"
    FAST_ALIGN = "fast"


def _blank_target_line(target_tokens: List[str]) -> str:
    """Return a GIZA++ target line with empty alignments."""
    return " ".join(f"{tok} ({{ }})" for tok in target_tokens)


def _symmetrize_pair(
    forward_pair: WordAlignedSentenceStringPair,
    backward_pair: WordAlignedSentenceStringPair,
) -> WordAlignedSentenceStringPair:
    """Create a symmetrized WordAlignedSentenceStringPair via GDFA."""
    src_to_tgt = forward_pair.get_aligned_indices_for_sentence_pair()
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


class WordAligner:
    """Aligner wrapper with selectable backend."""

    def __init__(
        self,
        model: WordAlignmentModel = WordAlignmentModel.AWESOME,
        awesome_model: str = "bert-base-multilingual-cased",
        cache_dir: Optional[str] = None,
        align_layer: int = 8,
        extraction: str = "softmax",
        softmax_threshold: float = 0.001,
        device: Optional[str] = None,
        fast_align_bin: Optional[str] = None,
        fast_align_args: Optional[Iterable[str]] = None,
        tokenizer: Optional[WordTokenizer] = None,
        tokenizer_choice: TokenizerChoice = TokenizerChoice.WHITESPACE,
        src_lang_code: Optional[str] = None,
        tgt_lang_code: Optional[str] = None,
    ) -> None:
        self.model = model
        self.tokenizer = tokenizer or WordTokenizer(tokenizer_choice)
        self.src_lang_code = src_lang_code
        self.tgt_lang_code = tgt_lang_code
        if model == WordAlignmentModel.AWESOME:
            self._aligner = AwesomeAlignWrapper(
                model_name_or_path=awesome_model,
                cache_dir=cache_dir,
                align_layer=align_layer,
                extraction=extraction,
                softmax_threshold=softmax_threshold,
                device=device,
            )
        else:
            binary_path = fast_align_bin or os.getenv("FAST_ALIGN_BIN", "fast_align")
            self._aligner = FastAlignWrapper(
                binary_path=binary_path, extra_args=list(fast_align_args) if fast_align_args else None
            )

    def align_sentences(
        self, src_sentence: str, tgt_sentence: str, position: int = 1
    ) -> WordAlignedSentenceStringPair:
        """Align a single sentence pair."""
        tokenized_src = " ".join(self.tokenizer.tokenize(src_sentence, self.src_lang_code))
        tokenized_tgt = " ".join(self.tokenizer.tokenize(tgt_sentence, self.tgt_lang_code))
        return self._aligner.align_sentences(tokenized_src, tokenized_tgt, sentence_pair_position=position)

    def align_bidirectional(
        self, src_sentence: str, tgt_sentence: str, position: int = 1
    ) -> Tuple[WordAlignedSentenceStringPair, WordAlignedSentenceStringPair, WordAlignedSentenceStringPair]:
        """Align both directions and return forward, backward, and symmetrized pairs."""
        fwd = self.align_sentences(src_sentence, tgt_sentence, position)
        bwd = self.align_sentences(tgt_sentence, src_sentence, position)
        sym = _symmetrize_pair(fwd, bwd)
        return fwd, bwd, sym


class FileWordAligner:
    """Align two parallel plain-text files (one sentence per line)."""

    def __init__(self, word_aligner: WordAligner) -> None:
        self.word_aligner = word_aligner

    def align_file(
        self,
        src_file: Path,
        tgt_file: Path,
        output_dir: Path,
        base_name: Optional[str] = None,
        verbose: bool = False,
    ) -> Tuple[Path, Path, Path]:
        """Align a file pair and write forward/backward/symmetrized .A3.final files."""
        src_lines = src_file.read_text(encoding="utf-8").splitlines()
        tgt_lines = tgt_file.read_text(encoding="utf-8").splitlines()
        if len(src_lines) != len(tgt_lines):
            raise ValueError(f"Line count mismatch for {src_file}: {len(src_lines)} vs {len(tgt_lines)}")

        output_dir.mkdir(parents=True, exist_ok=True)
        base = base_name or src_file.stem
        fwd_path = output_dir / f"{base}.A3.final"
        bwd_path = output_dir / f"{base}.tgt-src.A3.final"
        sym_path = output_dir / f"{base}.sym.A3.final"

        fwd_giza = GIZAPPA3FinalFile(str(fwd_path))
        bwd_giza = GIZAPPA3FinalFile(str(bwd_path))
        sym_giza = GIZAPPA3FinalFile(str(sym_path))

        for idx, (src_sentence, tgt_sentence) in enumerate(zip(src_lines, tgt_lines), 1):
            fwd, bwd, sym = self.word_aligner.align_bidirectional(src_sentence, tgt_sentence, position=idx)
            fwd_giza.add_sentence_pair(idx, fwd)
            bwd_giza.add_sentence_pair(idx, bwd)
            sym_giza.add_sentence_pair(idx, sym)

        fwd_giza.save_file_as(str(fwd_path), "utf-8")
        bwd_giza.save_file_as(str(bwd_path), "utf-8")
        sym_giza.save_file_as(str(sym_path), "utf-8")

        if verbose:
            print(f"[file] {src_file.name}: {len(src_lines)} pairs -> {fwd_path.name}, {bwd_path.name}, {sym_path.name}")

        return fwd_path, bwd_path, sym_path


class DirectoryWordAligner:
    """Traverse parallel nested directories and align all file pairs."""

    def __init__(self, word_aligner: WordAligner, strict_lengths: bool = True) -> None:
        self.word_aligner = word_aligner
        self.strict_lengths = strict_lengths

    def align_directories(
        self,
        src_root: Path,
        tgt_root: Path,
        output_root: Path,
        src_lang: str,
        tgt_lang: str,
        verbose: bool = False,
        dry_run: bool = False,
    ) -> Tuple[int, int]:
        """
        Align all parallel files under src_root and tgt_root, preserving structure.

        Outputs are written under:
            <output_root>/alignments/<src_lang>-<tgt_lang>/<relative_path>.A3.final
            ...tgt-src.A3.final
            ...sym.A3.final

        Returns:
            Tuple(processed_files, skipped_files)
        """
        base_dir = output_root / "alignments" / f"{src_lang}-{tgt_lang}"
        processed = 0
        skipped = 0

        for src_file in src_root.rglob("*"):
            if not src_file.is_file():
                continue
            rel_path = src_file.relative_to(src_root)
            tgt_file = tgt_root / rel_path
            if not tgt_file.exists() or not tgt_file.is_file():
                skipped += 1
                if verbose:
                    print(f"[skip] missing target for {rel_path}")
                continue

            src_lines = src_file.read_text(encoding="utf-8").splitlines()
            tgt_lines = tgt_file.read_text(encoding="utf-8").splitlines()
            if len(src_lines) != len(tgt_lines):
                if self.strict_lengths:
                    raise ValueError(f"Line count mismatch for {rel_path}: {len(src_lines)} vs {len(tgt_lines)}")
                skipped += 1
                if verbose:
                    print(f"[skip] length mismatch for {rel_path}")
                continue

            forward_out = (base_dir / rel_path).with_suffix(".A3.final")
            backward_out = (base_dir / rel_path).with_name(f"{forward_out.stem}.tgt-src.A3.final")
            sym_out = (base_dir / rel_path).with_name(f"{forward_out.stem}.sym.A3.final")
            forward_out.parent.mkdir(parents=True, exist_ok=True)

            if not dry_run:
                fwd_giza = GIZAPPA3FinalFile(str(forward_out))
                bwd_giza = GIZAPPA3FinalFile(str(backward_out))
                sym_giza = GIZAPPA3FinalFile(str(sym_out))

                for idx, (src_sentence, tgt_sentence) in enumerate(zip(src_lines, tgt_lines), 1):
                    fwd, bwd, sym = self.word_aligner.align_bidirectional(src_sentence, tgt_sentence, position=idx)
                    fwd_giza.add_sentence_pair(idx, fwd)
                    bwd_giza.add_sentence_pair(idx, bwd)
                    sym_giza.add_sentence_pair(idx, sym)

                fwd_giza.save_file_as(str(forward_out), "utf-8")
                bwd_giza.save_file_as(str(backward_out), "utf-8")
                sym_giza.save_file_as(str(sym_out), "utf-8")

            processed += 1
            if verbose:
                print(f"[dir] {rel_path}: {len(src_lines)} pairs -> {forward_out.name}, {backward_out.name}, {sym_out.name}")

        if verbose or dry_run:
            print(f"[summary] processed={processed}, skipped={skipped}")
        return processed, skipped


class WordAlignCLI:
    """CLI entry point for word alignment (sentence, file, directory modes)."""

    def __init__(self) -> None:
        self.parser = self._build_parser()

    def _build_parser(self) -> argparse.ArgumentParser:
        parser = argparse.ArgumentParser(description="Word alignment CLI (awesome-align / fast_align).")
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
            help="Tokenization strategy for input sentences.",
        )
        common.add_argument("--src-lang-code", default=None, help="Source language code (for IndicNLP tokenizer).")
        common.add_argument("--tgt-lang-code", default=None, help="Target language code (for IndicNLP tokenizer).")

        # Sentence mode
        p_sentence = subparsers.add_parser("sentence", parents=[common], help="Align a single sentence pair.")
        p_sentence.add_argument("--src", required=True, help="Source sentence.")
        p_sentence.add_argument("--tgt", required=True, help="Target sentence.")

        # File mode
        p_file = subparsers.add_parser("file", parents=[common], help="Align a single file pair.")
        p_file.add_argument("--src-file", required=True)
        p_file.add_argument("--tgt-file", required=True)
        p_file.add_argument("--output-dir", required=True)
        p_file.add_argument("--base-name", default=None)
        p_file.add_argument("--verbose", action="store_true")

        # Directory mode
        p_dir = subparsers.add_parser("dir", parents=[common], help="Align parallel nested directories.")
        p_dir.add_argument("--src-dir", required=True)
        p_dir.add_argument("--tgt-dir", required=True)
        p_dir.add_argument("--output-root", required=True)
        p_dir.add_argument("--src-lang", required=True)
        p_dir.add_argument("--tgt-lang", required=True)
        p_dir.add_argument("--verbose", action="store_true")
        p_dir.add_argument("--dry-run", action="store_true")
        p_dir.add_argument("--allow-length-mismatch", action="store_true", help="Skip files with mismatched line counts instead of error.")

        return parser

    def _make_aligner(self, args) -> WordAligner:
        return WordAligner(
            model=WordAlignmentModel(args.aligner),
            awesome_model=args.awesome_model,
            cache_dir=args.cache_dir,
            align_layer=args.align_layer,
            extraction=args.extraction,
            softmax_threshold=args.softmax_threshold,
            device=args.device,
            fast_align_bin=args.fast_align_bin,
            fast_align_args=args.fast_align_args.split() if args.fast_align_args else None,
            tokenizer_choice=TokenizerChoice(args.tokenizer),
            src_lang_code=args.src_lang_code,
            tgt_lang_code=args.tgt_lang_code,
        )

    def run(self, argv: Optional[List[str]] = None) -> None:
        args = self.parser.parse_args(argv)
        aligner = self._make_aligner(args)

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


def main() -> None:
    """CLI entry point."""
    WordAlignCLI().run()


if __name__ == "__main__":
    main()
