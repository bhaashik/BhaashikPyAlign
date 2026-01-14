"""
Alignment Scoring Demo

This example demonstrates sentence-level alignment scoring based on sub-word
alignment probabilities, similar to GIZA++ alignment scores.

Features demonstrated:
- Automatic scoring with WordAligner
- Different scoring methods
- Direct use of AlignmentScorer
- Extracting alignment probabilities
- Comparing forward and backward alignments
"""

from bhaashik_py_align import (
    WordAligner,
    WordAlignmentModel,
    AlignmentScorer,
    GIZAPPAlignmentScorer,
    AwesomeAlignWrapper
)
import logging

# Configure logging
logging.basicConfig(level=logging.WARNING)


def demo_automatic_scoring():
    """Demonstrate automatic scoring with WordAligner."""
    print("=" * 80)
    print("Demo 1: Automatic Alignment Scoring")
    print("=" * 80)
    print()

    # Create aligner with default scoring (normalized product)
    aligner = WordAligner(
        model=WordAlignmentModel.AWESOME_ALIGN,
        awesome_model='bert-base-multilingual-cased',
        device='cpu'
    )

    # Test sentence pairs
    sentence_pairs = [
        ("the cat sat on the mat", "le chat était assis sur le tapis"),
        ("hello world", "bonjour le monde"),
        ("I love programming", "j'adore la programmation"),
    ]

    for src, tgt in sentence_pairs:
        print(f"Source: {src}")
        print(f"Target: {tgt}")

        fwd, bwd, sym = aligner.align_bidirectional(src, tgt)

        # Extract score from metadata
        metadata = fwd.get_metadata()
        print(f"Alignment metadata: {metadata}")
        print(f"Forward alignment:")
        print(fwd)
        print()


def demo_scoring_methods():
    """Compare different scoring methods."""
    print("=" * 80)
    print("Demo 2: Comparing Scoring Methods")
    print("=" * 80)
    print()

    # Manual alignments with probabilities (simulating awesome-align output)
    alignments = [
        (0, 0, 0.95),  # the -> le
        (1, 1, 0.87),  # cat -> chat
        (2, 2, 0.91),  # sat -> assis
    ]

    print(f"Test alignments: {alignments}")
    print(f"Source length: 3, Target length: 3")
    print()

    # Test all scoring methods
    methods = ['normalized_product', 'geometric_mean', 'average', 'log_prob']

    print(f"{'Method':<25s} {'Score':<15s} {'Description'}")
    print("-" * 80)

    for method in methods:
        scorer = AlignmentScorer(method=method)
        score = scorer.score_alignments(alignments, src_len=3, tgt_len=3)

        descriptions = {
            'normalized_product': 'GIZA++-style (default)',
            'geometric_mean': 'Geometric mean of probs',
            'average': 'Arithmetic mean',
            'log_prob': 'Sum of log probs'
        }

        print(f"{method:<25s} {score:<15.6f} {descriptions[method]}")

    print()


def demo_extract_probabilities():
    """Demonstrate extracting alignment probabilities."""
    print("=" * 80)
    print("Demo 3: Extracting Alignment Probabilities")
    print("=" * 80)
    print()

    # Create aligner
    aligner = AwesomeAlignWrapper(
        model_name_or_path='bert-base-multilingual-cased',
        device='cpu'
    )

    src = "the cat"
    tgt = "le chat"

    print(f"Source: {src}")
    print(f"Target: {tgt}")
    print()

    # Get alignments with probabilities
    alignments, src_len, tgt_len = aligner.get_alignment_probabilities(src, tgt)

    print("Alignments with probabilities:")
    print(f"{'Source':<10s} {'Target':<10s} {'Probability':<15s}")
    print("-" * 35)

    src_words = src.split()
    tgt_words = tgt.split()

    for src_idx, tgt_idx, prob in alignments:
        src_word = src_words[src_idx] if src_idx < len(src_words) else "?"
        tgt_word = tgt_words[tgt_idx] if tgt_idx < len(tgt_words) else "?"
        print(f"{src_word:<10s} {tgt_word:<10s} {prob:<15.6f}")

    # Compute score
    scorer = AlignmentScorer()
    score = scorer.score_alignments(alignments, src_len, tgt_len)
    print()
    print(f"Overall alignment score: {score:.6f}")
    print()


def demo_compare_alignments():
    """Compare forward and backward alignments."""
    print("=" * 80)
    print("Demo 4: Comparing Forward and Backward Alignments")
    print("=" * 80)
    print()

    aligner = AwesomeAlignWrapper(device='cpu')

    src = "the cat sat"
    tgt = "le chat assis"

    print(f"Source: {src}")
    print(f"Target: {tgt}")
    print()

    # Get forward and backward alignments
    fwd_alignments, src_len, tgt_len = aligner.get_alignment_probabilities(src, tgt)
    bwd_alignments, _, _ = aligner.get_alignment_probabilities(tgt, src)

    # Compare
    scorer = AlignmentScorer()
    comparison = scorer.compare_alignments(
        fwd_alignments, bwd_alignments, src_len, tgt_len
    )

    print("Comparison results:")
    print(f"  Forward score:        {comparison['score_1']:.6f}")
    print(f"  Backward score:       {comparison['score_2']:.6f}")
    print(f"  Average score:        {comparison['average_score']:.6f}")
    print(f"  Agreement:            {comparison['agreement']:.2%}")
    print(f"  Forward alignments:   {comparison['num_alignments_1']}")
    print(f"  Backward alignments:  {comparison['num_alignments_2']}")
    print(f"  Common alignments:    {comparison['num_common']}")
    print()


def demo_gizapp_scorer():
    """Demonstrate GIZA++-style scorer."""
    print("=" * 80)
    print("Demo 5: GIZA++-Style Scorer")
    print("=" * 80)
    print()

    # Use convenience class for GIZA++-style scoring
    scorer = GIZAPPAlignmentScorer()

    alignments = [
        (0, 0, 0.95),
        (1, 1, 0.87),
        (2, 2, 0.91),
    ]

    score = scorer.score_alignments(alignments, src_len=3, tgt_len=3)

    print("Using GIZAPPAlignmentScorer (normalized product method)")
    print(f"Alignments: {alignments}")
    print(f"GIZA++-style score: {score:.6f}")
    print()


def demo_with_different_models():
    """Compare scores from different models."""
    print("=" * 80)
    print("Demo 6: Scores from Different Models")
    print("=" * 80)
    print()

    src = "the cat"
    tgt = "le chat"

    print(f"Source: {src}")
    print(f"Target: {tgt}")
    print()

    models = [
        ('bert-base-multilingual-cased', 'awesome-align'),
        ('xlm-roberta-base', 'TransformersAlign (fallback)'),
    ]

    print(f"{'Model':<40s} {'Backend':<30s} {'Score':<15s}")
    print("-" * 85)

    for model_name, backend in models:
        aligner = WordAligner(
            model=WordAlignmentModel.AWESOME_ALIGN,
            awesome_model=model_name,
            device='cpu'
        )

        fwd, _, _ = aligner.align_bidirectional(src, tgt)

        # Extract score from metadata
        metadata = fwd.get_metadata()
        # Parse score from metadata line
        score_part = metadata.split("alignment score : ")[1]
        score = float(score_part)

        print(f"{model_name:<40s} {backend:<30s} {score:<15.6f}")

    print()
    print("Note: Scores not directly comparable across models (different calibrations)")
    print()


def main():
    """Run all demos."""
    print()
    print("╔" + "=" * 78 + "╗")
    print("║" + " " * 78 + "║")
    print("║" + "  Alignment Scoring Demo - BhaashikPyAlign".center(78) + "║")
    print("║" + " " * 78 + "║")
    print("╚" + "=" * 78 + "╝")
    print()

    demo_automatic_scoring()
    demo_scoring_methods()
    demo_extract_probabilities()
    demo_compare_alignments()
    demo_gizapp_scorer()
    demo_with_different_models()

    print("=" * 80)
    print("All demos completed successfully!")
    print("=" * 80)
    print()
    print("Key takeaways:")
    print("  ✓ Scores are computed automatically using normalized products")
    print("  ✓ Multiple scoring methods available (normalized_product, geometric_mean, etc.)")
    print("  ✓ Works with all BERT models (awesome-align, XLM-RoBERTa, etc.)")
    print("  ✓ Alignment probabilities can be extracted for custom analysis")
    print("  ✓ Forward/backward alignments can be compared")
    print()


if __name__ == '__main__':
    main()
