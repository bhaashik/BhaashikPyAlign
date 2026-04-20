#!/usr/bin/env python3
"""
Test script to run only GDFA symmetrization using existing alignment files.
"""

import sys
from pathlib import Path
from typing import List, Tuple, Dict
try:
    from tqdm import tqdm
except ImportError:  # pragma: no cover - exercised only in minimal envs
    def tqdm(iterable, **_kwargs):
        return iterable

from bhaashik.align import (
    GIZAPPA3FinalFile,
    GIZAPPUtils,
    WordAlignedSentenceStringPair,
    Pair
)


def load_parallel_data(hindi_file: Path, bhojpuri_file: Path) -> List[Tuple[str, str]]:
    """Load parallel Hindi-Bhojpuri sentences."""
    print(f"Loading parallel data...")

    with open(hindi_file, 'r', encoding='utf-8') as f_hi:
        hindi_lines = f_hi.readlines()

    with open(bhojpuri_file, 'r', encoding='utf-8') as f_bho:
        bhojpuri_lines = f_bho.readlines()

    pairs = [(hi.strip(), bho.strip()) for hi, bho in zip(hindi_lines, bhojpuri_lines)]
    print(f"✅ Loaded {len(pairs)} parallel sentence pairs\n")
    return pairs


def extract_alignments(giza_file: GIZAPPA3FinalFile) -> Dict[int, List[Tuple[int, int]]]:
    """Extract alignment indices from GIZA++ file."""
    alignments = {}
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
    """Create GDFA symmetrized alignments."""
    print("Creating GDFA symmetrized alignments...")

    giza_file = GIZAPPA3FinalFile(str(output_path), "UTF-8")

    for idx, (src, tgt) in enumerate(tqdm(pairs, desc="GDFA symmetrization"), 1):
        if not src or not tgt or src.startswith('<<') or tgt.startswith('<<'):
            continue

        if idx not in alignments_forward or idx not in alignments_backward:
            continue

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

            metadata = f"# Sentence pair ({idx}) source length {len(src.split())} target length {len(tgt.split())} alignment score : 1.0"

            tgt_words = tgt.split()
            tgt_with_alignments = []

            for tgt_idx, tgt_word in enumerate(tgt_words):
                aligned_src = sorted([s for s, t in symmetrized if t == tgt_idx])
                if aligned_src:
                    indices_str = " ".join(str(s) for s in aligned_src)
                    tgt_with_alignments.append(f"{tgt_word} ({{ {indices_str} }})")
                else:
                    tgt_with_alignments.append(f"{tgt_word} ({{ }})")

            tgt_formatted = " ".join(tgt_with_alignments)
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
    print("GDFA Symmetrization Test (using existing alignment files)")
    print("=" * 80)
    print()

    # Define paths
    hindi_file = Path("input/Hindi/hindi-all-wa-ready-domain-file-names.concat.tok.hin")
    bhojpuri_file = Path("input/Bhojpuri/bhojpuri-all-wa-ready-domain-file-names.concat.tok.bho")
    output_dir = Path("output")

    # Load parallel data
    pairs = load_parallel_data(hindi_file, bhojpuri_file)

    # Load existing alignment files
    print("Loading existing alignment files...")
    giza_hi2bho = GIZAPPA3FinalFile("output/hindi_bhojpuri.A3.final", "UTF-8")
    giza_hi2bho.read_file()
    print(f"✅ Loaded Hindi→Bhojpuri: {giza_hi2bho.count_sentence_pairs()} pairs")

    giza_bho2hi = GIZAPPA3FinalFile("output/bhojpuri_hindi.A3.final", "UTF-8")
    giza_bho2hi.read_file()
    print(f"✅ Loaded Bhojpuri→Hindi: {giza_bho2hi.count_sentence_pairs()} pairs\n")

    # Extract alignments
    print("Extracting alignments...")
    alignments_hi2bho = extract_alignments(giza_hi2bho)
    alignments_bho2hi_raw = extract_alignments(giza_bho2hi)

    # Reverse backward alignments
    alignments_bho2hi = {
        idx: [(tgt, src) for src, tgt in pair_alignments]
        for idx, pair_alignments in alignments_bho2hi_raw.items()
    }
    print(f"✅ Extracted {len(alignments_hi2bho)} forward and {len(alignments_bho2hi)} backward alignments\n")

    # Create GDFA symmetrized file
    output_gdfa = output_dir / "hindi_bhojpuri.gdfa.A3.final"
    giza_gdfa = create_gdfa_symmetrized(pairs, alignments_hi2bho, alignments_bho2hi, output_gdfa)

    # Save GDFA
    giza_gdfa.save_file_as(str(output_gdfa), "UTF-8")
    print(f"✅ Saved GDFA symmetrized alignments to {output_gdfa}\n")

    print("=" * 80)
    print("✅ GDFA SYMMETRIZATION COMPLETE!")
    print("=" * 80)


if __name__ == "__main__":
    main()
