"""
Basic tests for BhaashikPyAlign.

Tests the core functionality of the alignment API.
"""

import pytest

from bhaashik_py_align import (
    WordAlignedSentenceStringPair,
    SentencePairFactory,
    Pair,
    GIZAPPUtils,
)


class TestWordAlignedSentenceStringPair:
    """Test WordAlignedSentenceStringPair functionality."""

    def test_parse_giza_triplet(self):
        """Test parsing of GIZA++ A3.final format triplet."""
        metadata = "# Sentence pair (1) source length 5 target length 6 alignment score : 1.23e-10"
        src_sentence = "the cat sat on mat"
        tgt_sentence = "le ({ 1 }) chat ({ 2 }) assis ({ 3 }) sur ({ 4 }) le ({ 5 }) tapis ({ 5 })"

        pair = WordAlignedSentenceStringPair(metadata, src_sentence, tgt_sentence)

        # Check metadata was parsed
        assert pair.sentence_pair_position == 1
        assert pair.src_sentence_length == 5
        assert pair.tgt_sentence_length == 6
        assert abs(pair.src_to_tgt_alignment_score - 1.23e-10) < 1e-15

        # Check source words were stored
        assert pair.get_source_unit(0) == "the"
        assert pair.get_source_unit(1) == "cat"
        assert pair.get_source_unit(2) == "sat"

    def test_factory_creation(self):
        """Test factory pattern for creating sentence pairs."""
        metadata = "# Sentence pair (1) source length 3 target length 3 alignment score : 1.0"
        src_sentence = "a b c"
        tgt_sentence = "x ({ 0 }) y ({ 1 }) z ({ 2 })"

        pair = SentencePairFactory.create_word_aligned_sentence_string_pair(
            metadata, src_sentence, tgt_sentence
        )

        assert pair is not None
        assert pair.sentence_pair_position == 1

    def test_add_alignment(self):
        """Test adding alignments manually."""
        metadata = "# Sentence pair (1) source length 2 target length 2 alignment score : 1.0"
        src_sentence = "a b"
        tgt_sentence = "x ({ }) y ({ })"

        pair = WordAlignedSentenceStringPair(metadata, src_sentence, tgt_sentence)

        # Add alignments
        pair.add_alignment(0, 1)
        pair.add_alignment(1, 2)

        # Check alignments
        aligned_targets = pair.get_aligned_targets(0)
        assert 1 in aligned_targets

        aligned_targets = pair.get_aligned_targets(1)
        assert 2 in aligned_targets

    def test_remove_alignment(self):
        """Test removing alignments."""
        metadata = "# Sentence pair (1) source length 2 target length 2 alignment score : 1.0"
        src_sentence = "a b"
        tgt_sentence = "x ({ 0 }) y ({ 1 })"

        pair = WordAlignedSentenceStringPair(metadata, src_sentence, tgt_sentence)

        # Remove alignment
        pair.remove_alignment(0, 1)

        # Check alignment was removed
        aligned_targets = pair.get_aligned_targets(0)
        assert 1 not in aligned_targets

    def test_to_string_format(self):
        """Test serialization back to GIZA++ format."""
        metadata = "# Sentence pair (1) source length 2 target length 2 alignment score : 1.0"
        src_sentence = "a b"
        tgt_sentence = "x ({ 0 }) y ({ 1 })"

        pair = WordAlignedSentenceStringPair(metadata, src_sentence, tgt_sentence)

        output = str(pair)

        # Check output contains all three lines
        lines = output.strip().split('\n')
        assert len(lines) == 3
        assert lines[0].startswith("# Sentence pair")
        assert "a b" in lines[1]


class TestPair:
    """Test Pair data structure."""

    def test_pair_creation(self):
        """Test creating a Pair."""
        pair = Pair(1, "test")

        assert pair.first == 1
        assert pair.second == "test"

    def test_pair_equality(self):
        """Test Pair equality."""
        pair1 = Pair(1, 2)
        pair2 = Pair(1, 2)
        pair3 = Pair(2, 1)

        assert pair1 == pair2
        assert pair1 != pair3

    def test_pair_hash(self):
        """Test Pair hashing."""
        pair1 = Pair(1, 2)
        pair2 = Pair(1, 2)

        assert hash(pair1) == hash(pair2)


class TestGIZAPPUtils:
    """Test GIZAPPUtils symmetrization utilities."""

    def test_reverse_indices(self):
        """Test reversing alignment indices."""
        indices = {Pair(0, 1), Pair(1, 2), Pair(2, 3)}

        reversed_indices = GIZAPPUtils.reverse_indices(indices)

        expected = {Pair(1, 0), Pair(2, 1), Pair(3, 2)}
        assert reversed_indices == expected

    def test_gdfa_intersection(self):
        """Test GDFA starts with intersection."""
        src_to_tgt = {Pair(0, 1), Pair(1, 2), Pair(2, 3)}
        tgt_to_src = {Pair(1, 0), Pair(2, 1), Pair(3, 2)}

        result = GIZAPPUtils.symmetrize_alignment_indices_gdfa(
            src_to_tgt, tgt_to_src
        )

        # Should contain at least the intersection
        assert Pair(0, 1) in result
        assert Pair(1, 2) in result
        assert Pair(2, 3) in result


def test_import():
    """Test that all main classes can be imported."""
    from bhaashik_py_align import (
        AlignmentDataStructure,
        WordAlignedSentenceStringPair,
        GIZAPPA3FinalFile,
        Pair,
        GIZAPPUtils,
    )

    assert AlignmentDataStructure is not None
    assert WordAlignedSentenceStringPair is not None
    assert GIZAPPA3FinalFile is not None
    assert Pair is not None
    assert GIZAPPUtils is not None


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
