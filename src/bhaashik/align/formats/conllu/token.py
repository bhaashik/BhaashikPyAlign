"""
CoNLLU token representation.

Implements the CoNLL-U format as specified in:
https://universaldependencies.org/format.html
"""

from dataclasses import dataclass
from typing import Optional


@dataclass
class CoNLLUToken:
    """
    Represents a single token in CoNLL-U format.

    CoNLL-U format has 10 tab-separated fields:
    1. ID: Token index (integer starting at 1) or range for multiword tokens
    2. FORM: Word form or punctuation symbol
    3. LEMMA: Lemma or stem of word form
    4. UPOS: Universal part-of-speech tag
    5. XPOS: Language-specific part-of-speech tag
    6. FEATS: Morphological features
    7. HEAD: Head of the current token (index or 0 for root)
    8. DEPREL: Universal dependency relation to the HEAD
    9. DEPS: Enhanced dependency graph
    10. MISC: Any other annotation

    Special values:
    - "_" means not available or not applicable
    - Empty FEATS/MISC means no features

    Examples:
        >>> token = CoNLLUToken(
        ...     id="1",
        ...     form="राम",
        ...     lemma="राम",
        ...     upos="PROPN",
        ...     xpos="NNP",
        ...     feats="Case=Nom|Gender=Masc|Number=Sing",
        ...     head="3",
        ...     deprel="nsubj",
        ...     deps="_",
        ...     misc="_"
        ... )
        >>> print(token.to_conllu_line())
        1	राम	राम	PROPN	NNP	Case=Nom|Gender=Masc|Number=Sing	3	nsubj	_	_
    """

    id: str
    form: str
    lemma: str
    upos: str
    xpos: str
    feats: str
    head: str
    deprel: str
    deps: str
    misc: str

    def to_conllu_line(self) -> str:
        """
        Convert token to CoNLL-U format line (tab-separated).

        Returns:
            CoNLL-U format line (without newline)
        """
        return '\t'.join([
            self.id,
            self.form,
            self.lemma,
            self.upos,
            self.xpos,
            self.feats,
            self.head,
            self.deprel,
            self.deps,
            self.misc
        ])

    def is_multiword(self) -> bool:
        """
        Check if this is a multiword token entry (ID contains '-').

        Multiword tokens have ID format like "1-2" representing a range.

        Returns:
            True if multiword token, False otherwise
        """
        return '-' in self.id

    def is_empty_node(self) -> bool:
        """
        Check if this is an empty node (ID contains '.').

        Empty nodes have ID format like "2.1" for enhanced dependencies.

        Returns:
            True if empty node, False otherwise
        """
        return '.' in self.id

    def get_numeric_id(self) -> Optional[int]:
        """
        Get numeric ID for regular tokens.

        Returns:
            Integer ID for regular tokens, None for multiword/empty nodes
        """
        if self.is_multiword() or self.is_empty_node():
            return None

        try:
            return int(self.id)
        except ValueError:
            return None

    @staticmethod
    def from_conllu_line(line: str) -> 'CoNLLUToken':
        """
        Parse a CoNLL-U format line into a CoNLLUToken.

        Args:
            line: CoNLL-U format line (tab-separated, 10 fields)

        Returns:
            CoNLLUToken object

        Raises:
            ValueError: If line doesn't have exactly 10 fields
        """
        fields = line.split('\t')

        if len(fields) != 10:
            raise ValueError(
                f"CoNLL-U line must have exactly 10 fields, got {len(fields)}: {line}"
            )

        return CoNLLUToken(
            id=fields[0],
            form=fields[1],
            lemma=fields[2],
            upos=fields[3],
            xpos=fields[4],
            feats=fields[5],
            head=fields[6],
            deprel=fields[7],
            deps=fields[8],
            misc=fields[9]
        )

    def __str__(self) -> str:
        """String representation (same as to_conllu_line)."""
        return self.to_conllu_line()
