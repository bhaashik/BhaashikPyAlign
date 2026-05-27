"""
CLI for word alignment.

Supports tokenization, sentence alignment, file alignment, and directory alignment.
"""

import argparse
import logging
import sys
from pathlib import Path
from typing import List, Optional

from bhaashik.align.preprocess import TokenizerChoice, Tokenizer, FilePreprocessor

from .model import WordAlignmentModel
from .aligner import WordAligner
from .file_aligner import FileWordAligner
from .dir_aligner import DirectoryWordAligner

logger = logging.getLogger(__name__)


class WordAlignmentCLI:
    """
    Command-line interface for word alignment.

    Supports four modes:
    1. tokenize: Tokenize parallel files/directories
    2. sentence: Align a single sentence pair
    3. file: Align a parallel file pair
    4. dir: Align nested parallel directories
    """

    def __init__(self) -> None:
        """Initialize CLI."""
        self.parser = self._build_parser()

    @staticmethod
    def _configure_logging(log_level: str, log_file: Optional[str] = None) -> None:
        """
        Configure logging for the application.

        Args:
            log_level: Logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
            log_file: Optional log file path
        """
        # Convert string level to logging constant
        numeric_level = getattr(logging, log_level.upper(), None)
        if not isinstance(numeric_level, int):
            raise ValueError(f"Invalid log level: {log_level}")

        # Create formatters
        detailed_formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        simple_formatter = logging.Formatter('%(levelname)s: %(message)s')

        # Configure root logger
        root_logger = logging.getLogger()
        root_logger.setLevel(numeric_level)

        # Remove existing handlers
        root_logger.handlers = []

        # Add console handler (only for WARNING and above unless DEBUG)
        console_handler = logging.StreamHandler(sys.stderr)
        console_handler.setLevel(logging.WARNING if numeric_level > logging.DEBUG else numeric_level)
        console_handler.setFormatter(simple_formatter)
        root_logger.addHandler(console_handler)

        # Add file handler if specified
        if log_file:
            try:
                file_handler = logging.FileHandler(log_file, mode='a', encoding='utf-8')
                file_handler.setLevel(numeric_level)
                file_handler.setFormatter(detailed_formatter)
                root_logger.addHandler(file_handler)
                logger.info(f"Logging to file: {log_file}")
            except Exception as e:
                logger.error(f"Failed to create log file {log_file}: {e}")

        logger.debug(f"Logging configured: level={log_level}, file={log_file}")

    def _build_parser(self) -> argparse.ArgumentParser:
        """Build argument parser."""
        parser = argparse.ArgumentParser(
            prog="python -m bhaashik.align",
            description=(
                "Word alignment, alignment-output auditing, and collocation extraction "
                "for parallel corpora.\n\n"
                "Core commands:\n"
                "  tokenize      Tokenize parallel files or directory trees\n"
                "  sentence      Align one tokenized sentence pair\n"
                "  file          Align one parallel file pair\n"
                "  dir           Align nested parallel directory trees\n"
                "  refine        Refine existing GIZA++ A3.final alignments\n"
                "  coverage      Audit reconstructed A3.final output coverage\n"
                "  collocations  Extract frequent aligned words and word groups\n\n"
                "Backends:\n"
                "  awesome   — neural, via awesome-align / HuggingFace Transformers\n"
                "  fast      — statistical IBM model via fast_align binary\n"
                "  transformer — neural, Song et al. (2020) NMT + dedicated AlignmentLayer\n"
                "               (requires BilingualEmbeddings checkpoint from be-train)"
            ),
            formatter_class=argparse.RawDescriptionHelpFormatter,
            epilog=(
                "Examples:\n"
                "  python -m bhaashik.align sentence --src \"the cat\" --tgt \"le chat\"\n"
                "  python -m bhaashik.align file --src-file data/hin.tok --tgt-file data/ben.tok --output-dir out\n"
                "  python -m bhaashik.align coverage --data-root data --output-root out --pairs hin-ben --expect-sym\n"
                "  python -m bhaashik.align collocations --alignment-root out --output-root collocations --pairs hin-ben\n\n"
                "For detailed help on a command, use: python -m bhaashik.align <command> --help"
            ),
        )

        # Global logging arguments
        parser.add_argument(
            "--log-level",
            choices=["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"],
            default="WARNING",
            help="Set logging level (default: WARNING)",
        )
        parser.add_argument(
            "--log-file",
            help="Write logs to file (in addition to stderr)",
        )

        subparsers = parser.add_subparsers(dest="command", required=True, help="Command to execute")

        # Common arguments for alignment commands
        align_common = argparse.ArgumentParser(add_help=False)
        align_common.add_argument(
            "--aligner",
            choices=[m.value for m in WordAlignmentModel],
            default=WordAlignmentModel.AWESOME_ALIGN.value,
            help="Alignment backend (default: awesome)",
        )
        align_common.add_argument(
            "--awesome-model",
            default="bert-base-multilingual-cased",
            help="HuggingFace model for awesome-align (default: bert-base-multilingual-cased)",
        )
        align_common.add_argument("--cache-dir", help="Cache directory for model downloads")
        align_common.add_argument(
            "--align-layer",
            type=int,
            default=8,
            help="Layer to extract alignments from (awesome-align, default: 8)",
        )
        align_common.add_argument(
            "--extraction",
            choices=["softmax", "entmax15"],
            default="softmax",
            help="Extraction method (awesome-align, default: softmax)",
        )
        align_common.add_argument(
            "--softmax-threshold",
            type=float,
            default=0.001,
            help="Threshold for softmax extraction (awesome-align, default: 0.001)",
        )
        align_common.add_argument("--device", help="Device to use (cuda or cpu)")
        align_common.add_argument("--fast-align-bin", help="Path to fast_align binary")
        align_common.add_argument("--fast-align-args", default="", help="Additional arguments for fast_align")

        # Transformer-backend options (--aligner transformer)
        align_common.add_argument(
            "--checkpoint",
            metavar="DIR",
            help=(
                "NMT model checkpoint directory (required for --aligner transformer). "
                "Pass the 'align/' sub-directory produced by 'be-train --phase all' "
                "in the BilingualEmbeddings project, e.g. models/mai-hin/align."
            ),
        )
        align_common.add_argument(
            "--align-layer-checkpoint",
            metavar="PATH",
            help=(
                "Path to the AlignmentLayer state dict (.pt) for --aligner transformer "
                "(optional; defaults to alignment_layer.pt inside --checkpoint). "
                "Produced by 'be-train --phase align'."
            ),
        )
        align_common.add_argument(
            "--method",
            choices=["inter", "argmax"],
            default="inter",
            help=(
                "Alignment extraction method for --aligner transformer. "
                "inter: intersection of forward+backward argmax (higher precision). "
                "argmax: forward argmax only (every source word gets at least one link). "
                "(default: inter)"
            ),
        )

        # Alignment scoring options
        align_common.add_argument(
            "--compute-scores",
            action="store_true",
            default=True,
            help="Compute sentence-level alignment scores (default: enabled)",
        )
        align_common.add_argument(
            "--no-compute-scores",
            action="store_false",
            dest="compute_scores",
            help="Disable alignment score computation",
        )
        align_common.add_argument(
            "--scoring-method",
            choices=["normalized_product", "geometric_mean", "average", "log_prob"],
            default="normalized_product",
            help="Scoring method for alignment quality (default: normalized_product, GIZA++-style)",
        )

        # Tokenize command
        p_tokenize = subparsers.add_parser(
            "tokenize",
            help="Tokenize parallel files or directories",
            description="Tokenize parallel files, creating .tok files alongside originals",
            epilog=(
                "Examples:\n"
                "  python -m bhaashik.align tokenize --src-file data/corpus.hin --tgt-file data/corpus.ben "
                "--src-lang hin --tgt-lang ben\n"
                "  python -m bhaashik.align tokenize --src-dir data/hin --tgt-dir data/ben "
                "--src-lang hin --tgt-lang ben --tokenizer indicnlp --verbose"
            ),
            formatter_class=argparse.RawDescriptionHelpFormatter,
        )
        p_tokenize.add_argument(
            "--tokenizer",
            choices=[c.value for c in TokenizerChoice],
            default=TokenizerChoice.WHITESPACE.value,
            help="Tokenization strategy (default: whitespace)",
        )
        p_tokenize.add_argument("--src-file", help="Source file to tokenize")
        p_tokenize.add_argument("--tgt-file", help="Target file to tokenize")
        p_tokenize.add_argument("--src-dir", help="Source directory root")
        p_tokenize.add_argument("--tgt-dir", help="Target directory root")
        p_tokenize.add_argument("--src-lang", required=True, help="Source language code (e.g., eng)")
        p_tokenize.add_argument("--tgt-lang", required=True, help="Target language code (e.g., fra)")
        p_tokenize.add_argument(
            "--src-extension", help="Additional source file extension (e.g., .txt for .eng.txt files)"
        )
        p_tokenize.add_argument(
            "--tgt-extension", help="Additional target file extension (e.g., .txt for .fra.txt files)"
        )
        p_tokenize.add_argument("--verbose", action="store_true", help="Print progress messages")
        p_tokenize.add_argument("--dry-run", action="store_true", help="Don't write files, just show what would be done")

        # Sentence command
        p_sentence = subparsers.add_parser(
            "sentence",
            parents=[align_common],
            help="Align a single sentence pair",
            description="Align a single tokenized sentence pair and print results",
            epilog=(
                "Examples:\n"
                "  python -m bhaashik.align sentence --src \"राम आया\" --tgt \"রাম এসেছে\" --device cpu\n"
                "  python -m bhaashik.align sentence --src \"the cat\" --tgt \"le chat\" "
                "--aligner fast --fast-align-bin /path/to/fast_align"
            ),
            formatter_class=argparse.RawDescriptionHelpFormatter,
        )
        p_sentence.add_argument("--src", required=True, help="Source sentence (tokenized)")
        p_sentence.add_argument("--tgt", required=True, help="Target sentence (tokenized)")

        # File command
        p_file = subparsers.add_parser(
            "file",
            parents=[align_common],
            help="Align a parallel file pair",
            description="Align a parallel file pair (one sentence per line, parallel by line number)",
            epilog=(
                "Example:\n"
                "  python -m bhaashik.align --log-level INFO file --src-file data/hin.tok "
                "--tgt-file data/ben.tok --output-dir out --basename hin-ben"
            ),
            formatter_class=argparse.RawDescriptionHelpFormatter,
        )
        p_file.add_argument("--src-file", required=True, help="Source file path")
        p_file.add_argument("--tgt-file", required=True, help="Target file path")
        p_file.add_argument("--output-dir", required=True, help="Output directory for alignment files")
        p_file.add_argument("--basename", help="Base name for output files (default: source file stem)")
        p_file.add_argument(
            "--strict",
            action="store_true",
            default=True,
            help="Raise error on line count mismatch (default: True)",
        )
        p_file.add_argument("--verbose", action="store_true", help="Print progress messages")

        # Directory command
        p_dir = subparsers.add_parser(
            "dir",
            parents=[align_common],
            help="Align nested parallel directories",
            description="Align all parallel files in nested directory structures, preserving hierarchy",
            epilog=(
                "Example:\n"
                "  python -m bhaashik.align dir --src-dir data/hin --tgt-dir data/ben "
                "--output-root out --src-lang hin --tgt-lang ben --verbose"
            ),
            formatter_class=argparse.RawDescriptionHelpFormatter,
        )
        p_dir.add_argument("--src-dir", required=True, help="Source directory root")
        p_dir.add_argument("--tgt-dir", required=True, help="Target directory root")
        p_dir.add_argument(
            "--output-root", required=True, help="Output directory root (mirrored structure)"
        )
        p_dir.add_argument("--src-lang", required=True, help="Source language code (e.g., eng)")
        p_dir.add_argument("--tgt-lang", required=True, help="Target language code (e.g., fra)")
        p_dir.add_argument(
            "--src-extension", help="Additional source file extension (e.g., .txt for .eng.txt files)"
        )
        p_dir.add_argument(
            "--tgt-extension", help="Additional target file extension (e.g., .txt for .fra.txt files)"
        )
        p_dir.add_argument(
            "--strict",
            action="store_true",
            default=True,
            help="Raise error on line count mismatch (default: True)",
        )
        p_dir.add_argument("--verbose", action="store_true", help="Print progress messages")
        p_dir.add_argument("--dry-run", action="store_true", help="Don't write files, just show what would be done")

        # Refine command
        p_refine = subparsers.add_parser(
            "refine",
            help="Refine alignments using local-word-group or treebank heuristics",
            description=(
                "Refine existing GIZA++ A3.final alignments. Without treebank "
                "arguments this applies token-level local-word-group heuristics; "
                "with --src-treebank or --tgt-treebank it uses the SSF treebank refiner."
            ),
            epilog=(
                "Examples:\n"
                "  python -m bhaashik.align refine --alignment-file out/hin-ben.tok.A3.final "
                "--output-file out/hin-ben.refined.A3.final --src-lang hin --tgt-lang ben\n"
                "  python -m bhaashik.align refine --alignment-file out/hin-ben.tok.A3.final "
                "--backward-file out/ben-hin.tok.A3.final --output-file out/hin-ben.sym.A3.final"
            ),
            formatter_class=argparse.RawDescriptionHelpFormatter,
        )
        p_refine.add_argument(
            "--alignment-file",
            required=True,
            help="Input GIZA++ A3.final alignment file",
        )
        p_refine.add_argument(
            "--output-file",
            required=True,
            help="Output refined GIZA++ A3.final file",
        )
        p_refine.add_argument(
            "--backward-file",
            help=(
                "Optional reverse-direction A3.final file. When provided, "
                "output-file is a symmetrized A3.final file."
            ),
        )
        p_refine.add_argument(
            "--src-lang",
            help="Source language code/name for local-word-group heuristics",
        )
        p_refine.add_argument(
            "--tgt-lang",
            help="Target language code/name for local-word-group heuristics",
        )
        p_refine.add_argument(
            "--forward-output-file",
            help="Optional refined forward A3.final output",
        )
        p_refine.add_argument(
            "--backward-output-file",
            help="Optional refined backward A3.final output",
        )
        p_refine.add_argument(
            "--keep-null-alignments",
            action="store_true",
            help="Keep resolved NULL alignments instead of removing them",
        )
        p_refine.add_argument("--src-treebank", help="Source language treebank file (SSF format)")
        p_refine.add_argument("--tgt-treebank", help="Target language treebank file (SSF format)")
        p_refine.add_argument(
            "--ssf-api-path",
            help=(
                "Path to BhaashikSSFPyAPI source/package root. If omitted, "
                "uses BHAASHIK_SSF_API_PATH, installed bhaashik_ssf, or a sibling checkout."
            ),
        )
        p_refine.add_argument(
            "--heuristics",
            default="chunk_boundary,head_dependent,postposition,compound",
            help="Comma-separated list of heuristics to apply (default: all)",
        )
        p_refine.add_argument(
            "--matching-strategy",
            choices=["line_number", "text_match", "sentence_id"],
            default="line_number",
            help="Strategy for matching treebank sentences to alignments (default: line_number)",
        )
        p_refine.add_argument("--encoding", default="utf-8", help="File encoding (default: utf-8)")
        p_refine.add_argument("--verbose", action="store_true", help="Print progress messages")

        # Coverage command
        p_coverage = subparsers.add_parser(
            "coverage",
            help="Audit reconstructed word-alignment output coverage",
            description=(
                "Compare source/target input trees with reconstructed .A3.final "
                "output trees and report missing, incomplete, or malformed alignments. "
                "Use this after batch alignment to confirm every expected sentence pair "
                "has forward/backward output, and optionally symmetrized output."
            ),
            epilog=(
                "Expected layout:\n"
                "  data-root/hin-ben/hin/<domain>/<file>.conllu or .txt\n"
                "  data-root/hin-ben/ben/<domain>/<matching-file>.conllu or .txt\n"
                "  output-root/hin-ben/hin-ben/<domain>/<file>.hin-ben.tok.A3.final\n"
                "  output-root/hin-ben/ben-hin/<domain>/<file>.ben-hin.tok.A3.final\n\n"
                "Examples:\n"
                "  python -m bhaashik.align coverage --data-root data --output-root aligned "
                "--pairs hin-ben --expect-sym\n"
                "  python -m bhaashik.align coverage --data-root data --output-root aligned "
                "--preset scheduled-all --report-json coverage.json "
                "--report-jsonl issues.jsonl --pair-csv pairs.csv --missing-csv missing.csv"
            ),
            formatter_class=argparse.RawDescriptionHelpFormatter,
        )
        from bhaashik.align.utils.coverage import add_coverage_arguments

        add_coverage_arguments(p_coverage)

        # Collocations command
        p_collocations = subparsers.add_parser(
            "collocations",
            help="Extract frequent aligned words and word groups from A3.final files",
            description=(
                "Scan forward and/or backward reconstructed .A3.final files and "
                "count connected alignment components. Outputs per-pair CSVs for all "
                "frequent alignments, bidirectional alignments, direction-specific "
                "alignments, and a short Markdown report."
            ),
            epilog=(
                "Expected alignment layout:\n"
                "  alignment-root/hin-ben/hin-ben/**/*.A3.final\n"
                "  alignment-root/hin-ben/ben-hin/**/*.A3.final\n\n"
                "Output files per pair:\n"
                "  frequent_collocations.csv\n"
                "  bidirectional_collocations.csv\n"
                "  direction_specific_collocations.csv\n"
                "  report.md\n\n"
                "Examples:\n"
                "  python -m bhaashik.align collocations --alignment-root aligned --output-root collocations "
                "--pairs hin-ben --threshold 5\n"
                "  python -m bhaashik.align collocations --alignment-root aligned --output-root collocations "
                "--preset low-resource-to-hindi --direction both --threshold 10"
            ),
            formatter_class=argparse.RawDescriptionHelpFormatter,
        )
        from bhaashik.align.utils.frequent_collocations import parse_pair

        p_collocations.add_argument(
            "--alignment-root",
            required=True,
            help="Root containing per-pair reconstructed word-aligned output directories",
        )
        p_collocations.add_argument(
            "--output-root",
            required=True,
            help="Directory where per-pair collocation CSVs and reports will be written",
        )
        p_collocations.add_argument(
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
        p_collocations.add_argument(
            "--pairs",
            nargs="*",
            type=parse_pair,
            help="Explicit src-tgt pairs, e.g. hin-ben bho-hin.",
        )
        p_collocations.add_argument(
            "--threshold",
            type=int,
            default=5,
            help="Minimum total occurrence count required in output CSVs (default: 5)",
        )
        p_collocations.add_argument(
            "--direction",
            choices=["forward", "backward", "both"],
            default="both",
            help="Direction(s) to parse; backward is normalized to src-tgt order (default: both)",
        )
        p_collocations.add_argument("--quiet", action="store_true", help="Suppress per-pair summary output")

        return parser

    def _make_aligner(self, args) -> WordAligner:
        """Create WordAligner from arguments."""
        # Log alignment scoring configuration
        if args.compute_scores:
            logger.info(f"Alignment scoring enabled: method={args.scoring_method}")
        else:
            logger.info("Alignment scoring disabled")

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
            compute_scores=args.compute_scores,
            scoring_method=args.scoring_method,
            nmt_checkpoint=getattr(args, "checkpoint", None),
            align_layer_checkpoint=getattr(args, "align_layer_checkpoint", None),
            method=getattr(args, "method", "inter"),
        )

    def _cmd_tokenize(self, args) -> int:
        """Handle tokenize command."""
        tokenizer = Tokenizer(TokenizerChoice(args.tokenizer))
        preprocessor = FilePreprocessor(tokenizer)

        # File mode
        if args.src_file and args.tgt_file:
            src_file = Path(args.src_file)
            tgt_file = Path(args.tgt_file)

            if not src_file.exists():
                print(f"Error: Source file not found: {src_file}", file=sys.stderr)
                return 1
            if not tgt_file.exists():
                print(f"Error: Target file not found: {tgt_file}", file=sys.stderr)
                return 1

            try:
                src_tok, tgt_tok = preprocessor.tokenize_file_pair(
                    src_file, tgt_file, src_lang=args.src_lang, tgt_lang=args.tgt_lang, verbose=args.verbose
                )
                print(f"Created: {src_tok}")
                print(f"Created: {tgt_tok}")
                return 0
            except Exception as exc:
                print(f"Error: {exc}", file=sys.stderr)
                return 1

        # Directory mode
        if args.src_dir and args.tgt_dir:
            src_dir = Path(args.src_dir)
            tgt_dir = Path(args.tgt_dir)

            if not src_dir.is_dir():
                print(f"Error: Source directory not found: {src_dir}", file=sys.stderr)
                return 1
            if not tgt_dir.is_dir():
                print(f"Error: Target directory not found: {tgt_dir}", file=sys.stderr)
                return 1

            try:
                processed, skipped = preprocessor.tokenize_directory(
                    src_dir,
                    tgt_dir,
                    args.src_lang,
                    args.tgt_lang,
                    src_suffix=args.src_extension,
                    tgt_suffix=args.tgt_extension,
                    verbose=args.verbose,
                    dry_run=args.dry_run,
                )
                print(f"Tokenization complete: {processed} files processed, {skipped} skipped")
                return 0
            except Exception as exc:
                print(f"Error: {exc}", file=sys.stderr)
                return 1

        print("Error: Must specify either --src-file/--tgt-file or --src-dir/--tgt-dir", file=sys.stderr)
        return 1

    def _cmd_sentence(self, args) -> int:
        """Handle sentence command."""
        try:
            aligner = self._make_aligner(args)
            fwd, bwd, sym = aligner.align_bidirectional(args.src, args.tgt, position=1)

            print("=== Forward (src→tgt) ===")
            print(str(fwd).strip())
            print("\n=== Backward (tgt→src) ===")
            print(str(bwd).strip())
            print("\n=== Symmetrized (GDFA) ===")
            print(str(sym).strip())

            return 0
        except Exception as exc:
            print(f"Error: {exc}", file=sys.stderr)
            return 1

    def _cmd_file(self, args) -> int:
        """Handle file command."""
        src_file = Path(args.src_file)
        tgt_file = Path(args.tgt_file)
        output_dir = Path(args.output_dir)

        if not src_file.exists():
            print(f"Error: Source file not found: {src_file}", file=sys.stderr)
            return 1
        if not tgt_file.exists():
            print(f"Error: Target file not found: {tgt_file}", file=sys.stderr)
            return 1

        try:
            aligner = self._make_aligner(args)
            file_aligner = FileWordAligner(aligner)

            fwd, bwd, sym = file_aligner.align_file_pair(
                src_file,
                tgt_file,
                output_dir,
                output_basename=args.basename,
                strict=args.strict,
                verbose=args.verbose,
            )

            print(f"Created: {fwd}")
            print(f"Created: {bwd}")
            print(f"Created: {sym}")

            return 0
        except Exception as exc:
            print(f"Error: {exc}", file=sys.stderr)
            return 1

    def _cmd_dir(self, args) -> int:
        """Handle dir command."""
        src_dir = Path(args.src_dir)
        tgt_dir = Path(args.tgt_dir)
        output_root = Path(args.output_root)

        if not src_dir.is_dir():
            print(f"Error: Source directory not found: {src_dir}", file=sys.stderr)
            return 1
        if not tgt_dir.is_dir():
            print(f"Error: Target directory not found: {tgt_dir}", file=sys.stderr)
            return 1

        try:
            aligner = self._make_aligner(args)
            dir_aligner = DirectoryWordAligner(aligner, strict=args.strict)

            processed, skipped = dir_aligner.align_directories(
                src_dir,
                tgt_dir,
                output_root,
                args.src_lang,
                args.tgt_lang,
                src_extension=args.src_extension,
                tgt_extension=args.tgt_extension,
                verbose=args.verbose,
                dry_run=args.dry_run,
            )

            print(f"Alignment complete: {processed} files processed, {skipped} skipped")
            return 0
        except Exception as exc:
            print(f"Error: {exc}", file=sys.stderr)
            return 1

    def _cmd_refine(self, args) -> int:
        """Handle refine command."""
        alignment_file = Path(args.alignment_file)
        if not alignment_file.exists():
            print(f"Error: Alignment file not found: {alignment_file}", file=sys.stderr)
            return 1

        src_treebank_path = Path(args.src_treebank) if args.src_treebank else None
        tgt_treebank_path = Path(args.tgt_treebank) if args.tgt_treebank else None

        if src_treebank_path and not src_treebank_path.exists():
            print(f"Error: Source treebank file not found: {src_treebank_path}", file=sys.stderr)
            return 1

        if tgt_treebank_path and not tgt_treebank_path.exists():
            print(f"Error: Target treebank file not found: {tgt_treebank_path}", file=sys.stderr)
            return 1

        output_file = Path(args.output_file)

        # Token-level local-word-group refinement, with optional bidirectional
        # symmetrization. This is the default path and does not require SSF.
        if src_treebank_path is None and tgt_treebank_path is None:
            from bhaashik.align import LocalGroupAlignmentRefiner, refine_bidirectional_files

            try:
                if args.backward_file:
                    backward_file = Path(args.backward_file)
                    if not backward_file.exists():
                        print(f"Error: Backward file not found: {backward_file}", file=sys.stderr)
                        return 1

                    _, fwd_out, bwd_out, stats = refine_bidirectional_files(
                        alignment_file,
                        backward_file,
                        sym_output_file=output_file,
                        src_lang=args.src_lang,
                        tgt_lang=args.tgt_lang,
                        forward_output_file=Path(args.forward_output_file)
                        if args.forward_output_file
                        else None,
                        backward_output_file=Path(args.backward_output_file)
                        if args.backward_output_file
                        else None,
                        encoding=args.encoding,
                        remove_null_alignments=not args.keep_null_alignments,
                    )
                    print(f"Symmetrized refinement complete: {output_file}")
                    if fwd_out:
                        print(f"Created: {fwd_out}")
                    if bwd_out:
                        print(f"Created: {bwd_out}")
                    print(
                        "Stats: "
                        f"forward added={stats['forward'].alignments_added}, "
                        f"forward null_removed={stats['forward'].null_alignments_removed}, "
                        f"backward added={stats['backward'].alignments_added}, "
                        f"backward null_removed={stats['backward'].null_alignments_removed}"
                    )
                    return 0

                refiner = LocalGroupAlignmentRefiner(
                    args.src_lang,
                    args.tgt_lang,
                    remove_null_alignments=not args.keep_null_alignments,
                )
                stats = refiner.refine_file(
                    alignment_file,
                    output_file,
                    src_lang=args.src_lang,
                    tgt_lang=args.tgt_lang,
                    encoding=args.encoding,
                )
                print(f"Refinement complete: {output_file}")
                print(
                    "Stats: "
                    f"sentences={stats.sentence_pairs}, "
                    f"source_groups={stats.source_groups}, "
                    f"target_groups={stats.target_groups}, "
                    f"added={stats.alignments_added}, "
                    f"null_removed={stats.null_alignments_removed}"
                )
                return 0
            except Exception as exc:
                print(f"Error: {exc}", file=sys.stderr)
                logger.error(f"Local-group refinement failed: {exc}", exc_info=True)
                return 1

        from bhaashik.align.utils.treebank import (
            configure_ssf_api_path,
            is_ssf_available,
        )
        from bhaashik.align import AlignmentRefiner, SentenceMatchingStrategy

        # Check SSF availability for treebank refinement.
        if args.ssf_api_path:
            configure_ssf_api_path(args.ssf_api_path)

        if not is_ssf_available():
            print(
                "Error: BhaashikSSFPyAPI not available. Cannot use SSF treebank refinement.",
                file=sys.stderr,
            )
            print(
                "Install bhaashik_ssf, set BHAASHIK_SSF_API_PATH, pass --ssf-api-path, "
                "or place BhaashikSSFPyAPI beside this project.",
                file=sys.stderr,
            )
            return 1

        # Parse heuristics
        heuristics = [h.strip() for h in args.heuristics.split(",")]

        # Parse matching strategy
        matching_strategy_map = {
            "line_number": SentenceMatchingStrategy.LINE_NUMBER,
            "text_match": SentenceMatchingStrategy.TEXT_MATCH,
            "sentence_id": SentenceMatchingStrategy.SENTENCE_ID,
        }
        matching_strategy = matching_strategy_map[args.matching_strategy]

        try:
            # Create refiner
            logger.info("Initializing alignment refiner...")
            refiner = AlignmentRefiner(
                src_treebank_path=src_treebank_path,
                tgt_treebank_path=tgt_treebank_path,
                heuristics=heuristics,
                matching_strategy=matching_strategy,
                encoding=args.encoding,
            )

            # Refine alignments
            logger.info(f"Refining alignments from: {alignment_file}")
            refiner.refine_file(alignment_file, output_file, verbose=args.verbose)

            print(f"Refinement complete: {output_file}")
            return 0
        except Exception as exc:
            print(f"Error: {exc}", file=sys.stderr)
            logger.error(f"Refinement failed: {exc}", exc_info=True)
            return 1

    def _cmd_coverage(self, args) -> int:
        """Handle coverage command."""
        from bhaashik.align.utils.coverage import run as run_coverage

        try:
            return run_coverage(args)
        except Exception as exc:
            print(f"Error: {exc}", file=sys.stderr)
            logger.error(f"Coverage audit failed: {exc}", exc_info=True)
            return 1

    def _cmd_collocations(self, args) -> int:
        """Handle collocations command."""
        from bhaashik.align.utils.frequent_collocations import (
            FrequentCollocationExtractor,
            PairSpec,
            expand_pair_presets,
        )

        def selected_pairs() -> list[PairSpec]:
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

        try:
            extractor = FrequentCollocationExtractor(threshold=args.threshold)
            output_root = Path(args.output_root)
            reports = extractor.extract_all(
                Path(args.alignment_root),
                selected_pairs(),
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
        except Exception as exc:
            print(f"Error: {exc}", file=sys.stderr)
            logger.error(f"Collocation extraction failed: {exc}", exc_info=True)
            return 1

    def run(self, argv: Optional[List[str]] = None) -> int:
        """
        Run CLI.

        Args:
            argv: Command-line arguments (default: sys.argv[1:])

        Returns:
            Exit code (0 for success, non-zero for error)
        """
        try:
            args = self.parser.parse_args(argv)
        except SystemExit as exc:
            return exc.code or 0

        # Configure logging
        self._configure_logging(args.log_level, args.log_file)
        logger.info(f"BhaashikPyAlign CLI started: command={args.command}")

        if args.command == "tokenize":
            return self._cmd_tokenize(args)
        elif args.command == "sentence":
            return self._cmd_sentence(args)
        elif args.command == "file":
            return self._cmd_file(args)
        elif args.command == "dir":
            return self._cmd_dir(args)
        elif args.command == "refine":
            return self._cmd_refine(args)
        elif args.command == "coverage":
            return self._cmd_coverage(args)
        elif args.command == "collocations":
            return self._cmd_collocations(args)
        else:
            logger.error(f"Unknown command: {args.command}")
            print(f"Error: Unknown command: {args.command}", file=sys.stderr)
            return 1


def main() -> None:
    """CLI entry point."""
    cli = WordAlignmentCLI()
    sys.exit(cli.run())


if __name__ == "__main__":
    main()
