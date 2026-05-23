import importlib.util
import sys
from pathlib import Path


def _load_checker_script():
    script_path = (
        Path(__file__).resolve().parents[1]
        / "scripts/current/check_word_alignment_coverage.py"
    )
    spec = importlib.util.spec_from_file_location("check_word_alignment_coverage", script_path)
    assert spec is not None
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def _write_input_pair(root: Path) -> None:
    src_dir = root / "hin-ben" / "hin" / "AGRICULTURE"
    tgt_dir = root / "hin-ben" / "ben" / "AGRICULTURE"
    src_dir.mkdir(parents=True)
    tgt_dir.mkdir(parents=True)
    (src_dir / "sample.conllu").write_text(
        "# sent_id = 1\n"
        "# text = राम आया\n"
        "1\tराम\tराम\tPROPN\tNNP\t_\t2\tnsubj\t_\t_\n"
        "2\tआया\tआ\tVERB\tVM\t_\t0\troot\t_\t_\n\n"
        "# sent_id = 2\n"
        "# text = सीता गई\n"
        "1\tसीता\tसीता\tPROPN\tNNP\t_\t2\tnsubj\t_\t_\n"
        "2\tगई\tजा\tVERB\tVM\t_\t0\troot\t_\t_\n",
        encoding="utf-8",
    )
    (tgt_dir / "sample.txt").write_text("রাম এসেছে\nসীতা গেছে\n", encoding="utf-8")


def _write_a3(path: Path, count: int) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    lines = []
    for idx in range(1, count + 1):
        lines.extend(
            [
                f"# Sentence pair ({idx}) source length 1 target length 1 alignment score : 1.0",
                "राम",
                "রাম ({ 1 })",
            ]
        )
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def test_checker_reports_complete_alignment_tree(tmp_path: Path):
    module = _load_checker_script()
    data_root = tmp_path / "data"
    output_root = tmp_path / "out"
    _write_input_pair(data_root)
    _write_a3(
        output_root
        / "hin-ben"
        / "hin-ben"
        / "AGRICULTURE"
        / "sample.conllu.hin-ben.tok.A3.final",
        2,
    )
    _write_a3(
        output_root
        / "hin-ben"
        / "ben-hin"
        / "AGRICULTURE"
        / "sample.conllu.ben-hin.tok.A3.final",
        2,
    )

    exit_code = module.run(
        module.build_parser().parse_args(
            [
                "--data-root",
                str(data_root),
                "--output-root",
                str(output_root),
                "--pairs",
                "hin-ben",
                "--quiet",
            ]
        )
    )

    assert exit_code == 0


def test_checker_reports_missing_alignment_file(tmp_path: Path):
    module = _load_checker_script()
    data_root = tmp_path / "data"
    output_root = tmp_path / "out"
    report_jsonl = tmp_path / "issues.jsonl"
    pair_csv = tmp_path / "pair-summary.csv"
    missing_csv = tmp_path / "missing-details.csv"
    _write_input_pair(data_root)
    _write_a3(
        output_root
        / "hin-ben"
        / "hin-ben"
        / "AGRICULTURE"
        / "sample.conllu.hin-ben.tok.A3.final",
        2,
    )

    exit_code = module.run(
        module.build_parser().parse_args(
            [
                "--data-root",
                str(data_root),
                "--output-root",
                str(output_root),
                "--pairs",
                "hin-ben",
                "--report-jsonl",
                str(report_jsonl),
                "--pair-csv",
                str(pair_csv),
                "--missing-csv",
                str(missing_csv),
                "--quiet",
            ]
        )
    )

    assert exit_code == 1
    assert "missing-backward-alignment" in report_jsonl.read_text(encoding="utf-8")
    pair_csv_text = pair_csv.read_text(encoding="utf-8")
    missing_csv_text = missing_csv.read_text(encoding="utf-8")
    assert "pair,status,pair_dir,expected_files,complete_files" in pair_csv_text
    assert "hin-ben,incomplete" in pair_csv_text
    assert "missing-backward-alignment" in missing_csv_text
    assert "AGRICULTURE/sample.conllu" in missing_csv_text


def test_checker_explicit_pairs_do_not_add_default_preset():
    module = _load_checker_script()
    args = module.build_parser().parse_args(
        [
            "--data-root",
            "data",
            "--output-root",
            "out",
            "--pairs",
            "hin-ben",
        ]
    )

    pairs = module.iter_selected_pairs(args)

    assert [pair.name for pair in pairs] == ["hin-ben"]
