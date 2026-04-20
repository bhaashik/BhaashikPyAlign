"""Word-level alignment API."""

from .word_alignment_model import WordAlignmentModel

try:
    from .word_aligner import WordAligner
    from .file_word_aligner import FileWordAligner
    from .dir_word_aligner import DirectoryWordAligner
    from .cli import WordAlignmentCLI
except ImportError:
    WordAligner = None
    FileWordAligner = None
    DirectoryWordAligner = None
    WordAlignmentCLI = None

__all__ = [
    "WordAlignmentModel",
    "WordAligner",
    "FileWordAligner",
    "DirectoryWordAligner",
    "WordAlignmentCLI",
]
