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
