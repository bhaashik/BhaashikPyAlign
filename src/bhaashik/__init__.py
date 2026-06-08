"""
BhaashikPyAlign - Python API library for alignment of linguistic units.

A Python port of the Java BhaashikAlignmentAPI library.
"""

__version__ = "0.5.0"
__author__ = "Bhaashik Team"

from .dto.datastr.align_ds import AlignmentDataStructure
from .dto.datastr.align_block import AlignmentBlock
from .dto.datastr.sent_pair import WordAlignedSentenceStringPair
from .dto.datastr.giza_file import GIZAPPA3FinalFile
from .dto.datastr.pair import Pair
from .dto.datastr.pair_factory import SentencePairFactory
from .dto.datastr.linked_map import ConcurrentLinkedHashMap
from .dto.datastr.conllu import CoNLLUToken, CoNLLUSentence, CoNLLUParser, CoNLLUWriter
from .utils.gizapp_utils import GIZAPPUtils
from .utils.file_utils import FileUtils
from .utils.scorer import AlignmentScorer, GIZAPPAlignmentScorer

# Optional neural backends - lazy import
try:
    from .utils.backends.awesome import AwesomeAlignWrapper
except ImportError:
    AwesomeAlignWrapper = None  # type: ignore

try:
    from .utils.backends.fast_align import FastAlignWrapper
except ImportError:
    FastAlignWrapper = None  # type: ignore

try:
    from .utils.backends.transformers import TransformersAlignWrapper
except ImportError:
    TransformersAlignWrapper = None  # type: ignore
from .utils.treebank_loader import TreebankLoader, SentenceMatchingStrategy, is_ssf_available
from .utils.ssf_alignment_mapper import SSFAlignmentMapper
from .align import (
    TokenizerChoice,
    Tokenizer,
    FilePreprocessor,
    WordAlignmentModel,
    WordAligner,
    FileWordAligner,
    DirectoryWordAligner,
    WordAlignmentCLI,
)

# Backwards compatibility alias
WordTokenizer = Tokenizer

__all__ = [
    # Core data structures
    "AlignmentDataStructure",
    "AlignmentBlock",
    "WordAlignedSentenceStringPair",
    "GIZAPPA3FinalFile",
    "Pair",
    "SentencePairFactory",
    "ConcurrentLinkedHashMap",
    # CoNLL-U format support
    "CoNLLUToken",
    "CoNLLUSentence",
    "CoNLLUParser",
    "CoNLLUWriter",
    # Utilities
    "GIZAPPUtils",
    "FileUtils",
    "AwesomeAlignWrapper",
    "FastAlignWrapper",
    "TransformersAlignWrapper",
    "AlignmentScorer",
    "GIZAPPAlignmentScorer",
    "TreebankLoader",
    "SentenceMatchingStrategy",
    "SSFAlignmentMapper",
    "is_ssf_available",
    # Preprocessing
    "TokenizerChoice",
    "Tokenizer",
    "WordTokenizer",  # Backwards compatibility
    "FilePreprocessor",
    # Word alignment API
    "WordAlignmentModel",
    "WordAligner",
    "FileWordAligner",
    "DirectoryWordAligner",
    "WordAlignmentCLI",
]
