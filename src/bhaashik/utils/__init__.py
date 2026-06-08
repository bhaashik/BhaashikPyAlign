"""Utility classes and functions."""

from .gizapp_utils import GIZAPPUtils
from .file_utils import FileUtils
from .scorer import AlignmentScorer, GIZAPPAlignmentScorer
from .treebank_loader import TreebankLoader, SentenceMatchingStrategy, is_ssf_available
from .ssf_alignment_mapper import SSFAlignmentMapper

# Optional neural backends - lazy import to avoid requiring torch
__all__ = [
    "GIZAPPUtils",
    "FileUtils",
    "AlignmentScorer",
    "GIZAPPAlignmentScorer",
    "TreebankLoader",
    "SentenceMatchingStrategy",
    "is_ssf_available",
    "SSFAlignmentMapper",
]

# Try to import optional backends, but don't fail if neural dependencies missing
try:
    from .backends import AwesomeAlignWrapper, FastAlignWrapper, TransformersAlignWrapper
    __all__.extend(["AwesomeAlignWrapper", "FastAlignWrapper", "TransformersAlignWrapper"])
except ImportError:
    pass  # Neural backends require torch, transformers
