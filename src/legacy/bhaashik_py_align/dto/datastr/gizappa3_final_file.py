"""
Container for GIZA++ A3.final format files.

Ported from Java BhaashikAlignmentAPI.
"""

import re
import logging
from pathlib import Path
from typing import Optional, Dict, TextIO

from .concurrent_linked_hash_map import ConcurrentLinkedHashMap
from .word_aligned_sentence_string_pair import WordAlignedSentenceStringPair
from .sentence_pair_factory import SentencePairFactory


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
