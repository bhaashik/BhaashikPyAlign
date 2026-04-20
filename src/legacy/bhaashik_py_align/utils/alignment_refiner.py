"""
Alignment refiner using linguistic heuristics from UD treebanks.

Refines crude word alignments by leveraging syntactic structure from UD
treebanks (in SSF format). Applies chunk boundary, head-dependent,
postposition, and compound word heuristics.
"""

import logging
from pathlib import Path
from typing import List, Optional, Set

from ..dto.datastr.gizappa3_final_file import GIZAPPA3FinalFile
from ..dto.datastr.word_aligned_sentence_string_pair import WordAlignedSentenceStringPair
from ..dto.datastr.pair import Pair

from .treebank_loader import TreebankLoader, SentenceMatchingStrategy, is_ssf_available
from .ssf_alignment_mapper import SSFAlignmentMapper

# Import heuristics (will be implemented next)
try:
    from .linguistic_heuristics import (
        chunk_boundary_heuristic,
        head_dependent_heuristic,
        postposition_attachment_heuristic,
        compound_word_heuristic,
    )
    _HEURISTICS_AVAILABLE = True
except ImportError:
    _HEURISTICS_AVAILABLE = False


logger = logging.getLogger(__name__)


# Available heuristics
AVAILABLE_HEURISTICS = [
    "chunk_boundary",
    "head_dependent",
    "postposition",
    "compound",
]


class AlignmentRefiner:
    """
    Refines word alignments using linguistic heuristics from UD treebanks.

    Applies syntactic and morphological heuristics to improve alignment quality:
    - Chunk boundary: Align all words in a chunk if any is aligned
    - Head-dependent: Propagate alignments from heads to dependents
    - Postposition: Attach postpositions to their head nouns
    - Compound: Handle many-to-one alignments for compounds

    Supports:
    - One or both treebanks (source/target)
    - Multiple sentence matching strategies
    - Configurable heuristics

    Args:
        src_treebank_path: Path to source language treebank (SSF format)
        tgt_treebank_path: Path to target language treebank (SSF format)
        heuristics: List of heuristics to apply (default: all)
        matching_strategy: Strategy for sentence matching
        encoding: File encoding (default: utf-8)

    Example:
        >>> refiner = AlignmentRefiner(
        ...     src_treebank_path="data/hindi_ud.ssf",
        ...     heuristics=["chunk_boundary", "head_dependent"],
        ... )
        >>> refined = refiner.refine_alignment(alignment_pair, sentence_idx=0)
    """

    def __init__(
        self,
        src_treebank_path: Optional[Path] = None,
        tgt_treebank_path: Optional[Path] = None,
        heuristics: Optional[List[str]] = None,
        matching_strategy: SentenceMatchingStrategy = SentenceMatchingStrategy.LINE_NUMBER,
        encoding: str = "utf-8",
    ):
        """Initialize alignment refiner."""
        if not is_ssf_available():
            raise ImportError(
                "BhaashikSSFPyAPI is required for alignment refinement. "
                "Please ensure it is installed or available in the parent directory."
            )

        if not _HEURISTICS_AVAILABLE:
            raise ImportError("Linguistic heuristics module not available")

        if src_treebank_path is None and tgt_treebank_path is None:
            raise ValueError("At least one treebank path must be provided")

        # Configure heuristics
        if heuristics is None:
            self.heuristics = AVAILABLE_HEURISTICS.copy()
        else:
            # Validate heuristics
            invalid = set(heuristics) - set(AVAILABLE_HEURISTICS)
            if invalid:
                raise ValueError(f"Invalid heuristics: {invalid}. "
                               f"Available: {AVAILABLE_HEURISTICS}")
            self.heuristics = heuristics

        logger.info(f"Initializing AlignmentRefiner with heuristics: {self.heuristics}")

        # Initialize treebank loaders
        self.src_loader: Optional[TreebankLoader] = None
        self.tgt_loader: Optional[TreebankLoader] = None

        if src_treebank_path:
            self.src_loader = TreebankLoader(
                src_treebank_path,
                matching_strategy,
                encoding,
            )
            logger.info(f"Source treebank loaded: {src_treebank_path}")

        if tgt_treebank_path:
            self.tgt_loader = TreebankLoader(
                tgt_treebank_path,
                matching_strategy,
                encoding,
            )
            logger.info(f"Target treebank loaded: {tgt_treebank_path}")

    def refine_alignment(
        self,
        alignment_pair: WordAlignedSentenceStringPair,
        sentence_index: int,
        src_text: Optional[str] = None,
        tgt_text: Optional[str] = None,
    ) -> WordAlignedSentenceStringPair:
        """
        Refine a single aligned sentence pair using treebank annotations.

        Process:
        1. Load corresponding SSF sentences from treebank(s)
        2. Map tokens to alignment indices
        3. Apply heuristics in sequence
        4. Return refined alignment (new object, original unchanged)

        Args:
            alignment_pair: Original aligned sentence pair
            sentence_index: Sentence index for treebank lookup (0-based)
            src_text: Source sentence text (for text matching)
            tgt_text: Target sentence text (for text matching)

        Returns:
            Refined WordAlignedSentenceStringPair
        """
        logger.debug(f"Refining alignment for sentence {sentence_index}")

        # Load SSF sentences
        src_ssf = None
        tgt_ssf = None

        if self.src_loader:
            src_ssf = self.src_loader.get_sentence(
                line_number=sentence_index,
                text=src_text,
            )
            if src_ssf is None:
                logger.warning(f"Source SSF not found for sentence {sentence_index}")

        if self.tgt_loader:
            tgt_ssf = self.tgt_loader.get_sentence(
                line_number=sentence_index,
                text=tgt_text,
            )
            if tgt_ssf is None:
                logger.warning(f"Target SSF not found for sentence {sentence_index}")

        if src_ssf is None and tgt_ssf is None:
            logger.warning(f"No SSF trees found for sentence {sentence_index}, returning original")
            return alignment_pair

        # Create mappers
        src_mapper = None
        tgt_mapper = None

        if src_ssf:
            src_text_for_mapping = alignment_pair.get_src_sentence() or ""
            src_mapper = SSFAlignmentMapper(src_ssf, src_text_for_mapping)
            logger.debug(f"Source mapper: {src_mapper}")

        if tgt_ssf:
            # For target, we need the sentence without alignment indices
            tgt_tokens = []
            for i in range(alignment_pair.tgt_sentence_length):
                token = alignment_pair.get_target_unit(i)
                if token:
                    tgt_tokens.append(token)
            tgt_text_for_mapping = " ".join(tgt_tokens)
            tgt_mapper = SSFAlignmentMapper(tgt_ssf, tgt_text_for_mapping)
            logger.debug(f"Target mapper: {tgt_mapper}")

        # Collect new alignments to add (use set to avoid duplicates)
        new_alignments: Set[Pair] = set()

        # Apply heuristics
        for heuristic_name in self.heuristics:
            logger.debug(f"Applying heuristic: {heuristic_name}")

            if heuristic_name == "chunk_boundary":
                # Apply to source if available
                if src_ssf and src_mapper:
                    pairs = chunk_boundary_heuristic(
                        alignment_pair, src_ssf, src_mapper, is_source=True
                    )
                    new_alignments.update(pairs)

                # Apply to target if available
                if tgt_ssf and tgt_mapper:
                    pairs = chunk_boundary_heuristic(
                        alignment_pair, tgt_ssf, tgt_mapper, is_source=False
                    )
                    new_alignments.update(pairs)

            elif heuristic_name == "head_dependent":
                # Apply to source if available
                if src_ssf and src_mapper:
                    pairs = head_dependent_heuristic(
                        alignment_pair, src_ssf, src_mapper, is_source=True
                    )
                    new_alignments.update(pairs)

                # Apply to target if available
                if tgt_ssf and tgt_mapper:
                    pairs = head_dependent_heuristic(
                        alignment_pair, tgt_ssf, tgt_mapper, is_source=False
                    )
                    new_alignments.update(pairs)

            elif heuristic_name == "postposition":
                # Apply to source if available
                if src_ssf and src_mapper:
                    pairs = postposition_attachment_heuristic(
                        alignment_pair, src_ssf, src_mapper, is_source=True
                    )
                    new_alignments.update(pairs)

                # Apply to target if available
                if tgt_ssf and tgt_mapper:
                    pairs = postposition_attachment_heuristic(
                        alignment_pair, tgt_ssf, tgt_mapper, is_source=False
                    )
                    new_alignments.update(pairs)

            elif heuristic_name == "compound":
                # Apply to source if available
                if src_ssf and src_mapper:
                    pairs = compound_word_heuristic(
                        alignment_pair, src_ssf, src_mapper, is_source=True
                    )
                    new_alignments.update(pairs)

                # Apply to target if available
                if tgt_ssf and tgt_mapper:
                    pairs = compound_word_heuristic(
                        alignment_pair, tgt_ssf, tgt_mapper, is_source=False
                    )
                    new_alignments.update(pairs)

        # Create refined alignment pair (copy original and add new alignments)
        refined_pair = self._copy_alignment_pair(alignment_pair)

        # Add new alignments
        added_count = 0
        for pair in new_alignments:
            # Check if alignment already exists
            if not refined_pair.has_alignment(pair.first, pair.second):
                refined_pair.add_alignment(pair.first, pair.second)
                added_count += 1

        logger.info(f"Refinement complete: added {added_count} new alignments")

        return refined_pair

    def _copy_alignment_pair(
        self,
        original: WordAlignedSentenceStringPair
    ) -> WordAlignedSentenceStringPair:
        """
        Create a copy of alignment pair.

        Args:
            original: Original alignment pair

        Returns:
            Copy of alignment pair
        """
        # Create new pair with same metadata and sentences
        metadata = original.get_metadata() or ""
        src_sentence = original.get_src_sentence() or ""

        # Reconstruct target sentence with alignment indices
        tgt_tokens = []
        for i in range(original.tgt_sentence_length):
            token = original.get_target_unit(i)
            if token:
                aligned_srcs = original.get_aligned_sources(i)
                aligned_src_list = list(aligned_srcs) if aligned_srcs else []
                tgt_tokens.append(f"{token} ({{ {' '.join(str(s) for s in aligned_src_list)} }})")

        tgt_sentence = " ".join(tgt_tokens)

        # Create new pair
        return WordAlignedSentenceStringPair(metadata, src_sentence, tgt_sentence)

    def refine_file(
        self,
        alignment_file: Path,
        output_file: Path,
        verbose: bool = False,
    ) -> None:
        """
        Refine all alignments in a GIZA++ A3.final file.

        Args:
            alignment_file: Input GIZA++ A3.final file
            output_file: Output refined GIZA++ A3.final file
            verbose: Print progress messages
        """
        logger.info(f"Refining alignments from: {alignment_file}")
        logger.info(f"Output file: {output_file}")

        # Read input file
        gizapp_file = GIZAPPA3FinalFile(str(alignment_file), "utf-8")
        gizapp_file.read_file()

        sentence_pairs = gizapp_file.get_sentence_pairs()
        total = len(sentence_pairs)

        logger.info(f"Loaded {total} sentence pairs")

        # Refine each sentence pair
        refined_pairs = []
        for idx, pair in enumerate(sentence_pairs):
            if verbose and (idx + 1) % 100 == 0:
                logger.info(f"Progress: {idx + 1}/{total}")

            refined = self.refine_alignment(pair, sentence_index=idx)
            refined_pairs.append(refined)

        # Write output file
        output_gizapp = GIZAPPA3FinalFile(str(output_file), "utf-8")
        for pair in refined_pairs:
            output_gizapp.add_sentence_pair(pair)

        output_gizapp.write_file()

        logger.info(f"Refinement complete: {output_file}")
