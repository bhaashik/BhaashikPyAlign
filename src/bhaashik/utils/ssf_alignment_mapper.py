"""
SSF to alignment index mapper.

Maps between SSF tree leaf nodes and alignment token indices, handling
tokenization mismatches and multi-word tokens.
"""

import logging
from typing import Dict, List, Optional, Tuple

from .treebank_loader import SSFNode, is_ssf_available

logger = logging.getLogger(__name__)


class SSFAlignmentMapper:
    """
    Maps SSF tree leaf nodes to alignment token indices.

    Handles:
    - Tokenization mismatches (SSF may tokenize differently)
    - Multi-word tokens vs single tokens
    - One-to-one and many-to-one mappings

    Args:
        ssf_root: SSF root node
        alignment_sentence: Alignment sentence (space-separated tokens)

    Example:
        >>> root = loader.get_sentence(0)
        >>> mapper = SSFAlignmentMapper(root, "राम ने खाना खाया")
        >>> idx = mapper.get_alignment_index("1.2")  # SSF node ID
        >>> nodes = mapper.get_ssf_nodes_for_index(1)  # alignment index
    """

    def __init__(self, ssf_root: Optional[SSFNode], alignment_sentence: str):
        """Initialize mapper between SSF and alignment indices."""
        if not is_ssf_available():
            raise ImportError("BhaashikSSFPyAPI required for SSF alignment mapping")

        self.ssf_root = ssf_root
        self.alignment_tokens = alignment_sentence.split()

        # Mappings
        self._ssf_to_align: Dict[str, int] = {}  # SSF node ID -> alignment index
        self._align_to_ssf: Dict[int, List[str]] = {}  # alignment index -> list of SSF node IDs

        # Build mappings
        self._build_mappings()

    def _build_mappings(self) -> None:
        """
        Build bidirectional mappings between SSF nodes and alignment indices.

        Strategy:
        1. Get SSF leaf nodes (words)
        2. Match by position (sequential mapping)
        3. Handle special cases (compounds, multi-word expressions)
        """
        if self.ssf_root is None:
            logger.warning("SSF root is None, cannot build mappings")
            return

        # Get all leaf nodes from SSF tree
        leaves = self.ssf_root.get_all_leaves()
        ssf_words = [(leaf.id, leaf.lex_data) for leaf in leaves if leaf.lex_data]

        logger.debug(f"SSF leaves: {len(ssf_words)}, Alignment tokens: {len(self.alignment_tokens)}")

        # Case 1: Equal length - simple sequential mapping
        if len(ssf_words) == len(self.alignment_tokens):
            self._build_one_to_one_mapping(ssf_words)
            return

        # Case 2: Different lengths - try fuzzy matching
        if len(ssf_words) != len(self.alignment_tokens):
            logger.debug(f"Token count mismatch: SSF={len(ssf_words)}, Align={len(self.alignment_tokens)}")
            self._build_fuzzy_mapping(ssf_words)

    def _build_one_to_one_mapping(self, ssf_words: List[Tuple[str, str]]) -> None:
        """Build simple one-to-one mapping when token counts match."""
        for align_idx, (ssf_id, ssf_word) in enumerate(ssf_words):
            self._ssf_to_align[ssf_id] = align_idx
            if align_idx not in self._align_to_ssf:
                self._align_to_ssf[align_idx] = []
            self._align_to_ssf[align_idx].append(ssf_id)

        logger.debug(f"Built one-to-one mapping for {len(ssf_words)} tokens")

    def _build_fuzzy_mapping(self, ssf_words: List[Tuple[str, str]]) -> None:
        """
        Build fuzzy mapping when token counts don't match.

        Handles:
        - SSF has more tokens (compounds split in SSF)
        - SSF has fewer tokens (multi-word expressions in SSF)
        """
        ssf_idx = 0
        align_idx = 0

        while ssf_idx < len(ssf_words) and align_idx < len(self.alignment_tokens):
            ssf_id, ssf_word = ssf_words[ssf_idx]
            align_word = self.alignment_tokens[align_idx]

            # Try exact match
            if ssf_word == align_word:
                # Exact match - map them
                self._ssf_to_align[ssf_id] = align_idx
                if align_idx not in self._align_to_ssf:
                    self._align_to_ssf[align_idx] = []
                self._align_to_ssf[align_idx].append(ssf_id)

                ssf_idx += 1
                align_idx += 1

            # Try prefix match (SSF token is prefix of alignment token)
            elif align_word.startswith(ssf_word):
                # SSF has more fine-grained tokenization
                # Map multiple SSF tokens to one alignment token
                self._ssf_to_align[ssf_id] = align_idx
                if align_idx not in self._align_to_ssf:
                    self._align_to_ssf[align_idx] = []
                self._align_to_ssf[align_idx].append(ssf_id)

                ssf_idx += 1
                # Don't increment align_idx yet - might have more SSF tokens

            # Try combining SSF tokens
            elif ssf_idx + 1 < len(ssf_words):
                next_ssf_id, next_ssf_word = ssf_words[ssf_idx + 1]
                combined = ssf_word + next_ssf_word

                if combined == align_word:
                    # Two SSF tokens map to one alignment token
                    self._ssf_to_align[ssf_id] = align_idx
                    self._ssf_to_align[next_ssf_id] = align_idx

                    if align_idx not in self._align_to_ssf:
                        self._align_to_ssf[align_idx] = []
                    self._align_to_ssf[align_idx].extend([ssf_id, next_ssf_id])

                    ssf_idx += 2
                    align_idx += 1
                else:
                    # No match - just advance both (best effort)
                    self._ssf_to_align[ssf_id] = align_idx
                    if align_idx not in self._align_to_ssf:
                        self._align_to_ssf[align_idx] = []
                    self._align_to_ssf[align_idx].append(ssf_id)

                    ssf_idx += 1
                    align_idx += 1
            else:
                # Last token - map it
                self._ssf_to_align[ssf_id] = align_idx
                if align_idx not in self._align_to_ssf:
                    self._align_to_ssf[align_idx] = []
                self._align_to_ssf[align_idx].append(ssf_id)

                ssf_idx += 1
                align_idx += 1

        # Handle remaining SSF tokens (map to last alignment index)
        last_align_idx = len(self.alignment_tokens) - 1
        while ssf_idx < len(ssf_words):
            ssf_id, _ = ssf_words[ssf_idx]
            self._ssf_to_align[ssf_id] = last_align_idx
            if last_align_idx not in self._align_to_ssf:
                self._align_to_ssf[last_align_idx] = []
            self._align_to_ssf[last_align_idx].append(ssf_id)
            ssf_idx += 1

        logger.debug(f"Built fuzzy mapping: {len(self._ssf_to_align)} SSF->align, "
                    f"{len(self._align_to_ssf)} align->SSF")

    def get_alignment_index(self, ssf_node_id: str) -> Optional[int]:
        """
        Get alignment index for SSF node ID.

        Args:
            ssf_node_id: SSF node ID (e.g., "1.2", "1.3.1")

        Returns:
            Alignment token index (0-based) or None if not found
        """
        return self._ssf_to_align.get(ssf_node_id)

    def get_ssf_nodes_for_index(self, alignment_idx: int) -> List[str]:
        """
        Get SSF node IDs corresponding to alignment index.

        Handles many-to-one mapping (multiple SSF nodes to one alignment token).

        Args:
            alignment_idx: Alignment token index (0-based)

        Returns:
            List of SSF node IDs (may be empty)
        """
        return self._align_to_ssf.get(alignment_idx, [])

    def get_all_ssf_node_ids(self) -> List[str]:
        """Get all SSF node IDs that have alignment mappings."""
        return list(self._ssf_to_align.keys())

    def get_alignment_token_count(self) -> int:
        """Get number of alignment tokens."""
        return len(self.alignment_tokens)

    def get_ssf_node_count(self) -> int:
        """Get number of mapped SSF nodes."""
        return len(self._ssf_to_align)

    def has_mapping_for_ssf_node(self, ssf_node_id: str) -> bool:
        """Check if SSF node has alignment mapping."""
        return ssf_node_id in self._ssf_to_align

    def has_mapping_for_alignment_index(self, alignment_idx: int) -> bool:
        """Check if alignment index has SSF mapping."""
        return alignment_idx in self._align_to_ssf

    def __repr__(self) -> str:
        """String representation."""
        return (f"SSFAlignmentMapper("
                f"ssf_nodes={self.get_ssf_node_count()}, "
                f"align_tokens={self.get_alignment_token_count()})")
