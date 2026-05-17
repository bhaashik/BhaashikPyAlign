from pathlib import Path

from bhaashik.align import (
    LocalGroupAlignmentRefiner,
    WordAlignedSentenceStringPair,
    get_profile,
    refine_bidirectional_files,
)


def test_source_postposition_group_reduces_null_alignment():
    metadata = "# Sentence pair (1) source length 3 target length 2 alignment score : 1.0"
    src_sentence = "राम ने खाया"
    tgt_sentence = "NULL ({ 2 }) Rama ({ 1 }) ate ({ 3 })"
    pair = WordAlignedSentenceStringPair(metadata, src_sentence, tgt_sentence)

    refiner = LocalGroupAlignmentRefiner(src_lang="hin", tgt_lang="eng")
    refined, stats = refiner.refine_pair(pair)

    assert refined.has_alignment(2, 2)  # "ने" now follows "राम" to Rama
    assert not refined.has_alignment(2, 1)  # resolved NULL link removed
    assert stats.alignments_added == 1
    assert stats.null_alignments_removed == 1


def test_target_postposition_group_expands_to_agglutinative_source_word():
    metadata = "# Sentence pair (1) source length 2 target length 3 alignment score : 1.0"
    src_sentence = "ramena khaya"
    tgt_sentence = "NULL ({ }) राम ({ 1 }) ने ({ }) खाया ({ 2 })"
    pair = WordAlignedSentenceStringPair(metadata, src_sentence, tgt_sentence)

    refiner = LocalGroupAlignmentRefiner(src_lang="san", tgt_lang="hin")
    refined, stats = refiner.refine_pair(pair)

    assert refined.has_alignment(1, 3)  # ramena aligns to both राम and ने
    assert stats.alignments_added == 1
    assert stats.target_groups >= 1


def test_bidirectional_refinement_writes_symmetrized_a3(tmp_path: Path):
    forward_path = tmp_path / "fwd.A3.final"
    backward_path = tmp_path / "bwd.A3.final"
    sym_path = tmp_path / "sym.A3.final"

    forward_path.write_text(
        "\n".join(
            [
                "# Sentence pair (1) source length 3 target length 2 alignment score : 1.0",
                "राम ने खाया",
                "ramena ({ 0 }) ate ({ 2 })",
                "",
            ]
        ),
        encoding="utf-8",
    )
    backward_path.write_text(
        "\n".join(
            [
                "# Sentence pair (1) source length 2 target length 3 alignment score : 1.0",
                "ramena ate",
                "राम ({ 0 }) ने ({ }) खाया ({ 1 })",
                "",
            ]
        ),
        encoding="utf-8",
    )

    _, _, _, stats = refine_bidirectional_files(
        forward_path,
        backward_path,
        sym_output_file=sym_path,
        src_lang="hin",
        tgt_lang="san",
    )

    contents = sym_path.read_text(encoding="utf-8")
    assert "ramena ({ 0 1 })" in contents
    assert stats["forward"].alignments_added == 1
    assert stats["backward"].alignments_added == 1


def test_requested_language_profiles_are_available():
    language_codes = [
        "hin",
        "bho",
        "mai",
        "mag",
        "nep",
        "mwr",
        "bra",
        "awa",
        "bns",
        "ben",
        "tel",
        "kan",
        "urd",
        "mal",
        "mar",
    ]

    missing = [code for code in language_codes if get_profile(code) is None]

    assert missing == []


def test_bengali_target_group_expands_alignment():
    metadata = "# Sentence pair (1) source length 2 target length 3 alignment score : 1.0"
    src_sentence = "ramena gelo"
    tgt_sentence = "রাম ({ 0 }) এর ({ }) গেল ({ 1 })"
    pair = WordAlignedSentenceStringPair(metadata, src_sentence, tgt_sentence)

    refiner = LocalGroupAlignmentRefiner(src_lang="san", tgt_lang="ben")
    refined, stats = refiner.refine_pair(pair)

    assert refined.has_alignment(0, 2)
    assert stats.alignments_added == 1


def test_urdu_source_group_reduces_null_alignment():
    metadata = "# Sentence pair (1) source length 3 target length 2 alignment score : 1.0"
    src_sentence = "رام نے کھایا"
    tgt_sentence = "NULL ({ 2 }) Rama ({ 1 }) ate ({ 3 })"
    pair = WordAlignedSentenceStringPair(metadata, src_sentence, tgt_sentence)

    refiner = LocalGroupAlignmentRefiner(src_lang="urd", tgt_lang="eng")
    refined, stats = refiner.refine_pair(pair)

    assert refined.has_alignment(1, 2)
    assert not refined.has_alignment(1, 1)
    assert stats.alignments_added == 1


def test_telugu_target_group_expands_alignment():
    metadata = "# Sentence pair (1) source length 2 target length 3 alignment score : 1.0"
    src_sentence = "ramena tinna"
    tgt_sentence = "రామ్ ({ 0 }) కు ({ }) తిన్నాడు ({ 1 })"
    pair = WordAlignedSentenceStringPair(metadata, src_sentence, tgt_sentence)

    refiner = LocalGroupAlignmentRefiner(src_lang="san", tgt_lang="tel")
    refined, stats = refiner.refine_pair(pair)

    assert refined.has_alignment(0, 2)
    assert stats.alignments_added == 1
