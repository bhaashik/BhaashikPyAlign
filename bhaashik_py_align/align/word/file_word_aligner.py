"""
File-level word alignment API.

Handles alignment of parallel file pairs with language code suffixes.
"""

import logging
from pathlib import Path
from typing import Optional, Tuple

from bhaashik_py_align import GIZAPPA3FinalFile

from .word_aligner import WordAligner

logger = logging.getLogger(__name__)


class FileWordAligner:
    """
    Align parallel file pairs.

    Expects parallel files with matching basenames and language code suffixes
    (e.g., corpus.eng and corpus.fra, or corpus.eng.txt and corpus.fra.txt).

    Files should contain one sentence per line, with parallel sentences at
    matching line numbers.

    Args:
        word_aligner: WordAligner instance to use for alignment

    Example:
        >>> aligner = WordAligner()
        >>> file_aligner = FileWordAligner(aligner)
        >>> file_aligner.align_file_pair(
        ...     Path("data/corpus.eng"),
        ...     Path("data/corpus.fra"),
        ...     Path("output"),
        ...     verbose=True
        ... )
    """

    def __init__(self, word_aligner: WordAligner) -> None:
        """Initialize file word aligner."""
        self.word_aligner = word_aligner

    def align_file_pair(
        self,
        src_file: Path,
        tgt_file: Path,
        output_dir: Path,
        output_basename: Optional[str] = None,
        strict: bool = True,
        verbose: bool = False,
    ) -> Tuple[Path, Path, Path]:
        """
        Align a parallel file pair.

        Creates three GIZA++ A3.final files in the output directory:
        - <basename>.src-tgt.A3.final  (forward alignment)
        - <basename>.tgt-src.A3.final  (backward alignment)
        - <basename>.sym.A3.final      (symmetrized alignment)

        Args:
            src_file: Source file path
            tgt_file: Target file path
            output_dir: Output directory for alignment files
            output_basename: Base name for output files (default: source file stem)
            strict: Raise error on line count mismatch (default: True)
            verbose: Print progress messages

        Returns:
            Tuple of (forward_path, backward_path, symmetrized_path)

        Raises:
            FileNotFoundError: If either input file doesn't exist
            ValueError: If line counts don't match (when strict=True)

        Example:
            >>> aligner = WordAligner()
            >>> file_aligner = FileWordAligner(aligner)
            >>> fwd, bwd, sym = file_aligner.align_file_pair(
            ...     Path("data/corpus.eng.tok"),
            ...     Path("data/corpus.fra.tok"),
            ...     Path("output/alignments")
            ... )
        """
        logger.info(f"Aligning file pair: {src_file.name} + {tgt_file.name}")
        logger.debug(f"Source file: {src_file}")
        logger.debug(f"Target file: {tgt_file}")
        logger.debug(f"Output directory: {output_dir}")

        if not src_file.exists():
            error_msg = f"Source file not found: {src_file}"
            logger.error(error_msg)
            raise FileNotFoundError(error_msg)
        if not tgt_file.exists():
            error_msg = f"Target file not found: {tgt_file}"
            logger.error(error_msg)
            raise FileNotFoundError(error_msg)

        # Read parallel sentences
        logger.debug(f"Reading source file: {src_file}")
        src_lines = src_file.read_text(encoding="utf-8").splitlines()
        logger.debug(f"Reading target file: {tgt_file}")
        tgt_lines = tgt_file.read_text(encoding="utf-8").splitlines()
        logger.info(f"Read {len(src_lines)} source lines and {len(tgt_lines)} target lines")

        if len(src_lines) != len(tgt_lines):
            error_msg = (
                f"Line count mismatch: {src_file.name} has {len(src_lines)} lines, "
                f"{tgt_file.name} has {len(tgt_lines)} lines"
            )
            if strict:
                logger.error(error_msg)
                raise ValueError(error_msg)
            logger.warning(error_msg)
            if verbose:
                print(f"[warning] {error_msg}")

        # Create output directory
        output_dir.mkdir(parents=True, exist_ok=True)
        logger.debug(f"Created output directory: {output_dir}")

        # Determine output file names
        base_name = output_basename or src_file.stem
        forward_path = output_dir / f"{base_name}.src-tgt.A3.final"
        backward_path = output_dir / f"{base_name}.tgt-src.A3.final"
        sym_path = output_dir / f"{base_name}.sym.A3.final"
        logger.debug(f"Output files: {forward_path.name}, {backward_path.name}, {sym_path.name}")

        # Create GIZA++ file containers
        forward_giza = GIZAPPA3FinalFile(str(forward_path))
        backward_giza = GIZAPPA3FinalFile(str(backward_path))
        sym_giza = GIZAPPA3FinalFile(str(sym_path))

        # Align all sentence pairs
        num_pairs = min(len(src_lines), len(tgt_lines))
        logger.info(f"Aligning {num_pairs} sentence pairs")

        try:
            for idx, (src_sent, tgt_sent) in enumerate(zip(src_lines[:num_pairs], tgt_lines[:num_pairs]), start=1):
                if idx % 100 == 0:  # Log progress every 100 pairs
                    logger.info(f"Progress: {idx}/{num_pairs} pairs aligned")
                fwd, bwd, sym = self.word_aligner.align_bidirectional(src_sent, tgt_sent, position=idx)
                forward_giza.add_sentence_pair(idx, fwd)
                backward_giza.add_sentence_pair(idx, bwd)
                sym_giza.add_sentence_pair(idx, sym)

            logger.info(f"All {num_pairs} sentence pairs aligned successfully")

            # Write output files
            logger.debug(f"Writing forward alignment to {forward_path}")
            forward_giza.save_file_as(str(forward_path), "utf-8")
            logger.debug(f"Writing backward alignment to {backward_path}")
            backward_giza.save_file_as(str(backward_path), "utf-8")
            logger.debug(f"Writing symmetrized alignment to {sym_path}")
            sym_giza.save_file_as(str(sym_path), "utf-8")

            logger.info(f"Alignment files written successfully")

            if verbose:
                print(
                    f"[file] {src_file.name} + {tgt_file.name}: {num_pairs} pairs -> "
                    f"{forward_path.name}, {backward_path.name}, {sym_path.name}"
                )

            return forward_path, backward_path, sym_path

        except Exception as e:
            logger.error(f"Failed to align file pair {src_file.name} + {tgt_file.name}: {e}", exc_info=True)
            raise
