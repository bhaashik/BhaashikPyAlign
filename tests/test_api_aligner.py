from pathlib import Path

import pytest

from bhaashik.align.api import aligner as aligner_module
from bhaashik.align.api.aligner import WordAligner
from bhaashik.align.api.model import WordAlignmentModel


def test_missing_awesome_backend_raises_actionable_error(monkeypatch):
    monkeypatch.setattr(aligner_module, "AwesomeAlignWrapper", None)
    monkeypatch.setattr(
        aligner_module,
        "AWESOME_ALIGN_IMPORT_ERROR",
        "ModuleNotFoundError: No module named 'awesome_align'",
    )

    with pytest.raises(ImportError) as exc_info:
        WordAligner(model=WordAlignmentModel.AWESOME_ALIGN)

    message = str(exc_info.value)
    assert "awesome-align backend is not available" in message
    assert "awesome-align, torch, and transformers" in message
    assert "No module named 'awesome_align'" in message


def test_neural_backends_import_shared_scorer_from_utils():
    aligner_path = Path(aligner_module.__file__)
    project_root = aligner_path.parents[4]
    for relative_path in [
        "src/bhaashik/align/backends/awesome.py",
        "src/bhaashik/align/backends/transformers.py",
    ]:
        text = (project_root / relative_path).read_text(encoding="utf-8")
        assert "from ..utils.scorer import AlignmentScorer" in text
        assert "from .alignment_scorer import AlignmentScorer" not in text
