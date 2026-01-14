"""
BhaashikPyAlign - Python API library for alignment of linguistic units.

A Python port of the Java BhaashikAlignmentAPI library.
"""

__version__ = "0.1.0"
__author__ = "Bhaashik Team"

from .dto.datastr.alignment_data_structure import AlignmentDataStructure
from .dto.datastr.alignment_block import AlignmentBlock
from .dto.datastr.word_aligned_sentence_string_pair import WordAlignedSentenceStringPair
from .dto.datastr.gizappa3_final_file import GIZAPPA3FinalFile
from .dto.datastr.pair import Pair
from .dto.datastr.sentence_pair_factory import SentencePairFactory
from .dto.datastr.concurrent_linked_hash_map import ConcurrentLinkedHashMap
from .utils.gizapp_utils import GIZAPPUtils
from .utils.file_utils import FileUtils
from .utils.awesome_align_wrapper import AwesomeAlignWrapper
from .utils.fast_align_wrapper import FastAlignWrapper
from .utils.transformers_align_wrapper import TransformersAlignWrapper
from .utils.alignment_scorer import AlignmentScorer, GIZAPPAlignmentScorer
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
    # Utilities
    "GIZAPPUtils",
    "FileUtils",
    "AwesomeAlignWrapper",
    "FastAlignWrapper",
    "TransformersAlignWrapper",
    "AlignmentScorer",
    "GIZAPPAlignmentScorer",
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
