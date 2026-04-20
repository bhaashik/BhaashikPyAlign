"""
Factory for creating sentence pair instances.

Ported from Java BhaashikAlignmentAPI.
"""

from .word_aligned_sentence_string_pair import WordAlignedSentenceStringPair


class SentencePairFactory:
    """
    Factory class for creating word-aligned sentence string pairs.

    Provides a convenient static method for creating instances.
    """

    def __init__(self):
        """Initialize the factory."""
        pass

    @staticmethod
    def create_word_aligned_sentence_string_pair(
        metadata: str,
        src_sentence: str,
        tgt_sentence_with_alignments: str
    ) -> WordAlignedSentenceStringPair:
        """
        Create a new WordAlignedSentenceStringPair instance.

        Args:
            metadata: Metadata line from GIZA++ format
            src_sentence: Source sentence string
            tgt_sentence_with_alignments: Target sentence with alignment indices

        Returns:
            New WordAlignedSentenceStringPair instance
        """
        return WordAlignedSentenceStringPair(
            metadata,
            src_sentence,
            tgt_sentence_with_alignments
        )
