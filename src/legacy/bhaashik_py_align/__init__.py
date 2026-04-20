"""
BhaashikPyAlign - Python API library for alignment of linguistic units.

A Python port of the Java BhaashikAlignmentAPI library.
"""

from warnings import warn

warn(
    "Importing the legacy 'bhaashik_py_align' package tree is deprecated; use 'bhaashik.align' instead.",
    DeprecationWarning,
    stacklevel=2,
)

__version__ = "0.5.0"
__author__ = "Bhaashik Team"

CORE_API_AVAILABLE = True
CORE_API_IMPORT_ERROR = ""

try:
    from .dto.datastr.alignment_data_structure import AlignmentDataStructure
    from .dto.datastr.alignment_block import AlignmentBlock
    from .dto.datastr.word_aligned_sentence_string_pair import WordAlignedSentenceStringPair
    from .dto.datastr.gizappa3_final_file import GIZAPPA3FinalFile
    from .dto.datastr.pair import Pair
    from .dto.datastr.sentence_pair_factory import SentencePairFactory
    from .dto.datastr.concurrent_linked_hash_map import ConcurrentLinkedHashMap
    from .dto.datastr.conllu import CoNLLUToken, CoNLLUSentence, CoNLLUParser, CoNLLUWriter
    from .transfer import TransferConfig, AlignmentStrategy, HeuristicTransfer
    from .utils.gizapp_utils import GIZAPPUtils
    from .utils.file_utils import FileUtils
except ImportError as exc:
    CORE_API_AVAILABLE = False
    CORE_API_IMPORT_ERROR = f"{exc.__class__.__name__}: {exc}"
    AlignmentDataStructure = None
    AlignmentBlock = None
    WordAlignedSentenceStringPair = None
    GIZAPPA3FinalFile = None
    Pair = None
    SentencePairFactory = None
    ConcurrentLinkedHashMap = None
    CoNLLUToken = None
    CoNLLUSentence = None
    CoNLLUParser = None
    CoNLLUWriter = None
    TransferConfig = None
    AlignmentStrategy = None
    HeuristicTransfer = None
    GIZAPPUtils = None
    FileUtils = None

# Optional neural alignment dependencies (awesome-align requires PyTorch ~3GB)
try:
    from .utils.awesome_align_wrapper import AwesomeAlignWrapper
    AWESOME_ALIGN_AVAILABLE = True
except ImportError:
    AwesomeAlignWrapper = None
    AWESOME_ALIGN_AVAILABLE = False

# Optional statistical alignment (fast_align requires compilation)
try:
    from .utils.fast_align_wrapper import FastAlignWrapper
    FAST_ALIGN_AVAILABLE = True
except ImportError:
    FastAlignWrapper = None
    FAST_ALIGN_AVAILABLE = False

# Optional transformers alignment
try:
    from .utils.transformers_align_wrapper import TransformersAlignWrapper
    TRANSFORMERS_AVAILABLE = True
except ImportError:
    TransformersAlignWrapper = None
    TRANSFORMERS_AVAILABLE = False

# Optional BilingualEmbeddings transformer aligner (Song et al. 2020)
try:
    from .utils.bilingual_transformer_wrapper import BilingualTransformerWrapper
    BILINGUAL_TRANSFORMER_AVAILABLE = True
except ImportError:
    BilingualTransformerWrapper = None
    BILINGUAL_TRANSFORMER_AVAILABLE = False

try:
    from .utils.alignment_scorer import AlignmentScorer, GIZAPPAlignmentScorer
    from .utils.alignment_refiner import AlignmentRefiner, AVAILABLE_HEURISTICS
    from .utils.treebank_loader import TreebankLoader, SentenceMatchingStrategy, is_ssf_available
    from .utils.ssf_alignment_mapper import SSFAlignmentMapper
except ImportError:
    AlignmentScorer = None
    GIZAPPAlignmentScorer = None
    AlignmentRefiner = None
    AVAILABLE_HEURISTICS = None
    TreebankLoader = None
    SentenceMatchingStrategy = None
    SSFAlignmentMapper = None
    is_ssf_available = None

# Optional CLI (depends on neural alignment)
try:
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
    ALIGN_CLI_AVAILABLE = True
except ImportError:
    TokenizerChoice = None
    Tokenizer = None
    FilePreprocessor = None
    WordAlignmentModel = None
    WordAligner = None
    FileWordAligner = None
    DirectoryWordAligner = None
    WordAlignmentCLI = None
    ALIGN_CLI_AVAILABLE = False

# Backwards compatibility alias
if Tokenizer is not None:
    WordTokenizer = Tokenizer
else:
    WordTokenizer = None

# Feature availability flags
__all__ = [
    # Feature flags
    "CORE_API_AVAILABLE",
    "CORE_API_IMPORT_ERROR",
    "AWESOME_ALIGN_AVAILABLE",
    "FAST_ALIGN_AVAILABLE",
    "TRANSFORMERS_AVAILABLE",
    "ALIGN_CLI_AVAILABLE",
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
    # Annotation transfer
    "TransferConfig",
    "AlignmentStrategy",
    "HeuristicTransfer",
    # Utilities
    "GIZAPPUtils",
    "FileUtils",
    "AwesomeAlignWrapper",
    "FastAlignWrapper",
    "TransformersAlignWrapper",
    "BilingualTransformerWrapper",
    "BILINGUAL_TRANSFORMER_AVAILABLE",
    "AlignmentScorer",
    "GIZAPPAlignmentScorer",
    # Alignment refinement
    "AlignmentRefiner",
    "AVAILABLE_HEURISTICS",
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
