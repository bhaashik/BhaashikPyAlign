"""
Tokenization utilities for word alignment pipelines.

Supports:
- Whitespace tokenization (default)
- IndicNLP tokenization (optional; requires indic-nlp-library)
- Custom tokenizer callback
"""

from __future__ import annotations

from enum import Enum
from typing import Callable, List, Optional


class TokenizerChoice(str, Enum):
    """Built-in tokenizer options."""

    WHITESPACE = "whitespace"
    INDICNLP = "indicnlp"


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
