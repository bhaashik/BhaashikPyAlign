from pathlib import Path

from bhaashik.align.utils.frequent_collocations import (
    FrequentCollocationExtractor,
    PairSpec,
    expand_pair_presets,
)


def _a3_triplet(position: int, src: str, target_with_alignments: str) -> str:
    src_len = len(src.split())
    tgt_len = target_with_alignments.count("({")
    return (
        f"# Sentence pair ({position}) source length {src_len} target length {tgt_len} alignment score : 1.0\n"
        f"{src}\n"
        f"{target_with_alignments}\n"
    )


def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def test_extracts_frequent_components_from_both_directions(tmp_path: Path):
    pair = PairSpec("hin", "ben")
    pair_root = tmp_path / "alignments" / pair.name
    _write(
        pair_root / pair.name / "a.A3.final",
        _a3_triplet(1, "राम आया", "রাম ({ 0 }) এসেছে ({ 1 })")
        + _a3_triplet(2, "राम आया", "রাম ({ 0 }) এসেছে ({ 1 })")
        + _a3_triplet(3, "मैं ने देखा", "আমি ({ 0 }) দেখেছি ({ 1 2 })"),
    )
    _write(
        pair_root / pair.reverse_name / "a.A3.final",
        _a3_triplet(1, "রাম এসেছে", "राम ({ 0 }) आया ({ 1 })")
        + _a3_triplet(2, "রাম এসেছে", "राम ({ 0 }) आया ({ 1 })")
        + _a3_triplet(3, "আমি দেখেছি", "मैं ({ 0 }) ने ({ 1 }) देखा ({ 1 })"),
    )

    report = FrequentCollocationExtractor(threshold=2).extract_pair(pair, pair_root)
    by_key = {
        (item.source_text, item.target_text, item.relation_type): item
        for item in report.alignments
    }

    assert by_key[("राम", "রাম", "one-to-one")].count_forward == 2
    assert by_key[("राम", "রাম", "one-to-one")].count_backward == 2
    assert by_key[("आया", "এসেছে", "one-to-one")].bidirectional
    assert by_key[("ने देखा", "দেখেছি", "many-to-one")].count_forward == 1
    assert by_key[("ने देखा", "দেখেছি", "many-to-one")].count_backward == 1
    assert report.sentence_pairs_forward == 3
    assert report.sentence_pairs_backward == 3


def test_writes_pair_outputs(tmp_path: Path):
    pair = PairSpec("hin", "ben")
    pair_root = tmp_path / "alignments" / pair.name
    output_root = tmp_path / "collocations"
    _write(
        pair_root / pair.name / "a.A3.final",
        _a3_triplet(1, "राम आया", "রাম ({ 0 }) এসেছে ({ 1 })")
        + _a3_triplet(2, "राम आया", "রাম ({ 0 }) এসেছে ({ 1 })"),
    )

    extractor = FrequentCollocationExtractor(threshold=2)
    report = extractor.extract_pair(pair, pair_root, direction="forward")
    extractor.write_pair_outputs(report, output_root)

    all_csv = output_root / pair.name / "frequent_collocations.csv"
    specific_csv = output_root / pair.name / "direction_specific_collocations.csv"
    report_md = output_root / pair.name / "report.md"

    assert "राम,রাম,one-to-one" in all_csv.read_text(encoding="utf-8")
    assert "forward" in specific_csv.read_text(encoding="utf-8")
    assert "Frequent Collocations: hin-ben" in report_md.read_text(encoding="utf-8")


def test_requested_preset_available_for_collocation_extractor():
    names = {pair.name for pair in expand_pair_presets(["requested"])}

    assert "hin-ben" in names
    assert "ben-hin" in names
    assert "hin-bho" in names


def test_extractor_is_exported_from_public_api():
    from bhaashik.align import FrequentCollocationExtractor as PublicExtractor
    from bhaashik.align.utils import FrequentCollocationExtractor as UtilsExtractor

    assert PublicExtractor is UtilsExtractor
