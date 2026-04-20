from __future__ import annotations

from importlib import import_module
from pathlib import Path
from warnings import warn

__all__: list[str] = []
__author__ = "Bhaashik Team"
__version__ = "0.5.0"

warn(
    "Importing 'bhaashik_pyalign' is deprecated; use 'bhaashik.align' instead.",
    DeprecationWarning,
    stacklevel=2,
)

_package_dir = Path(__file__).resolve().parent
_legacy_package_dir = _package_dir.parent / "legacy" / "bhaashik_py_align"
__path__ = [str(_package_dir), str(_legacy_package_dir)]


def __getattr__(name: str):
    legacy_package = import_module("bhaashik_py_align")
    return getattr(legacy_package, name)
