"""Alignment API and preprocessing utilities."""

from .preprocessing import TokenizerChoice, Tokenizer, FilePreprocessor

try:
    from .word import (
        WordAlignmentModel,
        WordAligner,
        FileWordAligner,
        DirectoryWordAligner,
        WordAlignmentCLI,
    )
except ImportError:
    WordAlignmentModel = None
    WordAligner = None
    FileWordAligner = None
    DirectoryWordAligner = None
    WordAlignmentCLI = None

__all__ = [
    # Preprocessing
    "TokenizerChoice",
    "Tokenizer",
    "FilePreprocessor",
    # Word alignment
    "WordAlignmentModel",
    "WordAligner",
    "FileWordAligner",
    "DirectoryWordAligner",
    "WordAlignmentCLI",
]
