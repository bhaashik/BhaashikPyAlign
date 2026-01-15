"""
Example: UD Annotation Transfer

Demonstrates transferring Universal Dependencies annotations from a
high-resource language (with UD treebank) to a low-resource language
using word alignments.
"""

import sys
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from bhaashik_py_align import (
    TransferConfig,
    AlignmentStrategy,
    HeuristicTransfer,
    CoNLLUToken,
    CoNLLUSentence,
    CoNLLUWriter,
    WordAlignedSentenceStringPair,
)


def example_simple_transfer():
    """Example 1: Simple direct 1-to-1 transfer."""
    print("=" * 70)
    print("Example 1: Simple Direct Transfer (Hindi → Bhojpuri)")
    print("=" * 70)

    # Source sentence: Hindi with UD annotations
    source = CoNLLUSentence()
    source.add_metadata('sent_id', '1')
    source.add_metadata('text', 'राम आया')
    source.add_metadata('lang', 'hi')

    # राम (Ram) - PROPN, subject
    source.add_token(CoNLLUToken(
        id="1",
        form="राम",
        lemma="राम",
        upos="PROPN",
        xpos="NNP",
        feats="Case=Nom|Gender=Masc|Number=Sing",
        head="2",
        deprel="nsubj",
        deps="_",
        misc="_"
    ))

    # आया (came) - VERB, root
    source.add_token(CoNLLUToken(
        id="2",
        form="आया",
        lemma="आ",
        upos="VERB",
        xpos="VM",
        feats="Aspect=Perf|Gender=Masc|Number=Sing|VerbForm=Fin",
        head="0",
        deprel="root",
        deps="_",
        misc="_"
    ))

    # Target sentence: Bhojpuri (unannotated)
    target = CoNLLUSentence()
    target.add_metadata('sent_id', '1')
    target.add_metadata('text', 'राम आइल')
    target.add_metadata('lang', 'bho')

    target.add_token(CoNLLUToken(
        "1", "राम", "_", "_", "_", "_", "_", "_", "_", "_"
    ))
    target.add_token(CoNLLUToken(
        "2", "आइल", "_", "_", "_", "_", "_", "_", "_", "_"
    ))

    # Word alignment: 1-to-1 (राम→राम, आया→आइल)
    metadata = "# Sentence pair (0) source length 2 target length 2 alignment score : 1.0"
    alignment = WordAlignedSentenceStringPair(
        metadata,
        "राम आया",
        "राम ({ 0 }) आइल ({ 1 })"
    )

    # Transfer annotations
    config = TransferConfig()
    transfer_engine = HeuristicTransfer(config)

    transferred = transfer_engine.transfer_sentence(source, target, alignment)

    print("\nSource (Hindi):")
    for token in source.get_regular_tokens():
        print(f"  {token.form}: {token.upos} - {token.deprel}")

    print("\nTarget (Bhojpuri) - Before transfer:")
    for token in target.get_regular_tokens():
        print(f"  {token.form}: {token.upos} - {token.deprel}")

    print("\nTarget (Bhojpuri) - After transfer:")
    for token in transferred.get_regular_tokens():
        print(f"  {token.form}: {token.upos} ({token.feats}) - {token.deprel} → {token.head}")

    # Statistics
    stats = transfer_engine.get_statistics()
    print(f"\nTransfer statistics:")
    print(f"  Direct transfers: {stats['direct_transfers']}")
    print(f"  One-to-many: {stats['one_to_many']}")
    print(f"  Many-to-one: {stats['many_to_one']}")
    print(f"  Unaligned: {stats['unaligned']}")


def example_one_to_many():
    """Example 2: One-to-many transfer (synthetic → analytic)."""
    print("\n" + "=" * 70)
    print("Example 2: One-to-Many Transfer")
    print("=" * 70)
    print("Hindi खाया (synthetic) → Bhojpuri खा + इस (analytic)")

    # Source: Hindi
    source = CoNLLUSentence()
    source.add_metadata('text', 'राम खाया')
    source.add_token(CoNLLUToken(
        "1", "राम", "राम", "PROPN", "NNP",
        "Case=Nom|Gender=Masc", "2", "nsubj", "_", "_"
    ))
    source.add_token(CoNLLUToken(
        "2", "खाया", "खा", "VERB", "VM",
        "Aspect=Perf|Gender=Masc|Tense=Past", "0", "root", "_", "_"
    ))

    # Target: Bhojpuri (खाया splits into खा + इस)
    target = CoNLLUSentence()
    target.add_metadata('text', 'राम खा इस')
    target.add_token(CoNLLUToken("1", "राम", "_", "_", "_", "_", "_", "_", "_", "_"))
    target.add_token(CoNLLUToken("2", "खा", "_", "_", "_", "_", "_", "_", "_", "_"))
    target.add_token(CoNLLUToken("3", "इस", "_", "_", "_", "_", "_", "_", "_", "_"))

    # Alignment: खाया → {खा, इस}
    metadata = "# Sentence pair (0) source length 2 target length 3 alignment score : 1.0"
    alignment = WordAlignedSentenceStringPair(
        metadata,
        "राम खाया",
        "राम ({ 0 }) खा ({ 1 }) इस ({ 1 })"
    )

    config = TransferConfig(one_to_many_head_strategy="first")
    transfer_engine = HeuristicTransfer(config)
    transferred = transfer_engine.transfer_sentence(source, target, alignment)

    print("\nTransferred annotations:")
    for token in transferred.get_regular_tokens():
        print(f"  {token.id}. {token.form}: {token.upos} - {token.deprel}")

    print("\nNote: 'खा' gets main VERB annotation, 'इस' gets derived deprel")


def example_many_to_one():
    """Example 3: Many-to-one transfer (analytic → synthetic)."""
    print("\n" + "=" * 70)
    print("Example 3: Many-to-One Transfer")
    print("=" * 70)
    print("Hindi राम + ने (analytic) → Bhojpuri रामने (synthetic)")

    # Source: Hindi (राम + ने separate)
    source = CoNLLUSentence()
    source.add_metadata('text', 'राम ने आया')
    source.add_token(CoNLLUToken(
        "1", "राम", "राम", "PROPN", "NNP",
        "Case=Nom", "3", "nsubj", "_", "_"
    ))
    source.add_token(CoNLLUToken(
        "2", "ने", "ने", "ADP", "PSP",
        "AdpType=Post", "1", "case", "_", "_"
    ))
    source.add_token(CoNLLUToken(
        "3", "आया", "आ", "VERB", "VM",
        "Aspect=Perf", "0", "root", "_", "_"
    ))

    # Target: Bhojpuri (contracted रामने)
    target = CoNLLUSentence()
    target.add_metadata('text', 'रामने आइल')
    target.add_token(CoNLLUToken("1", "रामने", "_", "_", "_", "_", "_", "_", "_", "_"))
    target.add_token(CoNLLUToken("2", "आइल", "_", "_", "_", "_", "_", "_", "_", "_"))

    # Alignment: {राम, ने} → रामने
    metadata = "# Sentence pair (0) source length 3 target length 2 alignment score : 1.0"
    alignment = WordAlignedSentenceStringPair(
        metadata,
        "राम ने आया",
        "रामने ({ 0 1 }) आइल ({ 2 })"
    )

    # Use "content" priority to select PROPN over ADP
    config = TransferConfig(many_to_one_priority="content")
    transfer_engine = HeuristicTransfer(config)
    transferred = transfer_engine.transfer_sentence(source, target, alignment)

    print("\nTransferred annotations:")
    for token in transferred.get_regular_tokens():
        print(f"  {token.form}: {token.upos} (lemma: {token.lemma}) - {token.deprel}")

    print("\nNote: 'रामने' gets PROPN (content word priority), not ADP")


def example_selective_transfer():
    """Example 4: Selective annotation transfer."""
    print("\n" + "=" * 70)
    print("Example 4: Selective Transfer (Only POS, not features)")
    print("=" * 70)

    source = CoNLLUSentence()
    source.add_metadata('text', 'राम')
    source.add_token(CoNLLUToken(
        "1", "राम", "राम", "PROPN", "NNP",
        "Case=Nom|Gender=Masc|Number=Sing", "0", "root", "_", "_"
    ))

    target = CoNLLUSentence()
    target.add_metadata('text', 'राम')
    target.add_token(CoNLLUToken(
        "1", "राम", "_", "_", "_", "_", "_", "_", "_", "_"
    ))

    metadata = "# Sentence pair (0) source length 1 target length 1 alignment score : 1.0"
    alignment = WordAlignedSentenceStringPair(
        metadata, "राम", "राम ({ 0 })"
    )

    # Transfer only UPOS and deprel, not morphological features
    config = TransferConfig(
        transfer_lemma=False,
        transfer_xpos=False,
        transfer_feats=False
    )

    transfer_engine = HeuristicTransfer(config)
    transferred = transfer_engine.transfer_sentence(source, target, alignment)

    token = transferred.get_regular_tokens()[0]
    print(f"\nTransferred:")
    print(f"  UPOS: {token.upos} (transferred)")
    print(f"  Feats: {token.feats} (NOT transferred)")
    print(f"  XPOS: {token.xpos} (NOT transferred)")
    print(f"  Lemma: {token.lemma} (NOT transferred)")


def example_write_output():
    """Example 5: Complete workflow with file output."""
    print("\n" + "=" * 70)
    print("Example 5: Complete Workflow with File Output")
    print("=" * 70)

    # Create source sentence
    source = CoNLLUSentence()
    source.add_metadata('sent_id', '1')
    source.add_metadata('text', 'राम आया')
    source.add_token(CoNLLUToken(
        "1", "राम", "राम", "PROPN", "NNP",
        "Case=Nom|Gender=Masc", "2", "nsubj", "_", "_"
    ))
    source.add_token(CoNLLUToken(
        "2", "आया", "आ", "VERB", "VM",
        "Aspect=Perf", "0", "root", "_", "_"
    ))

    # Create target sentence
    target = CoNLLUSentence()
    target.add_metadata('sent_id', '1')
    target.add_metadata('text', 'राम आइल')
    target.add_token(CoNLLUToken("1", "राम", "_", "_", "_", "_", "_", "_", "_", "_"))
    target.add_token(CoNLLUToken("2", "आइल", "_", "_", "_", "_", "_", "_", "_", "_"))

    # Create alignment
    metadata = "# Sentence pair (0) source length 2 target length 2 alignment score : 1.0"
    alignment = WordAlignedSentenceStringPair(
        metadata, "राम आया", "राम ({ 0 }) आइल ({ 1 })"
    )

    # Transfer
    transfer_engine = HeuristicTransfer()
    transferred = transfer_engine.transfer_sentence(source, target, alignment)

    # Write to file
    output_file = Path("bhojpuri_synthetic_ud.conllu")
    CoNLLUWriter.write_file([transferred], str(output_file))

    print(f"\nTransferred annotations written to: {output_file}")
    print("\nFile contents:")
    print(transferred.to_conllu_string())

    # Clean up
    if output_file.exists():
        output_file.unlink()
        print(f"\n(Example file {output_file} removed)")


def main():
    """Run all examples."""
    print("BhaashikPyAlign - UD Annotation Transfer Examples")
    print("=" * 70)

    example_simple_transfer()
    example_one_to_many()
    example_many_to_one()
    example_selective_transfer()
    example_write_output()

    print("\n" + "=" * 70)
    print("Examples complete!")
    print("=" * 70)
    print("\nKey concepts demonstrated:")
    print("  1. Direct 1-to-1 transfer")
    print("  2. One-to-many transfer (synthetic → analytic)")
    print("  3. Many-to-one transfer (analytic → synthetic)")
    print("  4. Selective transfer (choose what to transfer)")
    print("  5. Complete workflow with file output")
    print("\nFor more details, see:")
    print("  - INTEGRATION_PLAN.md: Architecture and design")
    print("  - tests/test_annotation_transfer.py: More examples")


if __name__ == "__main__":
    main()
