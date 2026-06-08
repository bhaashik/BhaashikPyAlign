"""Word alignment model backends."""

from enum import Enum


class WordAlignmentModel(str, Enum):
    """Supported word alignment backends."""

    AWESOME_ALIGN = "awesome"
    FAST_ALIGN = "fast"
