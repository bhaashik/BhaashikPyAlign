from __future__ import annotations

__version__ = "1.1.0rc1"
__author__ = "Bhaashik Team"

CORE_API_AVAILABLE = True
CORE_API_IMPORT_ERROR = ""

try:
    from .core.ds import AlignmentDataStructure
    from .core.block import AlignmentBlock
    from .core.align_pair import WordAlignedSentenceStringPair
    from .formats.giza import GIZAPPA3FinalFile, GIZAPPUtils
    from .core.pair import Pair
    from .core.pair_factory import SentencePairFactory
    from .core.hash_map import ConcurrentLinkedHashMap
    from .formats.conllu import CoNLLUToken, CoNLLUSentence, CoNLLUParser, CoNLLUWriter
    from .transfer import TransferConfig, AlignmentStrategy, HeuristicTransfer
    from .utils.files import FileUtils
except ImportError as exc:
    CORE_API_AVAILABLE = False
    CORE_API_IMPORT_ERROR = f"{exc.__class__.__name__}: {exc}"
    AlignmentDataStructure = None
    AlignmentBlock = None
    WordAlignedSentenceStringPair = None
    GIZAPPA3FinalFile = None
    GIZAPPUtils = None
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
    FileUtils = None

try:
    from .backends.awesome import AwesomeAlignWrapper
    AWESOME_ALIGN_AVAILABLE = True
    AWESOME_ALIGN_IMPORT_ERROR = ""
except ImportError as exc:
    AwesomeAlignWrapper = None
    AWESOME_ALIGN_AVAILABLE = False
    AWESOME_ALIGN_IMPORT_ERROR = f"{exc.__class__.__name__}: {exc}"

try:
    from .backends.fast import FastAlignWrapper
    FAST_ALIGN_AVAILABLE = True
    FAST_ALIGN_IMPORT_ERROR = ""
except ImportError as exc:
    FastAlignWrapper = None
    FAST_ALIGN_AVAILABLE = False
    FAST_ALIGN_IMPORT_ERROR = f"{exc.__class__.__name__}: {exc}"

try:
    from .backends.transformers import TransformersAlignWrapper
    TRANSFORMERS_AVAILABLE = True
except ImportError:
    TransformersAlignWrapper = None
    TRANSFORMERS_AVAILABLE = False

try:
    from .backends.bilingual import BilingualTransformerWrapper
    BILINGUAL_TRANSFORMER_AVAILABLE = True
except ImportError:
    BilingualTransformerWrapper = None
    BILINGUAL_TRANSFORMER_AVAILABLE = False

try:
    from .utils.scorer import AlignmentScorer, GIZAPPAlignmentScorer
    from .utils.refiner import AlignmentRefiner, AVAILABLE_HEURISTICS
    from .utils.local_groups import (
        DEFAULT_PROFILES,
        LanguageHeuristicProfile,
        LocalGroupAlignmentRefiner,
        RefinementStats,
        find_local_word_groups,
        get_profile,
        refine_bidirectional_files,
        symmetrize_refined_pair,
    )
    from .utils.treebank import TreebankLoader, SentenceMatchingStrategy, is_ssf_available
    from .utils.ssf import SSFAlignmentMapper
    from .utils.frequent_collocations import (
        FrequentAlignment,
        FrequentCollocationExtractor,
        PairFrequentAlignmentReport,
        PairSpec,
    )
except ImportError:
    AlignmentScorer = None
    GIZAPPAlignmentScorer = None
    AlignmentRefiner = None
    AVAILABLE_HEURISTICS = None
    DEFAULT_PROFILES = None
    LanguageHeuristicProfile = None
    LocalGroupAlignmentRefiner = None
    RefinementStats = None
    find_local_word_groups = None
    get_profile = None
    refine_bidirectional_files = None
    symmetrize_refined_pair = None
    TreebankLoader = None
    SentenceMatchingStrategy = None
    SSFAlignmentMapper = None
    is_ssf_available = None
    FrequentAlignment = None
    FrequentCollocationExtractor = None
    PairFrequentAlignmentReport = None
    PairSpec = None

try:
    from .api import (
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

WordTokenizer = Tokenizer  # backwards-compatibility alias

__all__ = [
    "CORE_API_AVAILABLE",
    "CORE_API_IMPORT_ERROR",
    "AWESOME_ALIGN_AVAILABLE",
    "FAST_ALIGN_AVAILABLE",
    "TRANSFORMERS_AVAILABLE",
    "BILINGUAL_TRANSFORMER_AVAILABLE",
    "ALIGN_CLI_AVAILABLE",
    "AlignmentDataStructure",
    "AlignmentBlock",
    "WordAlignedSentenceStringPair",
    "GIZAPPA3FinalFile",
    "GIZAPPUtils",
    "Pair",
    "SentencePairFactory",
    "ConcurrentLinkedHashMap",
    "CoNLLUToken",
    "CoNLLUSentence",
    "CoNLLUParser",
    "CoNLLUWriter",
    "TransferConfig",
    "AlignmentStrategy",
    "HeuristicTransfer",
    "FileUtils",
    "AwesomeAlignWrapper",
    "FastAlignWrapper",
    "TransformersAlignWrapper",
    "BilingualTransformerWrapper",
    "AlignmentScorer",
    "GIZAPPAlignmentScorer",
    "AlignmentRefiner",
    "AVAILABLE_HEURISTICS",
    "DEFAULT_PROFILES",
    "LanguageHeuristicProfile",
    "LocalGroupAlignmentRefiner",
    "RefinementStats",
    "find_local_word_groups",
    "get_profile",
    "refine_bidirectional_files",
    "symmetrize_refined_pair",
    "TreebankLoader",
    "SentenceMatchingStrategy",
    "SSFAlignmentMapper",
    "is_ssf_available",
    "FrequentAlignment",
    "FrequentCollocationExtractor",
    "PairFrequentAlignmentReport",
    "PairSpec",
    "TokenizerChoice",
    "Tokenizer",
    "WordTokenizer",
    "FilePreprocessor",
    "WordAlignmentModel",
    "WordAligner",
    "FileWordAligner",
    "DirectoryWordAligner",
    "WordAlignmentCLI",
]
