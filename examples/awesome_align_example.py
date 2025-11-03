"""
Example: Using awesome-align for automatic word alignment

This example demonstrates how to use the AwesomeAlignWrapper to automatically
generate word alignments using neural models based on multilingual BERT.
"""

from bhaashik_py_align import AwesomeAlignWrapper

def main():
    print("=" * 60)
    print("AwesomeAlign Integration Example")
    print("=" * 60)
    print()

    # Initialize the aligner
    # This will download the multilingual BERT model on first use
    print("Loading awesome-align model...")
    print("(First run will download ~700MB multilingual BERT model)")
    print()

    aligner = AwesomeAlignWrapper(
        model_name_or_path="bert-base-multilingual-cased",
        align_layer=8,
        extraction='softmax',
        softmax_threshold=0.001
    )

    print(f"Model loaded on device: {aligner.device}")
    print()

    # Example 1: English-French alignment
    print("Example 1: English → French")
    print("-" * 60)
    src_en = "the cat sat on the mat"
    tgt_fr = "le chat assis sur le tapis"

    print(f"Source (EN): {src_en}")
    print(f"Target (FR): {tgt_fr}")
    print()

    # Get aligned sentence pair
    pair_en_fr = aligner.align_sentences(src_en, tgt_fr, sentence_pair_position=1)

    print("Alignments:")
    for src_idx in range(pair_en_fr.src_sentence_length):
        src_word = pair_en_fr.get_source_unit(src_idx)
        aligned_tgt_indices = pair_en_fr.get_aligned_targets(src_idx)
        aligned_tgt_words = [pair_en_fr.get_target_unit(idx) for idx in aligned_tgt_indices]
        print(f"  '{src_word}' → {aligned_tgt_words}")
    print()

    # Example 2: Hindi-Bhojpuri alignment (Indic languages)
    print("Example 2: Hindi → Bhojpuri (Indic)")
    print("-" * 60)
    src_hi = "मैं घर जाता हूं"
    tgt_bho = "हम घर जाईं"

    print(f"Source (HI): {src_hi}")
    print(f"Target (BHO): {tgt_bho}")
    print()

    pair_hi_bho = aligner.align_sentences(src_hi, tgt_bho, sentence_pair_position=2)

    print("Alignments:")
    for src_idx in range(pair_hi_bho.src_sentence_length):
        src_word = pair_hi_bho.get_source_unit(src_idx)
        aligned_tgt_indices = pair_hi_bho.get_aligned_targets(src_idx)
        aligned_tgt_words = [pair_hi_bho.get_target_unit(idx) for idx in aligned_tgt_indices]
        print(f"  '{src_word}' → {aligned_tgt_words}")
    print()

    # Example 3: Get raw alignments (just indices)
    print("Example 3: Raw alignment indices")
    print("-" * 60)
    src = "I love programming"
    tgt = "j'aime programmer"

    print(f"Source: {src}")
    print(f"Target: {tgt}")
    print()

    raw_alignments = aligner.align_sentences_raw(src, tgt)
    print(f"Raw alignments (src_idx, tgt_idx): {raw_alignments}")
    print()

    # Example 4: Serialize aligned pair to GIZA++ format
    print("Example 4: GIZA++ format output")
    print("-" * 60)
    print("GIZA++ A3.final format:")
    print(pair_en_fr)
    print()

    # Example 5: Manual alignment correction
    print("Example 5: Correcting automatic alignments")
    print("-" * 60)
    src = "the quick brown fox"
    tgt = "le rapide renard brun"

    print(f"Source: {src}")
    print(f"Target: {tgt}")
    print()

    pair = aligner.align_sentences(src, tgt)

    print("Original automatic alignments:")
    for src_idx in range(pair.src_sentence_length):
        src_word = pair.get_source_unit(src_idx)
        aligned_tgt_indices = pair.get_aligned_targets(src_idx)
        aligned_tgt_words = [pair.get_target_unit(idx) for idx in aligned_tgt_indices]
        print(f"  '{src_word}' → {aligned_tgt_words}")
    print()

    # Correct alignments manually
    # Suppose we want to ensure "quick" aligns to "rapide" (indices 1-1)
    if 1 not in pair.get_aligned_targets(1):
        pair.add_alignment(1, 1)
        print("Added manual alignment: 'quick' (1) → 'rapide' (1)")

    # Remove incorrect alignment if exists
    if 2 in pair.get_aligned_targets(1):
        pair.remove_alignment(1, 2)
        print("Removed incorrect alignment: 'quick' (1) ×→ 'renard' (2)")
    print()

    print("Corrected alignments:")
    for src_idx in range(pair.src_sentence_length):
        src_word = pair.get_source_unit(src_idx)
        aligned_tgt_indices = pair.get_aligned_targets(src_idx)
        aligned_tgt_words = [pair.get_target_unit(idx) for idx in aligned_tgt_indices]
        print(f"  '{src_word}' → {aligned_tgt_words}")
    print()

    print("=" * 60)
    print("✅ All examples completed successfully!")
    print("=" * 60)


if __name__ == "__main__":
    main()
