"""Compatibility shim for the legacy ``bhaashik_py_align`` import path."""

from __future__ import annotations

from importlib import import_module
from pathlib import Path
from warnings import warn

__author__ = "Bhaashik Team"
__version__ = "0.5.0"

warn(
    "Importing 'bhaashik_py_align' is deprecated; use 'bhaashik.align' instead.",
    DeprecationWarning,
    stacklevel=2,
)

_package_dir = Path(__file__).resolve().parent
_legacy_package_dir = _package_dir.parent / "legacy" / "bhaashik_py_align"
__path__ = [str(_package_dir), str(_legacy_package_dir)]

_legacy_package = import_module("legacy.bhaashik_py_align")

for _name in getattr(_legacy_package, "__all__", []):
    globals()[_name] = getattr(_legacy_package, _name)

CORE_API_AVAILABLE = getattr(_legacy_package, "CORE_API_AVAILABLE", False)
CORE_API_IMPORT_ERROR = getattr(_legacy_package, "CORE_API_IMPORT_ERROR", "")
AWESOME_ALIGN_AVAILABLE = getattr(_legacy_package, "AWESOME_ALIGN_AVAILABLE", False)
FAST_ALIGN_AVAILABLE = getattr(_legacy_package, "FAST_ALIGN_AVAILABLE", False)
TRANSFORMERS_AVAILABLE = getattr(_legacy_package, "TRANSFORMERS_AVAILABLE", False)
ALIGN_CLI_AVAILABLE = getattr(_legacy_package, "ALIGN_CLI_AVAILABLE", False)
BILINGUAL_TRANSFORMER_AVAILABLE = getattr(
    _legacy_package,
    "BILINGUAL_TRANSFORMER_AVAILABLE",
    False,
)

__all__ = list(getattr(_legacy_package, "__all__", []))


def __getattr__(name: str):
    return getattr(_legacy_package, name)
