from importlib import import_module
from pkgutil import extend_path

__path__ = extend_path(__path__, __name__)

# Compatibility with PyAlign 1.0. Keep the shared namespace cheap to import.

__all__ = ['AlignmentDataStructure', 'AlignmentBlock', 'WordAlignedSentenceStringPair',
 'GIZAPPA3FinalFile', 'Pair', 'SentencePairFactory', 'ConcurrentLinkedHashMap',
 'CoNLLUToken', 'CoNLLUSentence', 'CoNLLUParser', 'CoNLLUWriter', 'GIZAPPUtils',
 'FileUtils', 'AwesomeAlignWrapper', 'FastAlignWrapper', 'TransformersAlignWrapper',
 'AlignmentScorer', 'GIZAPPAlignmentScorer', 'TreebankLoader', 'SentenceMatchingStrategy',
 'SSFAlignmentMapper', 'is_ssf_available', 'TokenizerChoice', 'Tokenizer',
 'WordTokenizer', 'FilePreprocessor', 'WordAlignmentModel', 'WordAligner',
 'FileWordAligner', 'DirectoryWordAligner', 'WordAlignmentCLI']

def __getattr__(name):
    if name in __all__ or name in ("__version__", "__author__"):
        return getattr(import_module("bhaashik.align"), name)
    raise AttributeError(name)
