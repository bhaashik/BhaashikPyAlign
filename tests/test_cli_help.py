import os
import subprocess
import sys
from pathlib import Path

from bhaashik.align.api.cli import WordAlignmentCLI


def test_top_level_help_lists_audit_commands(capsys):
    exit_code = WordAlignmentCLI().run(["--help"])

    captured = capsys.readouterr()

    assert exit_code == 0
    assert "coverage" in captured.out
    assert "collocations" in captured.out
    assert "python -m bhaashik.align coverage" in captured.out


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


def test_package_module_help_executes():
    env = os.environ.copy()
    env["PYTHONPATH"] = "src"

    result = subprocess.run(
        [sys.executable, "-m", "bhaashik.align", "--help"],
        cwd=Path(__file__).resolve().parents[1],
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 0
    assert "coverage" in result.stdout
    assert "collocations" in result.stdout


def test_legacy_script_help_executes():
    env = os.environ.copy()
    env["PYTHONPATH"] = "src"

    result = subprocess.run(
        [sys.executable, "scripts/current/run_word_aligner.py", "--help"],
        cwd=Path(__file__).resolve().parents[1],
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 0
    assert "sentence" in result.stdout
    assert "file" in result.stdout
    assert "dir" in result.stdout
