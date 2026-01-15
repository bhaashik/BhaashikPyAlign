"""
Example: Alignment Refinement using UD Treebank Heuristics

Demonstrates how to refine word alignments using linguistic information
from UD treebanks (in SSF format).
"""

import sys
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from bhaashik_py_align import (
    AlignmentRefiner,
    TreebankLoader,
    SentenceMatchingStrategy,
    is_ssf_available,
    WordAligner,
    WordAlignmentModel,
)


def example_refine_single_alignment():
    """Example: Refine a single alignment pair using treebank."""
    print("=" * 70)
    print("Example 1: Refine Single Alignment Pair")
    print("=" * 70)

    # Check SSF availability
    if not is_ssf_available():
        print("BhaashikSSFPyAPI not available. Please install or add to path.")
        print("This example requires SSF support for treebank parsing.")
        return

    # Create aligner
    print("\n1. Creating initial alignment...")
    aligner = WordAligner(model=WordAlignmentModel.AWESOME_ALIGN)

    # Align Hindi-Bhojpuri sentence pair
    src_sentence = "राम ने खाना खाया"
    tgt_sentence = "राम खाना खाइस"

    fwd, bwd, sym = aligner.align_bidirectional(src_sentence, tgt_sentence)

    print(f"\nSource: {src_sentence}")
    print(f"Target: {tgt_sentence}")
    print(f"\nInitial symmetrized alignment:")
    print(sym)

    # Now refine with treebank (if available)
    # Note: In real usage, you would have actual treebank files
    print("\n2. Refining with treebank heuristics...")
    print("(In real usage, provide actual SSF treebank files)")

    # Example refiner initialization (will fail without actual treebank files)
    try:
        refiner = AlignmentRefiner(
            src_treebank_path=Path("data/hindi_ud.ssf"),
            heuristics=["chunk_boundary", "head_dependent", "postposition"],
        )

        # Refine the alignment
        refined = refiner.refine_alignment(sym, sentence_index=0)

        print("\nRefined alignment:")
        print(refined)
    except FileNotFoundError as e:
        print(f"Note: Treebank file not found: {e}")
        print("To run refinement, provide actual SSF treebank files.")


def example_refine_file():
    """Example: Refine alignments in a complete file."""
    print("\n" + "=" * 70)
    print("Example 2: Refine Alignment File")
    print("=" * 70)

    if not is_ssf_available():
        print("BhaashikSSFPyAPI not available. Skipping this example.")
        return

    # File paths (adjust to your data)
    alignment_file = Path("data/alignments/hindi-bhojpuri.sym.A3.final")
    src_treebank = Path("data/hindi_ud.ssf")
    output_file = Path("data/alignments/hindi-bhojpuri.sym.refined.A3.final")

    print(f"\nAlignment file: {alignment_file}")
    print(f"Source treebank: {src_treebank}")
    print(f"Output file: {output_file}")

    try:
        # Create refiner
        refiner = AlignmentRefiner(
            src_treebank_path=src_treebank,
            heuristics=["chunk_boundary", "head_dependent", "postposition", "compound"],
            matching_strategy=SentenceMatchingStrategy.LINE_NUMBER,
        )

        # Refine entire file
        refiner.refine_file(alignment_file, output_file, verbose=True)

        print(f"\nRefinement complete! Output: {output_file}")
    except FileNotFoundError as e:
        print(f"Note: File not found: {e}")
        print("To run this example, provide actual alignment and treebank files.")
    except Exception as e:
        print(f"Error: {e}")


def example_available_heuristics():
    """Example: Show available heuristics."""
    print("\n" + "=" * 70)
    print("Example 3: Available Heuristics")
    print("=" * 70)

    from bhaashik_py_align import AVAILABLE_HEURISTICS

    print("\nAvailable refinement heuristics:")
    for idx, heuristic in enumerate(AVAILABLE_HEURISTICS, 1):
        descriptions = {
            "chunk_boundary": "Align all words in a chunk if any is aligned (majority voting)",
            "head_dependent": "Propagate alignments from heads to dependents using drel",
            "postposition": "Attach postpositions (PSP) to their head nouns/pronouns",
            "compound": "Handle many-to-one alignments for compound words",
        }
        print(f"{idx}. {heuristic}: {descriptions.get(heuristic, 'N/A')}")

    print("\nUsage:")
    print("  refiner = AlignmentRefiner(")
    print("      src_treebank_path='hindi.ssf',")
    print("      heuristics=['chunk_boundary', 'postposition'],  # Select specific heuristics")
    print("  )")


def example_treebank_loader():
    """Example: Use TreebankLoader directly."""
    print("\n" + "=" * 70)
    print("Example 4: TreebankLoader Usage")
    print("=" * 70)

    if not is_ssf_available():
        print("BhaashikSSFPyAPI not available. Skipping this example.")
        return

    try:
        # Load treebank
        loader = TreebankLoader(
            treebank_path=Path("data/hindi_ud.ssf"),
            matching_strategy=SentenceMatchingStrategy.LINE_NUMBER,
        )

        print(f"\nTreebank loaded: {loader.treebank_path}")
        print(f"Total sentences: {loader.get_sentence_count()}")

        # Get a sentence by line number
        ssf_root = loader.get_sentence_by_line(0)
        if ssf_root:
            leaves = ssf_root.get_all_leaves()
            words = [leaf.lex_data for leaf in leaves if leaf.lex_data]
            print(f"\nFirst sentence: {' '.join(words)}")

            # Show structure
            print(f"Tree structure:")
            print(f"  Root ID: {ssf_root.id}")
            print(f"  Leaf count: {len(leaves)}")
        else:
            print("Could not load sentence from treebank")

    except FileNotFoundError as e:
        print(f"Note: Treebank file not found: {e}")
    except Exception as e:
        print(f"Error: {e}")


def main():
    """Run all examples."""
    print("BhaashikPyAlign - Alignment Refinement Examples")
    print("=" * 70)

    # Example 1: Refine single alignment
    example_refine_single_alignment()

    # Example 2: Refine file
    example_refine_file()

    # Example 3: Show available heuristics
    example_available_heuristics()

    # Example 4: TreebankLoader usage
    example_treebank_loader()

    print("\n" + "=" * 70)
    print("Examples complete!")
    print("=" * 70)
    print("\nFor CLI usage, try:")
    print("  bhaashik-align refine --help")
    print("  bhaashik-align refine \\")
    print("    --alignment-file data/file.sym.A3.final \\")
    print("    --output-file data/file.sym.refined.A3.final \\")
    print("    --src-treebank data/hindi_ud.ssf \\")
    print("    --heuristics chunk_boundary,head_dependent \\")
    print("    --verbose")


if __name__ == "__main__":
    main()
