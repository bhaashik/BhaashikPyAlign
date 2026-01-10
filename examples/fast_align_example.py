"""
Examples for using FastAlignWrapper with a compiled fast_align binary.

Prerequisite:
    - Build fast_align from https://github.com/clab/fast_align
    - Ensure the compiled 'fast_align' binary is on your PATH or provide the binary path.
"""

import os
from pathlib import Path

from bhaashik_py_align import FastAlignWrapper


def main():
    # Use env var FAST_ALIGN_BIN if set, otherwise default to 'fast_align' on PATH.
    binary_path = os.getenv("FAST_ALIGN_BIN", "fast_align")

    aligner = FastAlignWrapper(binary_path=binary_path)

    # Example 1: English-French
    pair = aligner.align_sentences("the cat sat", "le chat assis")
    print("EN-FR alignments (targets for each source index):")
    for src_idx in range(pair.src_sentence_length):
        print(src_idx, "->", pair.get_aligned_targets(src_idx))

    # Example 2: Hindi-Bhojpuri
    pair_hi = aligner.align_sentences("मैं घर जाता हूं", "हम घर जाईं")
    print("\nHI-BHO alignments:")
    for src_idx in range(pair_hi.src_sentence_length):
        print(src_idx, "->", pair_hi.get_aligned_targets(src_idx))

    # Example 3: Raw indices
    raw = aligner.align_sentences_raw("a b c", "x y z")
    print("\nRaw indices:", raw)


if __name__ == "__main__":
    main()
