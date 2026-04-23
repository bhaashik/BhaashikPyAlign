"""
Tokenization strategies for text preprocessing.

Supports whitespace, IndicNLP, and custom tokenization.
"""

from enum import Enum
from typing import Callable, List, Optional


class TokenizerChoice(str, Enum):
    """Built-in tokenizer options."""

    WHITESPACE = "whitespace"
    INDICNLP = "indicnlp"


class Tokenizer:
    """
    Text tokenization using various strategies.

    Args:
        tokenizer: Built-in tokenizer choice
        custom_tokenizer: Optional callable taking (text, lang_code) -> List[str]
    """

    def __init__(
        self,
        tokenizer: TokenizerChoice = TokenizerChoice.WHITESPACE,
        custom_tokenizer: Optional[Callable[[str, Optional[str]], List[str]]] = None,
    ) -> None:
        self.tokenizer = tokenizer
        self.custom_tokenizer = custom_tokenizer

    def tokenize(self, text: str, lang_code: Optional[str] = None) -> List[str]:
        """
        Tokenize text using configured strategy.

        Args:
            text: Text to tokenize
            lang_code: Optional language code for language-specific tokenization

        Returns:
            List of tokens

        Raises:
            ImportError: If IndicNLP tokenization is requested but library not installed
        """
        if self.custom_tokenizer:
            return self.custom_tokenizer(text, lang_code)

        if self.tokenizer == TokenizerChoice.INDICNLP:
            try:
                from indicnlp.tokenize import indic_tokenize
            except ImportError as exc:
                raise ImportError(
                    "indic-nlp-library is required for IndicNLP tokenization. "
                    "Install via: pip install indic-nlp-library"
                ) from exc
            return indic_tokenize.trivial_tokenize(text, lang=lang_code)

        # Default: whitespace tokenization
        return text.strip().split()

    def tokenize_line(self, line: str, lang_code: Optional[str] = None) -> str:
        """
        Tokenize a single line and return as space-separated string.

        Args:
            line: Line to tokenize
            lang_code: Optional language code

        Returns:
            Space-separated tokenized line
        """
        tokens = self.tokenize(line, lang_code)
        return " ".join(tokens)

class WordTokenizer:
    """
    Tokenize sentences before alignment.

    Args:
        tokenizer: built-in tokenizer choice
        custom_tokenizer: optional callable taking (text, lang_code) -> List[str]
    """

    def __init__(
        self,
        tokenizer: TokenizerChoice = TokenizerChoice.WHITESPACE,
        custom_tokenizer: Optional[Callable[[str, Optional[str]], List[str]]] = None,
    ) -> None:
        self.tokenizer = tokenizer
        self.custom_tokenizer = custom_tokenizer

    def tokenize(self, sentence: str, lang_code: Optional[str] = None) -> List[str]:
        """Tokenize text using configured strategy."""
        if self.custom_tokenizer:
            return self.custom_tokenizer(sentence, lang_code)

        if self.tokenizer == TokenizerChoice.INDICNLP:
            try:
                from indicnlp.tokenize import indic_tokenize
            except Exception as exc:  # pragma: no cover - optional dependency
                raise ImportError(
                    "indic-nlp-library is required for indicnlp tokenization. Install via pip."
                ) from exc
            return indic_tokenize.trivial_tokenize(sentence, lang=lang_code)

        # Default whitespace
        return sentence.strip().split()
