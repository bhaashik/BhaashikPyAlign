"""Compatibility shim — redirects to ``bhaashik.align``."""
from warnings import warn

warn(
    "Importing 'bhaashik_pyalign' is deprecated; use 'bhaashik.align' instead.",
    DeprecationWarning,
    stacklevel=2,
)

from bhaashik.align import *  # noqa: F401, F403
from bhaashik.align import __all__, __version__, __author__  # noqa: F401


def __getattr__(name: str):
    import bhaashik.align as _c
    return getattr(_c, name)
