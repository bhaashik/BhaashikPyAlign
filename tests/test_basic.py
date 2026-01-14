"""
Basic tests for BhaashikPyAlign.

Tests the core functionality of the alignment API.
"""

import pytest
from pathlib import Path

from bhaashik_py_align import (
    AlignmentBlock,
    WordAlignedSentenceStringPair,
    SentencePairFactory,
    Pair,
    GIZAPPUtils,
    FileUtils,
    FastAlignWrapper,
)

# Use the old API from align_pipeline (handles tokenization internally)
from bhaashik_py_align.align.word.align_pipeline import (
    WordAlignmentModel,
    WordAligner,
    FileWordAligner,
    DirectoryWordAligner,
)
from bhaashik_py_align.align.word.tokenizer import WordTokenizer, TokenizerChoice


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


class TestAlignmentBlock:
    """Test AlignmentBlock inherits core alignment behavior."""

    def test_alignment_block_basic_alignment(self):
        """AlignmentBlock should reuse add/get alignment operations."""
        block = AlignmentBlock()
        block.add_alignment(0, 1)

        assert block.has_alignment(0, 1)
        assert 1 in block.get_aligned_targets(0)


class TestWordAlignerTokenization:
    """Ensure WordAligner integrates the tokenizer."""

    def test_custom_tokenizer_used(self):
        """Custom tokenizer should receive lang codes and feed tokenized text to backend."""

        def custom_tok(text, lang):
            # Split on underscores to prove tokenization happened and append lang code
            return text.split("_") + ([lang] if lang else [])

        seen = []

        class _DummyAligner:
            def __init__(self, sink):
                self.sink = sink

            def align_sentences(self, src_sentence, tgt_sentence, sentence_pair_position=1):
                self.sink.append((src_sentence, tgt_sentence, sentence_pair_position))
                src_tokens = src_sentence.split()
                tgt_tokens = tgt_sentence.split()
                metadata = (
                    f"# Sentence pair ({sentence_pair_position}) source length {len(src_tokens)} "
                    f"target length {len(tgt_tokens)} alignment score : 1.0"
                )
                tgt_line = " ".join(f"{tok} ({{ }})" for tok in tgt_tokens)
                return WordAlignedSentenceStringPair(metadata, " ".join(src_tokens), tgt_line)

        aligner = WordAligner(
            model=WordAlignmentModel.FAST_ALIGN,
            tokenizer=WordTokenizer(custom_tokenizer=custom_tok),
            src_lang_code="src",
            tgt_lang_code="tgt",
        )
        aligner._aligner = _DummyAligner(seen)

        pair = aligner.align_sentences("a_b", "x_y")

        assert seen == [("a b src", "x y tgt", 1)]
        assert pair.get_source_unit(0) == "a"
        assert pair.get_target_unit(1) == "x"
        assert pair.get_target_unit(3) == "tgt"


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


class TestFileUtils:
    """Test FileUtils helper functions."""

    def test_read_and_extract_lines(self, tmp_path):
        """Ensure blocks are extracted based on markers."""
        src = tmp_path / "input.txt"
        src.write_text(
            "<<<file1>>>\nline1\nline2\n<<<file2>>>\nline3\n", encoding="utf-8"
        )

        result = FileUtils.read_and_extract_lines(
            src, "utf-8", "<<<", ">>>"
        )

        result_dict = dict(result.items())
        assert len(result_dict) == 2
        assert any(Path(path).name == "<<<file1>>>" for path in result_dict)
        assert result_dict[next(iter(result_dict))]  # contains lines

    def test_write_files_paths_lines_map_to_file(self, tmp_path):
        """Concatenation and path→line mapping should be produced."""
        lines_map = FileUtils.join_files_and_map_names_to_line_num(
            source_dir_path=str(tmp_path),
            encoding="utf-8",
            destination_file_path=None,
            file_extension_string=None,
            beginning_file_name_marker="<<<",
            ending_file_name_marker=">>>",
            from_name_suffix=None,
            to_file_name_suffix=None,
        )

        # Manually populate map
        lines_map.put(str(tmp_path / "a.txt"), ["a1", "a2"])
        lines_map.put(str(tmp_path / "b.txt"), ["b1"])

        concat_path = tmp_path / "concat.txt"
        map_path = tmp_path / "map.txt"

        FileUtils.write_files_paths_lines_map_to_file(
            lines_map, "utf-8", str(concat_path), str(map_path)
        )

        assert concat_path.read_text(encoding="utf-8").splitlines() == ["a1", "a2", "b1"]
        map_lines = map_path.read_text(encoding="utf-8").splitlines()
        assert map_lines[0].endswith("<<::==::>>\t1")
        assert map_lines[1].endswith("<<::==::>>\t3")


class TestFastAlignWrapper:
    """Test FastAlignWrapper using a stubbed executable."""

    def test_fast_align_stub(self, tmp_path):
        """Stub fast_align output and ensure parsing succeeds."""
        stub = tmp_path / "fast_align_stub.py"
        stub.write_text(
            "\n".join(
                [
                    "#!/usr/bin/env python3",
                    "import sys",
                    "import argparse",
                    "",
                    "# Parse arguments (mimics fast_align -i flag)",
                    "parser = argparse.ArgumentParser()",
                    "parser.add_argument('-i', required=True, help='Input file')",
                    "parser.add_argument('-v', action='store_true')",
                    "parser.add_argument('-d', action='store_true')",
                    "parser.add_argument('-o', action='store_true')",
                    "args, _ = parser.parse_known_args()",
                    "",
                    "# Read from input file",
                    "with open(args.i, 'r', encoding='utf-8') as f:",
                    "    for line in f:",
                    "        src, tgt = [part.strip() for part in line.split('|||')[:2]]",
                    "        # Echo diagonal alignments",
                    "        src_len = len(src.split())",
                    "        tgt_len = len(tgt.split())",
                    "        aligns = ' '.join(f\"{i}-{i}\" for i in range(min(src_len, tgt_len)))",
                    "        # Output just the alignments (like real fast_align)",
                    "        print(aligns)",
                ]
            ),
            encoding="utf-8",
        )
        stub.chmod(0o755)

        wrapper = FastAlignWrapper(binary_path=str(stub))
        pair = wrapper.align_sentences("a b", "x y")

        # WordAlignedSentenceStringPair uses 1-based target indices
        assert pair.get_aligned_targets(0) == {1}
        assert pair.get_aligned_targets(1) == {2}


def test_import():
    """Test that all main classes can be imported."""
    from bhaashik_py_align import (
        AlignmentDataStructure,
        AlignmentBlock,
        WordAlignedSentenceStringPair,
        GIZAPPA3FinalFile,
        Pair,
        GIZAPPUtils,
        FastAlignWrapper,
        FileUtils,
        WordAlignmentModel,
        WordAligner,
        FileWordAligner,
        DirectoryWordAligner,
    )

    assert AlignmentDataStructure is not None
    assert AlignmentBlock is not None
    assert WordAlignedSentenceStringPair is not None
    assert GIZAPPA3FinalFile is not None
    assert Pair is not None
    assert GIZAPPUtils is not None
    assert FastAlignWrapper is not None
    assert FileUtils is not None
    assert WordAlignmentModel is not None
    assert WordAligner is not None
    assert FileWordAligner is not None
    assert DirectoryWordAligner is not None


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
