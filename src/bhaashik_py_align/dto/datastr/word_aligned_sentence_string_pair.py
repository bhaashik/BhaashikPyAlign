"""
Represents an aligned sentence pair where words within sentences are aligned.

Ported from Java BhaashikAlignmentAPI.
"""

import re
from typing import List, Optional, Set
from sortedcontainers import SortedSet

from .alignment_data_structure import AlignmentDataStructure
from .pair import Pair
from .wrd_align_sen_pair_str_metadata import WrdAlignSenPairStrMetaData


class WordAlignedSentenceStringPair(AlignmentDataStructure[str, str, str, str]):
    """
    Represents a pair of aligned sentences with word-level alignments.

    Parses and manages GIZA++ A3.final format alignment data.
    Format example:
        # Sentence pair (N) source length X target length Y alignment score : Z
        source word1 word2 word3 ...
        target1 ({ src_idx1 src_idx2 }) target2 ({ src_idx3 }) ...
    """

    def __init__(
        self,
        metadata: Optional[str] = None,
        src_sentence: Optional[str] = None,
        tgt_sentence_with_alignments: Optional[str] = None,
        src_metadata: Optional[WrdAlignSenPairStrMetaData] = None,
        tgt_metadata: Optional[WrdAlignSenPairStrMetaData] = None
    ):
        """
        Initialize a word-aligned sentence pair.

        Args:
            metadata: Metadata line from GIZA++ format
            src_sentence: Source sentence string
            tgt_sentence_with_alignments: Target sentence with alignment indices
            src_metadata: Source metadata object (alternative initialization)
            tgt_metadata: Target metadata object (alternative initialization)
        """
        super().__init__()

        self._sentence_pair_position: int = 0
        self._src_sentence_length: int = 0
        self._tgt_sentence_length: int = 0
        self._src_to_tgt_alignment_score: float = 0.0
        self._src_to_tgt_sentence_pair_metadata: Optional[str] = None
        self._source_sentence: Optional[str] = None
        self._target_sentence_with_alignments: Optional[str] = None

        if metadata is not None and src_sentence is not None and tgt_sentence_with_alignments is not None:
            self._src_to_tgt_sentence_pair_metadata = metadata
            self._source_sentence = src_sentence
            self._target_sentence_with_alignments = tgt_sentence_with_alignments
            self._parse_line_triplet(metadata, src_sentence, tgt_sentence_with_alignments, False)
        elif src_metadata is not None and tgt_metadata is not None:
            self.parse(False)
            self.parse(True)

    def parse(self, reverse: bool = False) -> None:
        """
        Parse the alignment data.

        Args:
            reverse: If True, parse in reverse direction
        """
        if self._src_to_tgt_sentence_pair_metadata and self._source_sentence and self._target_sentence_with_alignments:
            self._parse_line_triplet(
                self._src_to_tgt_sentence_pair_metadata,
                self._source_sentence,
                self._target_sentence_with_alignments,
                reverse
            )

    def _parse_line_triplet(
        self,
        metadata: str,
        src_sentence: str,
        tgt_sentence_with_src_alignments: str,
        reverse: bool = False
    ) -> None:
        """
        Parse a GIZA++ format triplet (metadata, source, target with alignments).

        Args:
            metadata: Metadata line with sentence pair info
            src_sentence: Source sentence string
            tgt_sentence_with_src_alignments: Target sentence with alignment indices
            reverse: If True, parse in reverse direction
        """
        # Parse metadata to extract sentence pair position, lengths, and alignment score
        meta_pattern = re.compile(
            r"# Sentence pair \((\d+)\) source length (\d+) target length (\d+) alignment score : ([eE0-9.-]+)"
        )
        meta_match = meta_pattern.search(metadata)

        if meta_match:
            self._sentence_pair_position = int(meta_match.group(1))
            self._src_sentence_length = int(meta_match.group(2))
            self._tgt_sentence_length = int(meta_match.group(3))
            self._src_to_tgt_alignment_score = float(meta_match.group(4))

        # Store source words in a map (0-based indexing)
        src_words = src_sentence.split(" ")
        for i, word in enumerate(src_words):
            if i not in self._src_index_to_unit_map:
                self._src_index_to_unit_map[i] = word

        # Parse target sentence and alignments using regex
        alignment_pattern = re.compile(r"(\S+) \(\{(.*?)\}\)")
        number_pattern = re.compile(r"(\d+)")

        tgt_index = 1  # 1-based indexing for target words, 1 is for the NULL value

        for align_match in alignment_pattern.finditer(tgt_sentence_with_src_alignments):
            tgt_word = align_match.group(1)
            alignment_str = align_match.group(2)

            self._tgt_index_to_unit_map[tgt_index] = tgt_word

            if alignment_str.strip():
                aligned_src_indices = alignment_str.split()

                for index_str in aligned_src_indices:
                    index_match = number_pattern.search(index_str)

                    if index_match:
                        src_idx = int(index_str)
                        self.add_alignment(src_idx, tgt_index)

            tgt_index += 1

    def _print_data_summary(self) -> None:
        """Print a summary of the parsed data (for debugging)."""
        print(f"Sentence pair metadata: {self._src_to_tgt_sentence_pair_metadata}")
        print(f"Source Words Map Size: {len(self._src_index_to_unit_map)}")
        print(f"Target Words Map Size: {len(self._tgt_index_to_unit_map)}")

        null_entry = self._src_to_tgt_alignment_indices.get(1)
        if null_entry:
            print(f"NULL Alignments Size: {len(null_entry)}")

        print(f"First few Source-Target Alignments: {self._src_to_tgt_alignment_indices}")
        print(f"First few Target-Source Alignments: {self._tgt_to_src_alignment_indices}")

    # Getters

    @property
    def sentence_pair_position(self) -> int:
        """Get the sentence pair position."""
        return self._sentence_pair_position

    @property
    def src_sentence_length(self) -> int:
        """Get the source sentence length."""
        return self._src_sentence_length

    @property
    def tgt_sentence_length(self) -> int:
        """Get the target sentence length."""
        return self._tgt_sentence_length

    @property
    def src_to_tgt_alignment_score(self) -> float:
        """Get the source-to-target alignment score."""
        return self._src_to_tgt_alignment_score

    def get_source_sentence(self) -> Optional[str]:
        """Get the source sentence string."""
        return self._source_sentence

    def get_target_sentence(self) -> Optional[str]:
        """Get the target sentence string."""
        return self._target_sentence_with_alignments

    def get_metadata(self) -> Optional[str]:
        """Get the metadata string."""
        return self._src_to_tgt_sentence_pair_metadata

    def get_src_sentence(self) -> Optional[str]:
        """Get the source sentence string."""
        return self._source_sentence

    def get_tgt_sentence_with_alignments(self) -> Optional[str]:
        """Get the target sentence with alignments."""
        return self._target_sentence_with_alignments

    def get_tgt_aligned_indices_clone(self, source_word_index: int) -> List[int]:
        """
        Get a copy of target indices aligned to a source word.

        Args:
            source_word_index: The source word index

        Returns:
            List of aligned target indices
        """
        indices = self._tgt_to_src_alignment_indices.get(source_word_index, SortedSet())
        return list(indices)

    def get_src_aligned_indices_clone(self, target_word_index: int) -> List[int]:
        """
        Get a copy of source indices aligned to a target word.

        Args:
            target_word_index: The target word index

        Returns:
            List of aligned source indices
        """
        indices = self._src_to_tgt_alignment_indices.get(target_word_index, SortedSet())
        return list(indices)

    def get_aligned_indices_for_sentence_pair(self) -> Set[Pair[int, int]]:
        """
        Get all alignment index pairs for this sentence pair.

        Returns:
            Set of Pair objects representing (source_idx, target_idx) alignments
        """
        alignment_indices: Set[Pair[int, int]] = set()

        for tgt_index, src_indices in self._tgt_to_src_alignment_indices.items():
            for src_index in src_indices:
                alignment_indices.add(Pair(src_index, tgt_index))

        return alignment_indices

    def create_copy(self) -> 'WordAlignedSentenceStringPair':
        """
        Create a copy of this sentence pair.

        Returns:
            New WordAlignedSentenceStringPair with same data
        """
        return WordAlignedSentenceStringPair(
            self.get_metadata(),
            self.get_src_sentence(),
            self.get_tgt_sentence_with_alignments()
        )

    def revise_alignments(
        self,
        same_sen_pair_other_direction: 'WordAlignedSentenceStringPair',
        sen_pair_aligned_indices: Set[Pair[int, int]]
    ) -> 'WordAlignedSentenceStringPair':
        """
        Revise alignments based on symmetrized indices.

        Args:
            same_sen_pair_other_direction: Sentence pair from other direction
            sen_pair_aligned_indices: Set of symmetrized alignment index pairs

        Returns:
            New sentence pair with revised alignments
        """
        revised_sentence_pair = same_sen_pair_other_direction.create_copy()
        # TODO: Implement revision logic
        return revised_sentence_pair

    def write_sentence_pair(self, writer) -> None:
        """
        Write the sentence pair to a writer.

        Args:
            writer: File writer or stream
        """
        writer.write(str(self))

    def serialize_alignment_data(self) -> str:
        """
        Serialize alignment data to string format (srcIdx-tgtIdx pairs).

        Returns:
            Space-separated string of alignment pairs
        """
        with self._lock:
            sb = []
            for src_index, tgt_indices in self._src_to_tgt_alignment_indices.items():
                for tgt_index in tgt_indices:
                    sb.append(f"{src_index}-{tgt_index}")

            return " ".join(sb)

    # Special methods

    def __str__(self) -> str:
        """
        Convert to GIZA++ A3.final format string.

        Returns:
            Three-line format with metadata, source sentence, and target with alignments
        """
        lines = []

        # Line 1: Metadata
        lines.append(self._src_to_tgt_sentence_pair_metadata or "")

        # Line 2: Source sentence
        src_sen_strings = []
        for entry in sorted(self._src_index_to_unit_map.items()):
            src_sen_strings.append(entry[1])

        lines.append(" ".join(src_sen_strings))

        # Line 3: Target sentence with alignments
        tgt_sen_strings = []
        for entry in sorted(self._tgt_index_to_unit_map.items()):
            tgt_index = entry[0]
            tgt_word = entry[1]

            src_wrd_indices = self._tgt_to_src_alignment_indices.get(tgt_index, SortedSet())

            indices_str = " ".join(str(idx) for idx in src_wrd_indices)
            tgt_sen_strings.append(f"{tgt_word} ({{ {indices_str} }})")

        lines.append(" ".join(tgt_sen_strings))

        result = "\n".join(lines) + "\n"

        # Ensure UTF-8 encoding
        return result

    def __repr__(self) -> str:
        """Developer-friendly representation."""
        return f"WordAlignedSentenceStringPair(position={self._sentence_pair_position})"

    def __eq__(self, other: object) -> bool:
        """
        Check equality based on string representation.

        Args:
            other: Object to compare with

        Returns:
            True if string representations are equal
        """
        if not isinstance(other, WordAlignedSentenceStringPair):
            return False
        return str(self) == str(other)

    def __hash__(self) -> int:
        """
        Compute hash code.

        Returns:
            Hash based on parent class and metadata
        """
        parent_hash = super().__hash__()

        hash_value = parent_hash
        hash_value = 53 * hash_value + hash(self._src_to_tgt_sentence_pair_metadata)
        hash_value = 53 * hash_value + hash(self._source_sentence)
        hash_value = 53 * hash_value + hash(self._target_sentence_with_alignments)
        hash_value = 53 * hash_value + hash(self._sentence_pair_position)
        hash_value = 53 * hash_value + hash(self._src_sentence_length)
        hash_value = 53 * hash_value + hash(self._tgt_sentence_length)
        hash_value = 53 * hash_value + hash(self._src_to_tgt_alignment_score)

        return hash_value
