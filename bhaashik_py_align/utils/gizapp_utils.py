"""
GIZA++ utilities for alignment symmetrization.

Implements the Grow-Diag-Final-And (GDFA) heuristic for symmetrizing
bidirectional word alignments.

Ported from Java BhaashikAlignmentAPI.
"""

import logging
from pathlib import Path
from typing import Set

from ..dto.datastr.gizappa3_final_file import GIZAPPA3FinalFile
from ..dto.datastr.word_aligned_sentence_string_pair import WordAlignedSentenceStringPair
from ..dto.datastr.pair import Pair


logger = logging.getLogger(__name__)


class GIZAPPUtils:
    """
    Utilities for processing and symmetrizing GIZA++ alignment output.

    Provides methods for loading bidirectional GIZA++ files and performing
    symmetrization using the GDFA (Grow-Diag-Final-And) heuristic.
    """

    @staticmethod
    def load_bidir_gizapp_output(
        giza_file_path_src_to_tgt: str,
        cs_src_to_tgt: str,
        giza_file_path_tgt_to_src: str,
        cs_tgt_to_src: str,
    ) -> Pair[GIZAPPA3FinalFile, GIZAPPA3FinalFile]:
        """
        Load bidirectional GIZA++ output files.

        Args:
            giza_file_path_src_to_tgt: Path to source-to-target GIZA++ file
            cs_src_to_tgt: Character encoding for source-to-target file
            giza_file_path_tgt_to_src: Path to target-to-source GIZA++ file
            cs_tgt_to_src: Character encoding for target-to-source file

        Returns:
            Pair of GIZAPPA3FinalFile objects (src-to-tgt, tgt-to-src)
        """
        gizapp_output: Pair[GIZAPPA3FinalFile, GIZAPPA3FinalFile] = Pair()

        src_to_tgt_a3_final = GIZAPPA3FinalFile(giza_file_path_src_to_tgt, cs_src_to_tgt)
        src_to_tgt_a3_final.read_file()

        tgt_to_src_a3_final = GIZAPPA3FinalFile(giza_file_path_tgt_to_src, cs_tgt_to_src)
        tgt_to_src_a3_final.read_file()

        gizapp_output.first = src_to_tgt_a3_final
        gizapp_output.second = tgt_to_src_a3_final

        return gizapp_output

    @staticmethod
    def symmetrize_bidir_gizapp_output(
        giza_file_path_src_to_tgt: str,
        cs_src_to_tgt: str,
        giza_file_path_tgt_to_src: str,
        cs_tgt_to_src: str,
    ) -> Pair[GIZAPPA3FinalFile, GIZAPPA3FinalFile]:
        """
        Symmetrize bidirectional GIZA++ output files.

        Args:
            giza_file_path_src_to_tgt: Path to source-to-target GIZA++ file
            cs_src_to_tgt: Character encoding for source-to-target file
            giza_file_path_tgt_to_src: Path to target-to-source GIZA++ file
            cs_tgt_to_src: Character encoding for target-to-source file

        Returns:
            Pair of symmetrized GIZAPPA3FinalFile objects
        """
        bidirectional_gizapp_output = GIZAPPUtils.load_bidir_gizapp_output(
            giza_file_path_src_to_tgt,
            cs_src_to_tgt,
            giza_file_path_tgt_to_src,
            cs_tgt_to_src,
        )

        logger.info("Loaded bi-directional GIZA++ output.")

        symmetrized_gizapp_output = GIZAPPUtils.bidir_gizapp_sym_bal_story(
            bidirectional_gizapp_output
        )

        if symmetrized_gizapp_output is not None:
            logger.info("Symmetrization completed.")
        else:
            logger.error("Symmetrization failed.")

        return symmetrized_gizapp_output

    @staticmethod
    def bidir_gizapp_sym_bal_story(
        bidirectional_giza_output: Pair[GIZAPPA3FinalFile, GIZAPPA3FinalFile]
    ) -> Pair[GIZAPPA3FinalFile, GIZAPPA3FinalFile]:
        """
        Perform story-level symmetrization on bidirectional GIZA++ output.

        Args:
            bidirectional_giza_output: Pair of GIZA++ files (src-to-tgt, tgt-to-src)

        Returns:
            Pair of symmetrized GIZA++ files, or None if input is invalid
        """
        src_to_tgt_giza_output = bidirectional_giza_output.first
        tgt_to_src_giza_output = bidirectional_giza_output.second

        if src_to_tgt_giza_output is None and tgt_to_src_giza_output is None:
            logger.error("Null story pair")
            return None

        num_src_to_tgt_gizapp_output = src_to_tgt_giza_output.count_sentence_pairs()
        num_tgt_to_src_gizapp_output = tgt_to_src_giza_output.count_sentence_pairs()

        if num_src_to_tgt_gizapp_output != num_tgt_to_src_gizapp_output:
            logger.error(
                f"srcToTgtGIZAPPOutputSrc length {num_src_to_tgt_gizapp_output} "
                f"srcToTgtGIZAPPOutputTgt length {num_tgt_to_src_gizapp_output} "
                f"is not equal."
            )
            return None

        symmetrized_gizapp_output_src = GIZAPPA3FinalFile(
            src_to_tgt_giza_output.file_path + ".sym",
            src_to_tgt_giza_output.charset,
        )
        symmetrized_gizapp_output_tgt = GIZAPPA3FinalFile(
            tgt_to_src_giza_output.file_path + ".sym",
            tgt_to_src_giza_output.charset,
        )

        for i in range(1, num_src_to_tgt_gizapp_output + 1):
            src_to_tgt_gizapp_sentence_pair = src_to_tgt_giza_output.get_sentence_pair(i)
            tgt_to_src_gizapp_sentence_pair = tgt_to_src_giza_output.get_sentence_pair(i)

            bidir_word_aligned_sentence_string_pair = Pair(
                src_to_tgt_gizapp_sentence_pair, tgt_to_src_gizapp_sentence_pair
            )

            symmetrized_sentence_pair = GIZAPPUtils.symmetrize_sentence_pair(
                bidir_word_aligned_sentence_string_pair
            )

            symmetrized_gizapp_output_src.add_sentence_pair(
                i, symmetrized_sentence_pair.first
            )
            symmetrized_gizapp_output_tgt.add_sentence_pair(
                i, symmetrized_sentence_pair.second
            )

        logger.info("Symmetrization at the the story-level complete.")

        symmetrization_ssf_story_pair = Pair(
            symmetrized_gizapp_output_src, symmetrized_gizapp_output_tgt
        )

        return symmetrization_ssf_story_pair

    @staticmethod
    def symmetrize_sentence_pair(
        bidir_gizapp_sentence_pair: Pair[
            WordAlignedSentenceStringPair, WordAlignedSentenceStringPair
        ]
    ) -> Pair[WordAlignedSentenceStringPair, WordAlignedSentenceStringPair]:
        """
        Symmetrize a single sentence pair using GDFA.

        Args:
            bidir_gizapp_sentence_pair: Pair of sentence pairs (src-to-tgt, tgt-to-src)

        Returns:
            Pair of symmetrized sentence pairs
        """
        symmetrized_sentence_pair: Pair[
            WordAlignedSentenceStringPair, WordAlignedSentenceStringPair
        ] = Pair()

        src_to_tgt_alignment_indices = (
            bidir_gizapp_sentence_pair.first.get_aligned_indices_for_sentence_pair()
        )
        tgt_to_src_alignment_indices = (
            bidir_gizapp_sentence_pair.second.get_aligned_indices_for_sentence_pair()
        )

        # Symmetrize alignments using GDFA
        symmetrized_alignments_dir1 = GIZAPPUtils.symmetrize_alignment_indices_gdfa(
            src_to_tgt_alignment_indices, tgt_to_src_alignment_indices
        )

        symmetrized_alignments_dir2 = GIZAPPUtils.symmetrize_alignment_indices_gdfa(
            tgt_to_src_alignment_indices, src_to_tgt_alignment_indices
        )

        symmetrized_src_to_tgt_sentence_pair = (
            bidir_gizapp_sentence_pair.first.create_copy()
        )
        symmetrized_tgt_to_src_sentence_pair = (
            bidir_gizapp_sentence_pair.second.create_copy()
        )

        symmetrized_src_to_tgt_sentence_pair.clear_alignments()
        symmetrized_tgt_to_src_sentence_pair.clear_alignments()

        for alignment in symmetrized_alignments_dir1:
            src_index = alignment.first
            tgt_index = alignment.second

            symmetrized_src_to_tgt_sentence_pair.add_alignment(src_index, tgt_index)

        for alignment in symmetrized_alignments_dir2:
            tgt_index = alignment.first
            src_index = alignment.second

            symmetrized_tgt_to_src_sentence_pair.add_alignment(tgt_index, src_index)

        symmetrized_sentence_pair.first = symmetrized_src_to_tgt_sentence_pair
        symmetrized_sentence_pair.second = symmetrized_tgt_to_src_sentence_pair

        logger.info("Symmetrization at the sentence-level for the above sentence complete.")

        return symmetrized_sentence_pair

    @staticmethod
    def reverse_indices(
        indices: Set[Pair[int, int]]
    ) -> Set[Pair[int, int]]:
        """
        Reverse alignment index pairs.

        Args:
            indices: Set of (first, second) index pairs

        Returns:
            Set of reversed (second, first) index pairs
        """
        reversed_indices: Set[Pair[int, int]] = set()

        for pair in indices:
            reversed_indices.add(Pair(pair.second, pair.first))

        return reversed_indices

    @staticmethod
    def symmetrize_alignment_indices_gdfa(
        src_to_tgt_alignment_indices: Set[Pair[int, int]],
        tgt_to_src_alignment_indices: Set[Pair[int, int]],
    ) -> Set[Pair[int, int]]:
        """
        Symmetrize alignments using the Grow-Diag-And-Final (GDFA) heuristic.

        The GDFA algorithm:
        1. Start with the intersection of source→target and target→source alignments
        2. Iteratively grow by adding neighbors (8 directions) from the union
        3. Final pass adds all remaining alignments from both directions

        Args:
            src_to_tgt_alignment_indices: Direct alignment indices (source-to-target)
            tgt_to_src_alignment_indices: Inverse alignment indices (target-to-source)

        Returns:
            Symmetrized alignment indices as a set of (source, target) pairs
        """
        # Reverse target-to-source to make it source-to-target format
        tgt_to_src_alignment_indices = GIZAPPUtils.reverse_indices(
            tgt_to_src_alignment_indices
        )

        # Initialize the symmetrized alignment with the intersection of the two sets
        sym_alignment_indices = set(src_to_tgt_alignment_indices)
        sym_alignment_indices.intersection_update(
            tgt_to_src_alignment_indices
        )  # Intersection

        # Add union of direct and inverse alignments
        union_alignment_indices = set(src_to_tgt_alignment_indices)
        union_alignment_indices.update(tgt_to_src_alignment_indices)

        added = True
        while added:
            added = False

            # Iterate over each alignment in the current symmetrized alignment
            # Make a copy to avoid modification during iteration
            for point in list(sym_alignment_indices):
                src = point.first
                tgt = point.second

                # Check all 8 neighboring cells around the current point
                for dx in range(-1, 2):
                    for dy in range(-1, 2):
                        if dx == 0 and dy == 0:
                            continue  # Skip the current point

                        neighbor_src = src + dx
                        neighbor_tgt = tgt + dy

                        neighbor = Pair(neighbor_src, neighbor_tgt)

                        # Add neighbor if it's in the union and not already in symmetrized set
                        if (
                            neighbor in union_alignment_indices
                            and neighbor not in sym_alignment_indices
                        ):
                            sym_alignment_indices.add(neighbor)
                            added = True  # Mark that a new alignment was added

        # Final pass: Add any remaining direct or inverse alignments not already in the set
        sym_alignment_indices.update(src_to_tgt_alignment_indices)
        sym_alignment_indices.update(tgt_to_src_alignment_indices)

        logger.info("GDFA for the above sentence complete.")

        return sym_alignment_indices

    @staticmethod
    def save_data(
        symmetrized_giza_output: Pair[GIZAPPA3FinalFile, GIZAPPA3FinalFile],
        giza_file: Path,
        charset: str,
    ) -> None:
        """
        Save symmetrized GIZA++ output to files.

        Args:
            symmetrized_giza_output: Pair of symmetrized GIZA++ files
            giza_file: Base file path for saving
            charset: Character encoding
        """
        src_to_tgt_gizappa3_final_file = symmetrized_giza_output.first
        tgt_to_src_gizappa3_final_file = symmetrized_giza_output.second

        # Save source-to-target
        src_to_tgt_path = str(giza_file.parent / "sample.src-to-tgt.bho-hin.sym.txt")
        src_to_tgt_gizappa3_final_file.save_file_as(src_to_tgt_path, charset)

        # Save target-to-source
        tgt_to_src_path = str(giza_file.parent / "sample.tgt-to-src.bho-hin.sym.txt")
        tgt_to_src_gizappa3_final_file.save_file_as(tgt_to_src_path, charset)


# Example usage
def main():
    """
    Example usage of GIZAPPUtils for symmetrizing GIZA++ alignment files.
    """
    # Configure logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )

    # File paths (update these to your actual file paths)
    giza_file_path_src_to_tgt = (
        "data/word-aligned/sample.hin-bho.A3.final"
    )
    cs_src_to_tgt = "UTF-8"
    giza_file_path_tgt_to_src = (
        "data/word-aligned/sample.bho-hin.A3.final"
    )
    cs_tgt_to_src = "UTF-8"

    giza_file_path = "data/word-aligned/symmetrized.bho-hin.A3.final"
    sym_file = Path(giza_file_path)
    charset = "UTF-8"

    # Perform symmetrization
    symmetrized_src_to_tgt_giza_output = GIZAPPUtils.symmetrize_bidir_gizapp_output(
        giza_file_path_src_to_tgt,
        cs_src_to_tgt,
        giza_file_path_tgt_to_src,
        cs_tgt_to_src,
    )

    # Save symmetrized output
    GIZAPPUtils.save_data(symmetrized_src_to_tgt_giza_output, sym_file, charset)

    logger.info("Symmetrization complete. Output saved.")


if __name__ == "__main__":
    main()
