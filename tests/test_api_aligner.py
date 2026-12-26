from pathlib import Path

import pytest

from bhaashik.align.api import aligner as aligner_module
from bhaashik.align.api.aligner import WordAligner
from bhaashik.align.api.model import WordAlignmentModel
from bhaashik.align.backends.device import assert_torch_device_usable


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


def test_cuda_device_probe_reports_actionable_error():
    class _FakeVersion:
        cuda = "12.1"

    class _FakeCuda:
        @staticmethod
        def current_device():
            return 0

        @staticmethod
        def synchronize(device):
            raise RuntimeError("cudaErrorNoKernelImageForDevice")

        @staticmethod
        def get_device_name(device_index):
            return "Old GPU"

        @staticmethod
        def get_device_capability(device_index):
            return (3, 5)

        @staticmethod
        def get_arch_list():
            return ["sm_70", "sm_80"]

    class _FakeTorch:
        cuda = _FakeCuda()
        version = _FakeVersion()

        @staticmethod
        def ones(size, device):
            return 1

    class _FakeDevice:
        type = "cuda"
        index = None

        def __str__(self):
            return "cuda"

    with pytest.raises(RuntimeError) as exc_info:
        assert_torch_device_usable(_FakeTorch(), _FakeDevice())

    message = str(exc_info.value)
    assert "Selected CUDA device is not usable" in message
    assert "--device cpu" in message
    assert "capability=3.5" in message
    assert "torch_arches=sm_70, sm_80" in message
