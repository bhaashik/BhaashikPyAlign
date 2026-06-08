"""
CoNLLU sentence representation.

Contains a sequence of CoNLLU tokens with metadata.
"""

from typing import List, Dict, Optional
from .conllu_token import CoNLLUToken


class CoNLLUSentence:
    """
    Represents a sentence in CoNLL-U format.

    A sentence consists of:
    - Metadata comments (lines starting with #)
    - Token lines (10 tab-separated fields)
    - Empty line at the end (separator)

    Common metadata keys:
    - sent_id: Sentence identifier
    - text: The raw sentence text
    - Other language-specific metadata

    Example:
        >>> sentence = CoNLLUSentence()
        >>> sentence.add_metadata('sent_id', '1')
        >>> sentence.add_metadata('text', 'राम आया')
        >>> token1 = CoNLLUToken('1', 'राम', 'राम', 'PROPN', 'NNP', '_', '2', 'nsubj', '_', '_')
        >>> token2 = CoNLLUToken('2', 'आया', 'आ', 'VERB', 'VM', '_', '0', 'root', '_', '_')
        >>> sentence.add_token(token1)
        >>> sentence.add_token(token2)
        >>> print(sentence.to_conllu_string())
        # sent_id = 1
        # text = राम आया
        1	राम	राम	PROPN	NNP	_	2	nsubj	_	_
        2	आया	आ	VERB	VM	_	0	root	_	_
    """

    def __init__(self):
        """Initialize an empty sentence."""
        self.tokens: List[CoNLLUToken] = []
        self.metadata: Dict[str, str] = {}

    def add_token(self, token: CoNLLUToken) -> None:
        """
        Add a token to the sentence.

        Args:
            token: CoNLLUToken to add
        """
        self.tokens.append(token)

    def add_metadata(self, key: str, value: str) -> None:
        """
        Add metadata to the sentence.

        Args:
            key: Metadata key (e.g., 'sent_id', 'text')
            value: Metadata value
        """
        self.metadata[key] = value

    def get_metadata(self, key: str, default: Optional[str] = None) -> Optional[str]:
        """
        Get metadata value by key.

        Args:
            key: Metadata key
            default: Default value if key not found

        Returns:
            Metadata value or default
        """
        return self.metadata.get(key, default)

    def get_token(self, index: int) -> Optional[CoNLLUToken]:
        """
        Get token by list index (0-based).

        Args:
            index: Token index in the list (0-based)

        Returns:
            CoNLLUToken or None if index out of range
        """
        if 0 <= index < len(self.tokens):
            return self.tokens[index]
        return None

    def get_token_by_id(self, token_id: str) -> Optional[CoNLLUToken]:
        """
        Get token by its CoNLL-U ID (1-based).

        Args:
            token_id: Token ID as string (e.g., '1', '2', '1-2', '2.1')

        Returns:
            CoNLLUToken or None if not found
        """
        for token in self.tokens:
            if token.id == token_id:
                return token
        return None

    def get_token_by_numeric_id(self, token_id: int) -> Optional[CoNLLUToken]:
        """
        Get regular token by its numeric ID.

        Args:
            token_id: Numeric token ID (1-based, for regular tokens only)

        Returns:
            CoNLLUToken or None if not found
        """
        for token in self.tokens:
            if token.get_numeric_id() == token_id:
                return token
        return None

    def get_regular_tokens(self) -> List[CoNLLUToken]:
        """
        Get only regular tokens (excluding multiword token entries and empty nodes).

        Returns:
            List of regular tokens
        """
        return [t for t in self.tokens if not t.is_multiword() and not t.is_empty_node()]

    def get_text(self) -> str:
        """
        Get sentence text from metadata or reconstruct from tokens.

        Returns:
            Sentence text
        """
        # Try to get from metadata first
        text = self.get_metadata('text')
        if text:
            return text

        # Reconstruct from token forms
        regular_tokens = self.get_regular_tokens()
        return ' '.join(token.form for token in regular_tokens)

    def to_conllu_string(self) -> str:
        """
        Convert sentence to CoNLL-U format string.

        Returns:
            CoNLL-U format string (without trailing empty line)
        """
        lines = []

        # Add metadata
        for key, value in self.metadata.items():
            lines.append(f"# {key} = {value}")

        # Add tokens
        for token in self.tokens:
            lines.append(token.to_conllu_line())

        return '\n'.join(lines)

    def __len__(self) -> int:
        """
        Return number of regular tokens (excluding multiword entries and empty nodes).

        Returns:
            Number of regular tokens
        """
        return len(self.get_regular_tokens())

    def __str__(self) -> str:
        """String representation (same as to_conllu_string)."""
        return self.to_conllu_string()

    def __repr__(self) -> str:
        """Developer-friendly representation."""
        sent_id = self.get_metadata('sent_id', 'unknown')
        num_tokens = len(self)
        text = self.get_text()
        text_preview = text[:30] + '...' if len(text) > 30 else text
        return f"CoNLLUSentence(id={sent_id}, tokens={num_tokens}, text='{text_preview}')"
