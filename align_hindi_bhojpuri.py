#!/usr/bin/env python3
"""
Hindi-Bhojpuri Word Alignment Script
=====================================

This script performs bidirectional word alignment on Hindi-Bhojpuri parallel data
using awesome-align (multilingual BERT) and creates symmetrized alignments using GDFA.

Input:
  - input/Hindi/hindi-all-wa-ready-domain-file-names.concat.tok.hin
  - input/Bhojpuri/bhojpuri-all-wa-ready-domain-file-names.concat.tok.bho

Output:
  - output/hindi_bhojpuri.A3.final (Hindi → Bhojpuri alignments)
  - output/bhojpuri_hindi.A3.final (Bhojpuri → Hindi alignments)
  - output/hindi_bhojpuri.gdfa.A3.final (GDFA symmetrized)
"""

import sys
from pathlib import Path
from typing import List, Tuple, Dict
from tqdm import tqdm

# Import BhaashikPyAlign modules
from bhaashik_py_align import (
    AwesomeAlignWrapper,
    WordAlignedSentenceStringPair,
    GIZAPPA3FinalFile,
    GIZAPPUtils,
    Pair
)

def load_parallel_data(hindi_file: Path, bhojpuri_file: Path) -> List[Tuple[str, str]]:
    """
    Load parallel Hindi-Bhojpuri sentences.

    Args:
        hindi_file: Path to Hindi file
        bhojpuri_file: Path to Bhojpuri file

    Returns:
        List of (hindi_sentence, bhojpuri_sentence) tuples
    """
    print(f"Loading parallel data...")
    print(f"  Hindi: {hindi_file}")
    print(f"  Bhojpuri: {bhojpuri_file}")

    with open(hindi_file, 'r', encoding='utf-8') as f_hi:
        hindi_lines = f_hi.readlines()

    with open(bhojpuri_file, 'r', encoding='utf-8') as f_bho:
        bhojpuri_lines = f_bho.readlines()

    if len(hindi_lines) != len(bhojpuri_lines):
        raise ValueError(f"File length mismatch: Hindi={len(hindi_lines)}, Bhojpuri={len(bhojpuri_lines)}")

    # Pair sentences (strip whitespace)
    pairs = [(hi.strip(), bho.strip()) for hi, bho in zip(hindi_lines, bhojpuri_lines)]

    print(f"✅ Loaded {len(pairs)} parallel sentence pairs\n")
    return pairs


def align_corpus(
    pairs: List[Tuple[str, str]],
    aligner: AwesomeAlignWrapper,
    direction: str = "hi2bho",
    output_path: Path = None
) -> GIZAPPA3FinalFile:
    """
    Align a corpus in one direction.

    Args:
        pairs: List of (source, target) sentence pairs
        aligner: AwesomeAlignWrapper instance
        direction: "hi2bho" or "bho2hi"
        output_path: Output file path

    Returns:
        GIZAPPA3FinalFile with alignments
    """
    print(f"Aligning corpus ({direction})...")
    print(f"  Processing {len(pairs)} sentence pairs")
    print(f"  Device: {aligner.device}")
    print()

    giza_file = GIZAPPA3FinalFile(str(output_path), "UTF-8")

    # Process in batches with progress bar
    for idx, (src, tgt) in enumerate(tqdm(pairs, desc=f"Aligning {direction}"), 1):
        # Skip empty lines or metadata lines
        if not src or not tgt or src.startswith('<<') or tgt.startswith('<<'):
            continue

        try:
            # Align sentence pair
            aligned_pair = aligner.align_sentences(src, tgt, sentence_pair_position=idx)
            giza_file.add_sentence_pair(idx, aligned_pair)
        except Exception as e:
            print(f"\n⚠️  Error aligning pair {idx}: {e}")
            print(f"   Source: {src[:100]}...")
            print(f"   Target: {tgt[:100]}...")
            continue

    print(f"✅ Aligned {giza_file.count_sentence_pairs()} pairs ({direction})\n")
    return giza_file


def extract_alignments(giza_file: GIZAPPA3FinalFile) -> Dict[int, List[Tuple[int, int]]]:
    """
    Extract alignment indices from GIZA++ file.

    Args:
        giza_file: GIZAPPA3FinalFile instance

    Returns:
        Dictionary mapping sentence pair index to list of alignment tuples
    """
    alignments = {}

    # Iterate over actual sentence pairs (handles non-contiguous indices)
    all_pairs = giza_file.get_all_sentence_pairs()

    for idx, pair in all_pairs.items():
        pair_alignments = []

        for src_idx in range(pair.src_sentence_length):
            tgt_indices = pair.get_aligned_targets(src_idx)
            for tgt_idx in tgt_indices:
                pair_alignments.append((src_idx, tgt_idx))

        alignments[idx] = pair_alignments

    return alignments


def create_gdfa_symmetrized(
    pairs: List[Tuple[str, str]],
    alignments_forward: Dict[int, List[Tuple[int, int]]],
    alignments_backward: Dict[int, List[Tuple[int, int]]],
    output_path: Path
) -> GIZAPPA3FinalFile:
    """
    Create GDFA symmetrized alignments.

    Args:
        pairs: Original parallel sentence pairs
        alignments_forward: Forward alignments dictionary (Hi→Bho)
        alignments_backward: Backward alignments dictionary (Bho→Hi, reversed)
        output_path: Output file path

    Returns:
        GIZAPPA3FinalFile with symmetrized alignments
    """
    print("Creating GDFA symmetrized alignments...")

    giza_file = GIZAPPA3FinalFile(str(output_path), "UTF-8")

    for idx, (src, tgt) in enumerate(tqdm(pairs, desc="GDFA symmetrization"), 1):
        # Skip empty or metadata lines
        if not src or not tgt or src.startswith('<<') or tgt.startswith('<<'):
            continue

        # Check if alignments exist for this index
        if idx not in alignments_forward or idx not in alignments_backward:
            continue

        # Get alignments for this pair
        forward = alignments_forward[idx]
        backward = alignments_backward[idx]

        try:
            # Convert tuples to Pairs for GDFA
            forward_pairs = {Pair(s, t) for s, t in forward}
            backward_pairs = {Pair(s, t) for s, t in backward}

            # Apply GDFA
            symmetrized_pairs = GIZAPPUtils.symmetrize_alignment_indices_gdfa(forward_pairs, backward_pairs)

            # Convert Pairs back to tuples
            symmetrized = [(p.first, p.second) for p in symmetrized_pairs]

            # Create WordAlignedSentenceStringPair
            metadata = f"# Sentence pair ({idx}) source length {len(src.split())} target length {len(tgt.split())} alignment score : 1.0"

            # Build target sentence with alignments
            tgt_words = tgt.split()
            tgt_with_alignments = []

            for tgt_idx, tgt_word in enumerate(tgt_words):
                # Find all source indices aligned to this target word
                aligned_src = sorted([s for s, t in symmetrized if t == tgt_idx])

                if aligned_src:
                    indices_str = " ".join(str(s) for s in aligned_src)
                    tgt_with_alignments.append(f"{tgt_word} ({{ {indices_str} }})")
                else:
                    tgt_with_alignments.append(f"{tgt_word} ({{ }})")

            tgt_formatted = " ".join(tgt_with_alignments)

            # Create pair
            pair = WordAlignedSentenceStringPair(metadata, src, tgt_formatted)
            giza_file.add_sentence_pair(idx, pair)

        except Exception as e:
            print(f"\n⚠️  Error in GDFA for pair {idx}: {e}")
            continue

    print(f"✅ Created {giza_file.count_sentence_pairs()} GDFA symmetrized pairs\n")
    return giza_file


def main():
    """Main execution function."""

    print("=" * 80)
    print("Hindi-Bhojpuri Word Alignment with awesome-align")
    print("=" * 80)
    print()

    # Define paths
    hindi_file = Path("input/Hindi/hindi-all-wa-ready-domain-file-names.concat.tok.hin")
    bhojpuri_file = Path("input/Bhojpuri/bhojpuri-all-wa-ready-domain-file-names.concat.tok.bho")
    output_dir = Path("output")

    # Check input files exist
    if not hindi_file.exists():
        print(f"❌ Error: Hindi file not found: {hindi_file}")
        sys.exit(1)

    if not bhojpuri_file.exists():
        print(f"❌ Error: Bhojpuri file not found: {bhojpuri_file}")
        sys.exit(1)

    # Create output directory
    output_dir.mkdir(exist_ok=True)

    # Load parallel data
    pairs = load_parallel_data(hindi_file, bhojpuri_file)

    # Initialize aligner
    print("Initializing awesome-align...")
    print("(First run will download ~700MB BERT model - please be patient)\n")

    aligner = AwesomeAlignWrapper(
        model_name_or_path="bert-base-multilingual-cased",
        align_layer=8,
        extraction='softmax',
        softmax_threshold=0.001,
        device='cpu'  # Force CPU due to incompatible GPU (CUDA capability 5.0 < required 7.0)
    )

    print(f"✅ Aligner initialized on {aligner.device}\n")

    # ========================================================================
    # Step 1: Hindi → Bhojpuri alignment
    # ========================================================================
    print("=" * 80)
    print("Step 1: Hindi → Bhojpuri Alignment")
    print("=" * 80)
    print()

    output_hi2bho = output_dir / "hindi_bhojpuri.A3.final"
    giza_hi2bho = align_corpus(pairs, aligner, "hi2bho", output_hi2bho)

    # Save Hindi → Bhojpuri
    giza_hi2bho.save_file_as(str(output_hi2bho), "UTF-8")
    print(f"✅ Saved Hindi → Bhojpuri alignments to {output_hi2bho}")
    print()

    # ========================================================================
    # Step 2: Bhojpuri → Hindi alignment
    # ========================================================================
    print("=" * 80)
    print("Step 2: Bhojpuri → Hindi Alignment")
    print("=" * 80)
    print()

    # Reverse pairs for backward alignment
    pairs_reversed = [(bho, hi) for hi, bho in pairs]
    output_bho2hi = output_dir / "bhojpuri_hindi.A3.final"
    giza_bho2hi = align_corpus(pairs_reversed, aligner, "bho2hi", output_bho2hi)

    # Save Bhojpuri → Hindi
    giza_bho2hi.save_file_as(str(output_bho2hi), "UTF-8")
    print(f"✅ Saved Bhojpuri → Hindi alignments to {output_bho2hi}")
    print()

    # ========================================================================
    # Step 3: GDFA Symmetrization
    # ========================================================================
    print("=" * 80)
    print("Step 3: GDFA Symmetrization")
    print("=" * 80)
    print()

    # Extract alignments
    alignments_hi2bho = extract_alignments(giza_hi2bho)
    alignments_bho2hi_raw = extract_alignments(giza_bho2hi)

    # Reverse backward alignments (swap src/tgt indices)
    alignments_bho2hi = {
        idx: [(tgt, src) for src, tgt in pair_alignments]
        for idx, pair_alignments in alignments_bho2hi_raw.items()
    }

    # Create GDFA symmetrized file
    output_gdfa = output_dir / "hindi_bhojpuri.gdfa.A3.final"
    giza_gdfa = create_gdfa_symmetrized(pairs, alignments_hi2bho, alignments_bho2hi, output_gdfa)

    # Save GDFA
    giza_gdfa.save_file_as(str(output_gdfa), "UTF-8")
    print(f"✅ Saved GDFA symmetrized alignments to {output_gdfa}")
    print()

    # ========================================================================
    # Summary
    # ========================================================================
    print("=" * 80)
    print("✅ ALIGNMENT COMPLETE!")
    print("=" * 80)
    print()
    print("Output files created:")
    print(f"  1. {output_hi2bho} ({giza_hi2bho.count_sentence_pairs()} pairs)")
    print(f"  2. {output_bho2hi} ({giza_bho2hi.count_sentence_pairs()} pairs)")
    print(f"  3. {output_gdfa} ({giza_gdfa.count_sentence_pairs()} pairs)")
    print()
    print("Next steps:")
    print("  - Review alignment quality")
    print("  - Use manual correction if needed")
    print("  - Integrate into your NLP pipeline")
    print()
    print("=" * 80)


if __name__ == "__main__":
    main()
