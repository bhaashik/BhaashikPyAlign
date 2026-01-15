"""
CoNLLU format writer.

Writes CoNLLUSentence objects to CoNLL-U format files.
"""

from pathlib import Path
from typing import List
from .conllu_sentence import CoNLLUSentence


class CoNLLUWriter:
    """
    Writer for CoNLL-U format files.

    Writes CoNLLUSentence objects to files in CoNLL-U format,
    with proper formatting (tab-separated fields, double newlines
    between sentences).

    Example usage:
        >>> sentences = [sentence1, sentence2, sentence3]
        >>> CoNLLUWriter.write_file(sentences, "output.conllu")
    """

    @staticmethod
    def write_file(sentences: List[CoNLLUSentence], filepath: str) -> None:
        """
        Write sentences to a CoNLL-U format file.

        Each sentence is written with:
        - Metadata lines (starting with #)
        - Token lines (10 tab-separated fields)
        - Empty line separator

        Args:
            sentences: List of CoNLLUSentence objects
            filepath: Output file path

        Raises:
            IOError: If file cannot be written
        """
        filepath = Path(filepath)

        # Create parent directory if it doesn't exist
        filepath.parent.mkdir(parents=True, exist_ok=True)

        with open(filepath, 'w', encoding='utf-8') as f:
            for i, sentence in enumerate(sentences):
                # Write sentence
                f.write(sentence.to_conllu_string())

                # Write double newline separator (except after last sentence)
                if i < len(sentences) - 1:
                    f.write('\n\n')
                else:
                    f.write('\n')  # Single newline at end of file

    @staticmethod
    def append_to_file(sentences: List[CoNLLUSentence], filepath: str) -> None:
        """
        Append sentences to an existing CoNLL-U format file.

        Args:
            sentences: List of CoNLLUSentence objects
            filepath: Output file path (will be created if doesn't exist)

        Raises:
            IOError: If file cannot be written
        """
        filepath = Path(filepath)

        # Create parent directory if it doesn't exist
        filepath.parent.mkdir(parents=True, exist_ok=True)

        # Determine if we need initial newline separator
        add_separator = False
        if filepath.exists() and filepath.stat().st_size > 0:
            # Check if file ends with newline
            with open(filepath, 'r', encoding='utf-8') as f:
                f.seek(0, 2)  # Go to end
                if f.tell() > 0:
                    f.seek(f.tell() - 1)
                    last_char = f.read(1)
                    add_separator = (last_char != '\n')

        with open(filepath, 'a', encoding='utf-8') as f:
            if add_separator:
                f.write('\n')

            for i, sentence in enumerate(sentences):
                # Add separator before each sentence (except first if file was empty)
                if i > 0 or (filepath.stat().st_size > 0):
                    f.write('\n')

                # Write sentence
                f.write(sentence.to_conllu_string())
                f.write('\n')

    @staticmethod
    def sentences_to_string(sentences: List[CoNLLUSentence]) -> str:
        """
        Convert list of sentences to CoNLL-U format string.

        Args:
            sentences: List of CoNLLUSentence objects

        Returns:
            CoNLL-U format string
        """
        parts = []
        for sentence in sentences:
            parts.append(sentence.to_conllu_string())

        return '\n\n'.join(parts) + '\n'

    @staticmethod
    def write_sentence(sentence: CoNLLUSentence, filepath: str) -> None:
        """
        Write a single sentence to a CoNLL-U format file.

        Convenience method for writing just one sentence.

        Args:
            sentence: CoNLLUSentence object
            filepath: Output file path

        Raises:
            IOError: If file cannot be written
        """
        CoNLLUWriter.write_file([sentence], filepath)
