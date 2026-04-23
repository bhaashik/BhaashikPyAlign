"""
GIZA++ A3.final format container and symmetrization utilities.

Merges GIZAPPA3FinalFile (data container) and GIZAPPUtils (GDFA symmetrizer).
Ported from Java BhaashikAlignmentAPI.
"""

import re
import logging
from pathlib import Path
from typing import Optional, Dict, Set, TextIO

from ..core.hash_map import ConcurrentLinkedHashMap
from ..core.align_pair import WordAlignedSentenceStringPair
from ..core.pair_factory import SentencePairFactory
from ..core.pair import Pair


logger = logging.getLogger(__name__)


class GIZAPPA3FinalFile:
    """
    Container for reading and writing GIZA++ A3.final format alignment files.

    GIZA++ A3.final format consists of triplets of lines:
    1. Metadata: # Sentence pair (N) source length X target length Y alignment score : Z
    2. Source sentence: word1 word2 word3 ...
    3. Target sentence with alignments: word1 ({ idx1 idx2 }) word2 ({ idx3 }) ...

    All file operations use UTF-8 encoding by default for Indic language support.
    """

    def __init__(self, file_path: str, charset: str = "UTF-8"):
        """
        Initialize a GIZA++ A3.final file container.

        Args:
            file_path: Path to the GIZA++ file
            charset: Character encoding (default: UTF-8)
        """
        self._sentence_pair_position_to_pair_map: ConcurrentLinkedHashMap[
            int, WordAlignedSentenceStringPair
        ] = ConcurrentLinkedHashMap()

        self._file_path = file_path
        self._charset = charset

    def count_sentence_pairs(self) -> int:
        """
        Get the number of sentence pairs in this file.

        Returns:
            Number of sentence pairs
        """
        return self._sentence_pair_position_to_pair_map.size()

    def get_sentence_pair(self, index: int) -> Optional[WordAlignedSentenceStringPair]:
        """
        Get a sentence pair by index.

        Args:
            index: Sentence pair index

        Returns:
            WordAlignedSentenceStringPair or None if not found
        """
        return self._sentence_pair_position_to_pair_map.get(index)

    def add_sentence_pair(
        self, index: int, sentence_pair: WordAlignedSentenceStringPair
    ) -> None:
        """
        Add a sentence pair at a specific index.

        Args:
            index: Sentence pair index
            sentence_pair: WordAlignedSentenceStringPair to add
        """
        self._sentence_pair_position_to_pair_map.put(index, sentence_pair)

    def add_sentence_pair_at_end(
        self, sentence_pair: WordAlignedSentenceStringPair
    ) -> None:
        """
        Add a sentence pair at the end.

        Args:
            sentence_pair: WordAlignedSentenceStringPair to add
        """
        size = self._sentence_pair_position_to_pair_map.size()
        self._sentence_pair_position_to_pair_map.put(size, sentence_pair)

    def read_file(self) -> int:
        """
        Read the GIZA++ A3.final file.

        Returns:
            0 on success, -1 on failure
        """
        return self.read_a3_final_file(self._file_path, self._charset)

    def read_a3_final_file(self, giza_file_path: str, charset: str) -> int:
        """
        Read a GIZA++ A3.final format file.

        Args:
            giza_file_path: Path to the GIZA++ file
            charset: Character encoding

        Returns:
            0 on success, -1 on failure
        """
        try:
            giza_file = Path(giza_file_path)

            if not giza_file.exists():
                logger.error(f"File does not exist: {giza_file_path}")
                return -1

            with open(giza_file, 'r', encoding=charset) as file:
                # Regex patterns
                meta_pattern = re.compile(
                    r"# Sentence pair \((\d+)\) source length (\d+) target length (\d+) alignment score : ([eE0-9.-]+)"
                )
                src_sentence_pattern = re.compile(r"\S+")
                alignment_pattern = re.compile(r"(\S+) \(\{(.*?)\}\)")

                # State variables
                sentence_pair_metadata: Optional[str] = None
                source_sentence: Optional[str] = None
                target_sentence_with_alignments: Optional[str] = None

                line_number = 0
                sen_pair_position = 1
                new_sentence_pair_triplet_beg = True

                for line in file:
                    line_number += 1

                    meta_matcher = meta_pattern.search(line)
                    src_sen_matcher = src_sentence_pattern.search(line)
                    alignment_matcher = alignment_pattern.search(line)

                    # Line 1 of triplet: Metadata
                    if meta_matcher:
                        sen_pair_position = int(meta_matcher.group(1))

                        if line_number % 3 != 1:
                            error_msg = (
                                f"Something wrong with the .A3.final file {giza_file_path} "
                                f"as: lineNumber % 3 != 1"
                            )
                            logger.error(error_msg)
                            logger.error(f"Line number: {line_number}")
                            raise IOError(error_msg)

                        sentence_pair_metadata = line.strip()
                        new_sentence_pair_triplet_beg = True

                    # Line 2 of triplet: Source sentence
                    elif (line_number % 3 == 2) and new_sentence_pair_triplet_beg:
                        source_sentence = line.strip()

                    # Line 3 of triplet: Target sentence with alignments
                    elif (
                        line_number % 3 == 0
                        and alignment_matcher
                        and new_sentence_pair_triplet_beg
                    ):
                        target_sentence_with_alignments = line.strip()
                        new_sentence_pair_triplet_beg = False

                        # Create sentence pair
                        if (
                            sentence_pair_metadata is not None
                            and source_sentence is not None
                            and target_sentence_with_alignments is not None
                        ):
                            giza_sentence_pair = SentencePairFactory.create_word_aligned_sentence_string_pair(
                                sentence_pair_metadata,
                                source_sentence,
                                target_sentence_with_alignments,
                            )

                            self._sentence_pair_position_to_pair_map.put(
                                sen_pair_position, giza_sentence_pair
                            )
                    else:
                        error_msg = (
                            f"Something wrong with the .A3.final file {giza_file_path}"
                        )
                        logger.error(error_msg)
                        logger.error(f"Line number: {line_number}")
                        logger.error(f"Sentence pair position: {sen_pair_position}")
                        raise IOError(error_msg)

            return 0

        except IOError as ex:
            logger.error(f"Error reading file: {ex}")
            return -1
        except Exception as ex:
            logger.error(f"Unexpected error: {ex}")
            return -1

    def clear_all(self) -> None:
        """Clear all sentence pairs from the container."""
        self._sentence_pair_position_to_pair_map.clear()

    def clear_and_add_all(
        self,
        sen_pairs: ConcurrentLinkedHashMap[int, WordAlignedSentenceStringPair],
    ) -> None:
        """
        Clear existing sentence pairs and add new ones.

        Args:
            sen_pairs: Map of sentence pairs to add
        """
        self._sentence_pair_position_to_pair_map.clear()

        # Copy all entries
        for key, value in sen_pairs.items():
            self._sentence_pair_position_to_pair_map.put(key, value)

    def get_copy(self) -> ConcurrentLinkedHashMap[int, WordAlignedSentenceStringPair]:
        """
        Get a copy of all sentence pairs.

        Returns:
            Copy of the sentence pair map
        """
        sen_pairs: ConcurrentLinkedHashMap[
            int, WordAlignedSentenceStringPair
        ] = ConcurrentLinkedHashMap()

        for key, value in self._sentence_pair_position_to_pair_map.items():
            sen_pairs.put(key, value)

        return sen_pairs

    def write_sentence_pairs(self, writer: TextIO) -> None:
        """
        Write all sentence pairs to a writer.

        Args:
            writer: File writer or stream
        """
        for entry in self._sentence_pair_position_to_pair_map.items():
            sen_pair = entry[1]
            sen_pair.write_sentence_pair(writer)

    def save_file(self) -> int:
        """
        Save the sentence pairs to the original file.

        Returns:
            0 on success, -1 on failure
        """
        return self.save_file_as(self._file_path, self._charset)

    def save_file_as(self, file_path: str, charset: str) -> int:
        """
        Save the sentence pairs to a specified file.

        Args:
            file_path: Path to save the file
            charset: Character encoding

        Returns:
            0 on success, -1 on failure
        """
        try:
            file_as = Path(file_path)

            # Create parent directory if it doesn't exist
            if file_as.parent:
                file_as.parent.mkdir(parents=True, exist_ok=True)
                if not file_as.parent.exists():
                    logger.info(f"File path created: {file_as.parent}")

            logger.info(f"File being written to: {file_as.absolute()}")

            with open(file_as, 'w', encoding=charset) as writer:
                self.write_sentence_pairs(writer)

            return 0

        except IOError as ex:
            logger.error(f"Error writing file: {ex}")
            return -1
        except Exception as ex:
            logger.error(f"Unexpected error: {ex}")
            return -1

    def get_all_sentence_pairs(self) -> Dict[int, WordAlignedSentenceStringPair]:
        """
        Get all sentence pairs as a dictionary.

        Returns:
            Dictionary mapping position to sentence pair
        """
        result = {}
        for key, value in self._sentence_pair_position_to_pair_map.items():
            result[key] = value
        return result

    # Properties

    @property
    def file_path(self) -> str:
        """Get the file path."""
        return self._file_path

    @property
    def charset(self) -> str:
        """Get the character encoding."""
        return self._charset

    # Special methods

    def __str__(self) -> str:
        """
        Convert all sentence pairs to string format.

        Returns:
            All sentence pairs in GIZA++ A3.final format
        """
        str_list = []

        for entry in self._sentence_pair_position_to_pair_map.items():
            sen_pair = entry[1]
            str_list.append(str(sen_pair))

        return "".join(str_list)

    def __repr__(self) -> str:
        """Developer-friendly representation."""
        return (
            f"GIZAPPA3FinalFile(file_path='{self._file_path}', "
            f"num_pairs={self.count_sentence_pairs()})"
        )

    def __len__(self) -> int:
        """Get the number of sentence pairs."""
        return self.count_sentence_pairs()

    def __getitem__(self, index: int) -> Optional[WordAlignedSentenceStringPair]:
        """Get sentence pair by index."""
        return self.get_sentence_pair(index)

    def __setitem__(self, index: int, value: WordAlignedSentenceStringPair) -> None:
        """Set sentence pair at index."""
        self.add_sentence_pair(index, value)

    def __iter__(self):
        """Iterate over sentence pairs."""
        for key, value in self._sentence_pair_position_to_pair_map.items():
            yield value

    def __contains__(self, index: int) -> bool:
        """Check if index exists."""
        return self._sentence_pair_position_to_pair_map.contains_key(index)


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
