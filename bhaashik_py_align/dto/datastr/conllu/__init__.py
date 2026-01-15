"""
CoNLL-U (Universal Dependencies) format support.

This module provides complete support for reading and writing CoNLL-U format
files, which is the standard format for Universal Dependencies treebanks.

CoNLL-U format specification: https://universaldependencies.org/format.html

Main components:
- CoNLLUToken: Represents a single token with 10 fields
- CoNLLUSentence: Represents a sentence with tokens and metadata
- CoNLLUParser: Parses CoNLL-U files into sentences
- CoNLLUWriter: Writes sentences to CoNLL-U files

Example usage:
    >>> from bhaashik_py_align import CoNLLUParser, CoNLLUWriter
    >>>
    >>> # Parse a CoNLL-U file
    >>> parser = CoNLLUParser()
    >>> sentences = parser.parse_file("input.conllu")
    >>>
    >>> # Access sentence data
    >>> print(sentences[0].get_text())
    >>> for token in sentences[0].get_regular_tokens():
    ...     print(f"{token.form} -> {token.upos}")
    >>>
    >>> # Write to file
    >>> CoNLLUWriter.write_file(sentences, "output.conllu")
"""

from .conllu_token import CoNLLUToken
from .conllu_sentence import CoNLLUSentence
from .conllu_parser import CoNLLUParser
from .conllu_writer import CoNLLUWriter

__all__ = [
    'CoNLLUToken',
    'CoNLLUSentence',
    'CoNLLUParser',
    'CoNLLUWriter',
]
