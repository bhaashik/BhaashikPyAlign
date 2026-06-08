"""
CoNLLU format parser.

Parses CoNLL-U format files into CoNLLUSentence objects.
"""

import re
from pathlib import Path
from typing import List, Optional
from .conllu_token import CoNLLUToken
from .conllu_sentence import CoNLLUSentence


class CoNLLUParser:
    """
    Parser for CoNLL-U format files.

    CoNLL-U format specification:
    - Sentences separated by blank lines
    - Each sentence has:
      - Optional metadata lines (starting with #)
      - Token lines (10 tab-separated fields)
    - Token lines can be:
      - Regular tokens (ID is integer)
      - Multiword tokens (ID is range like "1-2")
      - Empty nodes (ID has decimal like "2.1")

    Example usage:
        >>> parser = CoNLLUParser()
        >>> sentences = parser.parse_file("corpus.conllu")
        >>> print(f"Loaded {len(sentences)} sentences")
        >>> print(sentences[0].get_text())
    """

    def __init__(self):
        """Initialize the parser."""
        self.sentences: List[CoNLLUSentence] = []

    def parse_file(self, filepath: str) -> List[CoNLLUSentence]:
        """
        Parse a CoNLL-U format file.

        Args:
            filepath: Path to the CoNLL-U file

        Returns:
            List of CoNLLUSentence objects

        Raises:
            FileNotFoundError: If file doesn't exist
            ValueError: If file contains invalid CoNLL-U format
        """
        filepath = Path(filepath)
        if not filepath.exists():
            raise FileNotFoundError(f"CoNLL-U file not found: {filepath}")

        self.sentences = []

        with open(filepath, 'r', encoding='utf-8') as f:
            current_sentence = CoNLLUSentence()

            for line_num, line in enumerate(f, start=1):
                line = line.rstrip('\n')

                # Empty line marks end of sentence
                if not line.strip():
                    if current_sentence.tokens or current_sentence.metadata:
                        self.sentences.append(current_sentence)
                        current_sentence = CoNLLUSentence()
                    continue

                # Comment/metadata line
                if line.startswith('#'):
                    self._parse_metadata_line(line, current_sentence)
                    continue

                # Token line
                try:
                    self._parse_token_line(line, current_sentence)
                except ValueError as e:
                    raise ValueError(
                        f"Error parsing line {line_num} in {filepath}: {e}\n"
                        f"Line content: {line}"
                    )

            # Add last sentence if not empty
            if current_sentence.tokens or current_sentence.metadata:
                self.sentences.append(current_sentence)

        return self.sentences

    def parse_string(self, conllu_string: str) -> List[CoNLLUSentence]:
        """
        Parse CoNLL-U format string into sentences.

        Args:
            conllu_string: CoNLL-U format string

        Returns:
            List of CoNLLUSentence objects

        Raises:
            ValueError: If string contains invalid CoNLL-U format
        """
        self.sentences = []
        current_sentence = CoNLLUSentence()

        for line_num, line in enumerate(conllu_string.split('\n'), start=1):
            line = line.rstrip()

            # Empty line marks end of sentence
            if not line.strip():
                if current_sentence.tokens or current_sentence.metadata:
                    self.sentences.append(current_sentence)
                    current_sentence = CoNLLUSentence()
                continue

            # Comment/metadata line
            if line.startswith('#'):
                self._parse_metadata_line(line, current_sentence)
                continue

            # Token line
            try:
                self._parse_token_line(line, current_sentence)
            except ValueError as e:
                raise ValueError(
                    f"Error parsing line {line_num}: {e}\n"
                    f"Line content: {line}"
                )

        # Add last sentence if not empty
        if current_sentence.tokens or current_sentence.metadata:
            self.sentences.append(current_sentence)

        return self.sentences

    def _parse_metadata_line(self, line: str, sentence: CoNLLUSentence) -> None:
        """
        Parse a metadata comment line.

        Metadata format: # key = value
        Generic comments: # anything else

        Args:
            line: Metadata line (starting with #)
            sentence: CoNLLUSentence to add metadata to
        """
        line = line[1:].strip()  # Remove leading #

        # Check for key = value format
        match = re.match(r'(\w+)\s*=\s*(.+)', line)
        if match:
            key, value = match.groups()
            sentence.add_metadata(key.strip(), value.strip())
        else:
            # Store as generic comment
            if 'comment' not in sentence.metadata:
                sentence.metadata['comment'] = line
            else:
                # Append to existing comments
                sentence.metadata['comment'] += '\n' + line

    def _parse_token_line(self, line: str, sentence: CoNLLUSentence) -> None:
        """
        Parse a token line.

        Args:
            line: Token line (10 tab-separated fields)
            sentence: CoNLLUSentence to add token to

        Raises:
            ValueError: If line doesn't have exactly 10 fields
        """
        token = CoNLLUToken.from_conllu_line(line)
        sentence.add_token(token)

    def get_sentence(self, idx: int) -> Optional[CoNLLUSentence]:
        """
        Get sentence by index.

        Args:
            idx: Sentence index (0-based)

        Returns:
            CoNLLUSentence or None if index out of range
        """
        if 0 <= idx < len(self.sentences):
            return self.sentences[idx]
        return None

    def __len__(self) -> int:
        """Return number of sentences."""
        return len(self.sentences)

    def __iter__(self):
        """Iterate over sentences."""
        return iter(self.sentences)

    def __getitem__(self, idx: int) -> CoNLLUSentence:
        """Get sentence by index."""
        return self.sentences[idx]
