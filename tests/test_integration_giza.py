"""
Integration test using actual GIZA++ A3.final content on disk.
"""

from pathlib import Path

from bhaashik_py_align import GIZAPPA3FinalFile


def test_gizappa3_final_file_reads_triplets(tmp_path):
    """Ensure A3.final files on disk are parsed into sentence pairs."""
    content = "\n".join(
        [
            "# Sentence pair (1) source length 3 target length 3 alignment score : 1.0",
            "a b c",
            "x ({ 0 }) y ({ 1 }) z ({ 2 })",
            "# Sentence pair (2) source length 2 target length 2 alignment score : 0.5",
            "foo bar",
            "uno ({ 0 }) dos ({ 1 })",
            "",
        ]
    )

    giza_path = tmp_path / "sample.A3.final"
    giza_path.write_text(content, encoding="utf-8")

    giza_file = GIZAPPA3FinalFile(str(giza_path))
    status = giza_file.read_file()

    assert status == 0
    assert giza_file.count_sentence_pairs() == 2

    pair1 = giza_file.get_sentence_pair(1)
    pair2 = giza_file.get_sentence_pair(2)

    assert pair1 is not None
    assert pair2 is not None

    assert pair1.get_source_unit(0) == "a"
    assert 1 in pair1.get_aligned_targets(0)  # x aligned to a

    assert pair2.get_source_unit(1) == "bar"
    assert 2 in pair2.get_aligned_targets(1)  # dos aligned to bar
