"""
Basic usage examples for BhaashikPyAlign.

Demonstrates how to use the alignment API for parsing and manipulating
word-aligned sentence pairs in GIZA++ format.
"""

import sys
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from bhaashik_py_align import (
    WordAlignedSentenceStringPair,
    SentencePairFactory,
    GIZAPPA3FinalFile,
    GIZAPPUtils,
)


def example_1_parse_sentence_pair():
    """Example 1: Parse a single GIZA++ sentence pair."""
    print("=" * 60)
    print("Example 1: Parse a GIZA++ Sentence Pair")
    print("=" * 60)

    # GIZA++ A3.final format triplet
    metadata = "# Sentence pair (1) source length 5 target length 6 alignment score : 1.23e-10"
    src_sentence = "the cat sat on mat"
    tgt_sentence = "le ({ 1 }) chat ({ 2 }) assis ({ 3 }) sur ({ 4 }) le ({ 5 }) tapis ({ 5 })"

    # Parse the sentence pair
    pair = WordAlignedSentenceStringPair(metadata, src_sentence, tgt_sentence)

    print(f"Sentence pair position: {pair.sentence_pair_position}")
    print(f"Source sentence length: {pair.src_sentence_length}")
    print(f"Target sentence length: {pair.tgt_sentence_length}")
    print(f"Alignment score: {pair.src_to_tgt_alignment_score}")

    # Access source words
    print("\nSource words:")
    for i in range(pair.src_sentence_length):
        word = pair.get_source_unit(i)
        print(f"  [{i}] {word}")

    # Access alignments
    print("\nAlignments:")
    for i in range(pair.src_sentence_length):
        aligned_targets = pair.get_aligned_targets(i)
        if aligned_targets:
            print(f"  Source[{i}] -> Targets: {list(aligned_targets)}")

    print()


def example_2_manipulate_alignments():
    """Example 2: Manually add and remove alignments."""
    print("=" * 60)
    print("Example 2: Manipulate Alignments")
    print("=" * 60)

    metadata = "# Sentence pair (1) source length 3 target length 3 alignment score : 1.0"
    src_sentence = "a b c"
    tgt_sentence = "x ({ }) y ({ }) z ({ })"

    pair = WordAlignedSentenceStringPair(metadata, src_sentence, tgt_sentence)

    print("Initial state (no alignments):")
    print(pair)

    # Add alignments
    pair.add_alignment(0, 1)  # a -> x
    pair.add_alignment(1, 2)  # b -> y
    pair.add_alignment(2, 3)  # c -> z

    print("\nAfter adding alignments:")
    print(pair)

    # Remove an alignment
    pair.remove_alignment(1, 2)

    print("\nAfter removing alignment (1, 2):")
    print(pair)


def example_3_factory_pattern():
    """Example 3: Use factory to create sentence pairs."""
    print("=" * 60)
    print("Example 3: Factory Pattern")
    print("=" * 60)

    metadata = "# Sentence pair (5) source length 4 target length 4 alignment score : 2.5e-8"
    src_sentence = "hello world from python"
    tgt_sentence = "bonjour ({ 0 }) monde ({ 1 }) de ({ 2 }) python ({ 3 })"

    # Create using factory
    pair = SentencePairFactory.create_word_aligned_sentence_string_pair(
        metadata, src_sentence, tgt_sentence
    )

    print("Created sentence pair using factory:")
    print(f"  Position: {pair.sentence_pair_position}")
    print(f"  Source: {pair.get_src_sentence()}")

    alignment_indices = pair.get_aligned_indices_for_sentence_pair()
    print(f"\n  Total alignments: {len(alignment_indices)}")

    print()


def example_4_hindi_bhojpuri():
    """Example 4: Hindi-Bhojpuri alignment (Indic languages with UTF-8)."""
    print("=" * 60)
    print("Example 4: Hindi-Bhojpuri Alignment (UTF-8)")
    print("=" * 60)

    # Hindi-Bhojpuri example with Devanagari script
    metadata = "# Sentence pair (1) source length 3 target length 3 alignment score : 1.0"
    src_sentence = "मैं घर जाता"
    tgt_sentence = "हम ({ 0 }) घर ({ 1 }) जाईं ({ 2 })"

    pair = WordAlignedSentenceStringPair(metadata, src_sentence, tgt_sentence)

    print("Hindi to Bhojpuri alignment:")
    print(f"  Source (Hindi): {src_sentence}")
    print(f"  Target (Bhojpuri): {tgt_sentence.split('({')[0].strip()}")

    print("\nWord alignments:")
    for i in range(3):
        src_word = pair.get_source_unit(i)
        aligned_targets = pair.get_aligned_targets(i)
        if aligned_targets:
            tgt_indices = list(aligned_targets)
            tgt_words = [pair.get_target_unit(idx) for idx in tgt_indices]
            print(f"  '{src_word}' -> {tgt_words}")

    print()


def example_5_serialization():
    """Example 5: Serialize back to GIZA++ format."""
    print("=" * 60)
    print("Example 5: Serialization to GIZA++ Format")
    print("=" * 60)

    metadata = "# Sentence pair (1) source length 2 target length 2 alignment score : 1.0"
    src_sentence = "hello world"
    tgt_sentence = "bonjour ({ 0 }) monde ({ 1 })"

    pair = WordAlignedSentenceStringPair(metadata, src_sentence, tgt_sentence)

    print("Original GIZA++ format:")
    print(pair)

    # Modify alignments
    pair.add_alignment(0, 2)  # Add an extra alignment

    print("Modified GIZA++ format (added alignment 0->2):")
    print(pair)


def main():
    """Run all examples."""
    print("\n")
    print("*" * 60)
    print("BhaashikPyAlign - Usage Examples")
    print("*" * 60)
    print()

    example_1_parse_sentence_pair()
    example_2_manipulate_alignments()
    example_3_factory_pattern()
    example_4_hindi_bhojpuri()
    example_5_serialization()

    print("=" * 60)
    print("All examples completed!")
    print("=" * 60)


if __name__ == "__main__":
    main()
