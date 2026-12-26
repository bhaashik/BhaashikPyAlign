"""
Treebank loader for reading SSF format treebank files.

Uses BhaashikSSFPyAPI for SSF parsing. Provides caching and multiple
sentence matching strategies.
"""

import logging
import os
import sys
from enum import Enum
from pathlib import Path
from typing import Dict, List, Optional, Union

logger = logging.getLogger(__name__)


SSF_API_ENV_VAR = "BHAASHIK_SSF_API_PATH"


def _candidate_ssf_api_paths(explicit_path: Optional[Union[str, Path]] = None) -> List[Path]:
    """Return candidate BhaashikSSFPyAPI source/package paths."""
    candidates: List[Path] = []

    if explicit_path:
        candidates.append(Path(explicit_path).expanduser())

    env_path = os.getenv(SSF_API_ENV_VAR)
    if env_path:
        candidates.append(Path(env_path).expanduser())

    current_dir = Path(__file__).resolve().parent
    for parent in current_dir.parents:
        candidates.append(parent / "BhaashikSSFPyAPI" / "src")
        candidates.append(parent / "BhaashikSSFPyAPI")

    unique_candidates: List[Path] = []
    seen: set[Path] = set()
    for candidate in candidates:
        resolved = candidate.resolve() if candidate.exists() else candidate
        if resolved not in seen:
            unique_candidates.append(candidate)
            seen.add(resolved)

    return unique_candidates


def _try_import_ssf_from_path(path: Path) -> bool:
    """Add a candidate path to sys.path and try importing bhaashik_ssf."""
    candidate = path / "src" if (path / "src").exists() else path
    if not candidate.exists():
        return False

    sys.path.insert(0, str(candidate))
    logger.info(f"Added BhaashikSSFPyAPI candidate to path: {candidate}")
    try:
        import bhaashik
        from pkgutil import extend_path

        bhaashik.__path__ = extend_path(bhaashik.__path__, bhaashik.__name__)
        from bhaashik_ssf import SSFParseException, SSFReader, SSFNode  # noqa: F401

        return True
    except ImportError as exc:
        logger.debug(f"Failed to import bhaashik_ssf from {candidate}: {exc}")
        try:
            sys.path.remove(str(candidate))
        except ValueError:
            pass
        return False


# Add BhaashikSSFPyAPI to path if not already available
def _setup_ssf_api_import(explicit_path: Optional[Union[str, Path]] = None) -> bool:
    """Add BhaashikSSFPyAPI to Python path if needed."""
    for path in _candidate_ssf_api_paths(explicit_path):
        if _try_import_ssf_from_path(path):
            return True

    try:
        from bhaashik_ssf import SSFParseException, SSFReader, SSFNode  # noqa: F401
        return True
    except ImportError:
        logger.info(
            "BhaashikSSFPyAPI not found. Install bhaashik_ssf, set %s, "
            "pass --ssf-api-path, or place BhaashikSSFPyAPI beside this project.",
            SSF_API_ENV_VAR,
        )
        return False


# Try to import SSF API
_SSF_AVAILABLE = _setup_ssf_api_import()

if _SSF_AVAILABLE:
    from bhaashik_ssf import SSFReader, SSFNode, SSFParseException
else:
    logger.warning("BhaashikSSFPyAPI not available. Treebank refinement will not work.")
    # Define dummy classes for type hints
    class SSFNode:
        pass
    class SSFReader:
        pass
    class SSFParseException(Exception):
        pass


class SentenceMatchingStrategy(Enum):
    """Strategy for matching treebank sentences to alignment pairs."""
    LINE_NUMBER = "line_number"  # Match by line number (1-indexed)
    TEXT_MATCH = "text_match"    # Match by comparing sentence text
    SENTENCE_ID = "sentence_id"   # Match by sentence ID from metadata/SSF tags


class TreebankLoader:
    """
    Loads and provides access to SSF format treebank sentences.

    Supports:
    - Caching sentences by line number/ID
    - Multiple matching strategies
    - Plain text loaded as SSF (lexical items only)
    - Lazy loading for memory efficiency

    Args:
        treebank_path: Path to SSF treebank file
        matching_strategy: Strategy for sentence matching
        encoding: File encoding (default: utf-8)

    Example:
        >>> loader = TreebankLoader("data/hindi_ud.ssf")
        >>> root = loader.get_sentence_by_line(0)  # Get first sentence
        >>> leaves = root.get_all_leaves()  # Get all words
    """

    def __init__(
        self,
        treebank_path: Union[str, Path],
        matching_strategy: SentenceMatchingStrategy = SentenceMatchingStrategy.LINE_NUMBER,
        encoding: str = "utf-8",
    ):
        """Initialize treebank loader."""
        if not _SSF_AVAILABLE:
            raise ImportError(
                "BhaashikSSFPyAPI is required for treebank refinement. "
                "Please ensure it is installed or available in the parent directory."
            )

        self.treebank_path = Path(treebank_path)
        self.matching_strategy = matching_strategy
        self.encoding = encoding

        if not self.treebank_path.exists():
            raise FileNotFoundError(f"Treebank file not found: {self.treebank_path}")

        # Cache: line_number -> SSFNode
        self._line_cache: Dict[int, Optional[SSFNode]] = {}

        # Cache: sentence_id -> SSFNode
        self._id_cache: Dict[str, SSFNode] = {}

        # Cache: normalized_text -> SSFNode
        self._text_cache: Dict[str, SSFNode] = {}

        # SSF reader
        self._reader = SSFReader()

        # Total number of sentences (lazy loaded)
        self._sentence_count: Optional[int] = None

        logger.info(f"Initialized TreebankLoader: {self.treebank_path}")
        logger.info(f"Matching strategy: {self.matching_strategy.value}")

    def _load_all_sentences(self) -> None:
        """Load all sentences from treebank file (lazy loading)."""
        if self._sentence_count is not None:
            return  # Already loaded

        logger.debug(f"Loading all sentences from: {self.treebank_path}")

        try:
            with open(self.treebank_path, 'r', encoding=self.encoding) as f:
                content = f.read()

            # Split by sentence boundaries (SSF uses </Sentence> tags or blank lines)
            # For now, use simple blank line splitting
            sentences = []
            current_sentence = []

            for line in content.split('\n'):
                line = line.strip()
                if not line:  # Blank line = sentence boundary
                    if current_sentence:
                        sentences.append('\n'.join(current_sentence))
                        current_sentence = []
                else:
                    current_sentence.append(line)

            # Don't forget last sentence
            if current_sentence:
                sentences.append('\n'.join(current_sentence))

            self._sentence_count = len(sentences)
            logger.info(f"Loaded {self._sentence_count} sentences from treebank")

            # Parse and cache all sentences
            for idx, sent_text in enumerate(sentences):
                try:
                    root = self._reader.read_sentence_from_string(sent_text)
                    self._line_cache[idx] = root

                    # Cache by sentence ID if available
                    if root and root.id:
                        self._id_cache[root.id] = root

                    # Cache by normalized text
                    text = self._get_sentence_text(root)
                    if text:
                        normalized = self._normalize_text(text)
                        self._text_cache[normalized] = root

                except SSFParseException as e:
                    logger.warning(f"Failed to parse sentence {idx}: {e}")
                    self._line_cache[idx] = None

        except Exception as e:
            logger.error(f"Failed to load treebank: {e}", exc_info=True)
            raise

    def _get_sentence_text(self, root: Optional[SSFNode]) -> str:
        """Extract sentence text from SSF root node."""
        if root is None:
            return ""

        leaves = root.get_all_leaves()
        words = [leaf.lex_data for leaf in leaves if leaf.lex_data]
        return " ".join(words)

    def _normalize_text(self, text: str) -> str:
        """Normalize text for matching (lowercase, strip punctuation)."""
        # Remove punctuation and extra whitespace
        import re
        normalized = re.sub(r'[^\w\s]', '', text.lower())
        normalized = re.sub(r'\s+', ' ', normalized).strip()
        return normalized

    def get_sentence_by_line(self, line_number: int) -> Optional[SSFNode]:
        """
        Get sentence by line number (0-indexed).

        Args:
            line_number: Line number (0-indexed)

        Returns:
            SSF root node or None if not found
        """
        # Load all sentences if not already loaded
        if self._sentence_count is None:
            self._load_all_sentences()

        return self._line_cache.get(line_number)

    def get_sentence_by_id(self, sentence_id: str) -> Optional[SSFNode]:
        """
        Get sentence by sentence ID.

        Args:
            sentence_id: Sentence ID from SSF tags or metadata

        Returns:
            SSF root node or None if not found
        """
        # Load all sentences if not already loaded
        if self._sentence_count is None:
            self._load_all_sentences()

        return self._id_cache.get(sentence_id)

    def get_sentence_by_text(self, text: str) -> Optional[SSFNode]:
        """
        Get sentence by matching text content.

        Args:
            text: Sentence text to match

        Returns:
            SSF root node or None if not found
        """
        # Load all sentences if not already loaded
        if self._sentence_count is None:
            self._load_all_sentences()

        normalized = self._normalize_text(text)
        return self._text_cache.get(normalized)

    def get_sentence(
        self,
        line_number: Optional[int] = None,
        text: Optional[str] = None,
        sentence_id: Optional[str] = None,
    ) -> Optional[SSFNode]:
        """
        Get sentence using configured matching strategy or explicit parameters.

        Priority: line_number > sentence_id > text

        Args:
            line_number: Line number (0-indexed)
            text: Sentence text
            sentence_id: Sentence ID

        Returns:
            SSF root node or None if not found
        """
        # Try explicit parameters first
        if line_number is not None:
            return self.get_sentence_by_line(line_number)

        if sentence_id is not None:
            return self.get_sentence_by_id(sentence_id)

        if text is not None:
            return self.get_sentence_by_text(text)

        return None

    def get_sentence_count(self) -> int:
        """Get total number of sentences in treebank."""
        if self._sentence_count is None:
            self._load_all_sentences()
        return self._sentence_count or 0

    @staticmethod
    def create_plain_text_ssf(text: str, sentence_id: str = "1") -> Optional[SSFNode]:
        """
        Create SSF node from plain text (no linguistic structure).

        Useful when one side has treebank and other side is plain text.

        Args:
            text: Plain text sentence
            sentence_id: Sentence ID (default: "1")

        Returns:
            SSF root node with only leaf nodes (words)
        """
        if not _SSF_AVAILABLE:
            return None

        words = text.split()
        children = []

        for idx, word in enumerate(words, start=1):
            leaf = SSFNode.leaf(
                node_id=f"{sentence_id}.{idx}",
                lex_data=word,
                pos_tag="UNK",  # Unknown POS
                fs=None,
            )
            children.append(leaf)

        # Create root node
        root = SSFNode.builder() \
            .id(sentence_id) \
            .phrase_tag("S") \
            .children(*children) \
            .build()

        return root


def configure_ssf_api_path(path: Union[str, Path]) -> bool:
    """Configure an explicit BhaashikSSFPyAPI path at runtime."""
    global _SSF_AVAILABLE, SSFReader, SSFNode, SSFParseException

    _SSF_AVAILABLE = _setup_ssf_api_import(path)
    if _SSF_AVAILABLE:
        from bhaashik_ssf import (
            SSFReader as _SSFReader,
            SSFNode as _SSFNode,
            SSFParseException as _SSFParseException,
        )

        SSFReader = _SSFReader
        SSFNode = _SSFNode
        SSFParseException = _SSFParseException

    return _SSF_AVAILABLE


def is_ssf_available() -> bool:
    """Check if BhaashikSSFPyAPI is available."""
    return _SSF_AVAILABLE
