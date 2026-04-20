from __future__ import annotations

from importlib import import_module
from pathlib import Path

__all__: list[str] = []
__author__ = "Bhaashik Team"
__version__ = "0.5.0"

_package_dir = Path(__file__).resolve().parent
_legacy_package_dir = _package_dir.parents[1] / "legacy" / "bhaashik_py_align"
__path__ = [str(_package_dir), str(_legacy_package_dir)]


def __getattr__(name: str):
    legacy_package = import_module("legacy.bhaashik_py_align")
    return getattr(legacy_package, name)
