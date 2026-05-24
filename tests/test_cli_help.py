from bhaashik.align.api.cli import WordAlignmentCLI


def test_top_level_help_lists_audit_commands(capsys):
    exit_code = WordAlignmentCLI().run(["--help"])

    captured = capsys.readouterr()

    assert exit_code == 0
    assert "coverage" in captured.out
    assert "collocations" in captured.out
    assert "bhaashik-align coverage" in captured.out


def test_coverage_help_documents_reports_and_layout(capsys):
    exit_code = WordAlignmentCLI().run(["coverage", "--help"])

    captured = capsys.readouterr()

    assert exit_code == 0
    assert "--report-json" in captured.out
    assert "--missing-csv" in captured.out
    assert "Expected layout:" in captured.out


def test_collocations_help_documents_threshold_and_outputs(capsys):
    exit_code = WordAlignmentCLI().run(["collocations", "--help"])

    captured = capsys.readouterr()

    assert exit_code == 0
    assert "--threshold" in captured.out
    assert "--direction" in captured.out
    assert "frequent_collocations.csv" in captured.out
