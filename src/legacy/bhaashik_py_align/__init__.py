"""Legacy shim — redirects all imports to ``bhaashik.align``."""

from warnings import warn

warn(
    "Importing the legacy 'bhaashik_py_align' package tree is deprecated; "
    "use 'bhaashik.align' instead.",
    DeprecationWarning,
    stacklevel=2,
)

from bhaashik.align import *  # noqa: F401, F403
from bhaashik.align import __all__, __version__, __author__  # noqa: F401

# Re-export feature flags explicitly for direct attribute access
from bhaashik.align import (  # noqa: F401
    CORE_API_AVAILABLE,
    CORE_API_IMPORT_ERROR,
    AWESOME_ALIGN_AVAILABLE,
    FAST_ALIGN_AVAILABLE,
    TRANSFORMERS_AVAILABLE,
    BILINGUAL_TRANSFORMER_AVAILABLE,
    ALIGN_CLI_AVAILABLE,
)


def __getattr__(name: str):
    import bhaashik.align as _canonical
    return getattr(_canonical, name)
