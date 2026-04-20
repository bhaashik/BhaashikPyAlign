"""
Heuristic-based annotation transfer engine.

Transfers UD annotations from source to target language using word alignments.
"""

import logging
from typing import Dict, List, Optional, Set
from ..dto.datastr.conllu import CoNLLUToken, CoNLLUSentence
from ..dto.datastr.word_aligned_sentence_string_pair import WordAlignedSentenceStringPair
from .transfer_config import TransferConfig
from .alignment_strategy import AlignmentStrategy

logger = logging.getLogger(__name__)


class HeuristicTransfer:
    """
    Transfer UD annotations using word alignments and heuristics.

    Supports four alignment strategies:
    - Direct (1-to-1): Straightforward transfer
    - One-to-many (1 source → N targets): Distribute or use first/last
    - Many-to-one (N sources → 1 target): Select primary source
    - Unaligned: Use defaults

    Example:
        >>> config = TransferConfig(many_to_one_priority="content")
        >>> transfer = HeuristicTransfer(config)
        >>> transferred = transfer.transfer_sentence(
        ...     source_sent,
        ...     target_sent,
        ...     alignment
        ... )
    """

    def __init__(self, config: Optional[TransferConfig] = None):
        """
        Initialize transfer engine.

        Args:
            config: Transfer configuration (uses defaults if None)
        """
        self.config = config or TransferConfig()

        # Statistics
        self.stats = {
            'total_sentences': 0,
            'total_tokens': 0,
            'direct_transfers': 0,
            'one_to_many': 0,
            'many_to_one': 0,
            'unaligned': 0,
        }

    def transfer_sentence(
        self,
        source_sentence: CoNLLUSentence,
        target_sentence: CoNLLUSentence,
        alignment: WordAlignedSentenceStringPair,
    ) -> CoNLLUSentence:
        """
        Transfer annotations from source to target sentence.

        Process:
        1. Determine alignment strategy for each target token
        2. Transfer token-level annotations (UPOS, feats, etc.)
        3. Transfer and adjust dependency heads

        Args:
            source_sentence: Source sentence with UD annotations
            target_sentence: Target sentence (may have partial annotations)
            alignment: Word alignment between sentences

        Returns:
            New CoNLLUSentence with transferred annotations
        """
        self.stats['total_sentences'] += 1

        # Get regular tokens (exclude multiword entries)
        source_tokens = source_sentence.get_regular_tokens()
        target_tokens = target_sentence.get_regular_tokens()

        self.stats['total_tokens'] += len(target_tokens)

        # Create source token map (1-indexed)
        source_token_map = {i + 1: token for i, token in enumerate(source_tokens)}

        # Build reverse alignment: target_idx -> [source_indices]
        reverse_alignment = self._build_reverse_alignment(alignment, len(target_tokens))

        # Create new sentence for output
        transferred = CoNLLUSentence()

        # Copy metadata
        for key, value in target_sentence.metadata.items():
            transferred.add_metadata(key, value)

        # Add annotation source metadata
        transferred.add_metadata('annotation_source', 'transferred')

        # First pass: Transfer token annotations
        for target_idx, target_token in enumerate(target_tokens, start=1):
            source_indices = reverse_alignment.get(target_idx, [])

            # Determine alignment strategy
            strategy = self._determine_strategy(source_indices, target_idx, reverse_alignment)

            # Transfer annotations
            transferred_token = self._transfer_token_annotations(
                target_token,
                source_indices,
                source_token_map,
                alignment,
                strategy,
                target_idx
            )

            transferred.add_token(transferred_token)

            # Update statistics
            if strategy == AlignmentStrategy.DIRECT:
                self.stats['direct_transfers'] += 1
            elif strategy == AlignmentStrategy.ONE_TO_MANY:
                self.stats['one_to_many'] += 1
            elif strategy == AlignmentStrategy.MANY_TO_ONE:
                self.stats['many_to_one'] += 1
            elif strategy == AlignmentStrategy.UNALIGNED:
                self.stats['unaligned'] += 1

        # Second pass: Transfer and adjust dependency heads
        self._transfer_dependency_heads(
            transferred,
            source_sentence,
            alignment,
            reverse_alignment
        )

        return transferred

    def _build_reverse_alignment(
        self,
        alignment: WordAlignedSentenceStringPair,
        target_length: int
    ) -> Dict[int, List[int]]:
        """
        Build reverse alignment mapping: target_idx -> [source_indices].

        Args:
            alignment: Forward alignment (source → target)
            target_length: Number of target tokens

        Returns:
            Dictionary mapping target indices (1-based) to lists of source indices (1-based)
        """
        reverse = {i: [] for i in range(1, target_length + 1)}

        # Use get_aligned_sources which already provides reverse mapping
        # Note: get_aligned_sources expects 1-based target index
        for tgt_idx_1based in range(1, target_length + 1):
            aligned_sources = alignment.get_aligned_sources(tgt_idx_1based)
            if aligned_sources:
                # aligned_sources contains 0-based source indices
                for src_idx_0based in aligned_sources:
                    src_idx_1based = src_idx_0based + 1
                    reverse[tgt_idx_1based].append(src_idx_1based)

        return reverse

    def _determine_strategy(
        self,
        source_indices: List[int],
        target_idx: int,
        reverse_alignment: Dict[int, List[int]]
    ) -> AlignmentStrategy:
        """
        Determine alignment strategy for a target token.

        Args:
            source_indices: List of source indices aligned to this target
            target_idx: Target token index
            reverse_alignment: Full reverse alignment map

        Returns:
            AlignmentStrategy
        """
        if not source_indices:
            return AlignmentStrategy.UNALIGNED

        if len(source_indices) == 1:
            # Check if this is one-to-many (one source aligned to multiple targets)
            source_idx = source_indices[0]

            # Count how many targets this source is aligned to
            targets_for_this_source = []
            for tgt_idx, src_list in reverse_alignment.items():
                if source_idx in src_list:
                    targets_for_this_source.append(tgt_idx)

            if len(targets_for_this_source) > 1:
                return AlignmentStrategy.ONE_TO_MANY
            else:
                return AlignmentStrategy.DIRECT

        else:
            # Multiple sources aligned to this target
            return AlignmentStrategy.MANY_TO_ONE

    def _transfer_token_annotations(
        self,
        target_token: CoNLLUToken,
        source_indices: List[int],
        source_token_map: Dict[int, CoNLLUToken],
        alignment: WordAlignedSentenceStringPair,
        strategy: AlignmentStrategy,
        target_idx: int
    ) -> CoNLLUToken:
        """
        Transfer annotations to a single target token.

        Args:
            target_token: Original target token
            source_indices: List of aligned source token indices (1-based)
            source_token_map: Mapping of source indices to tokens
            alignment: Word alignment
            strategy: Alignment strategy for this token
            target_idx: Target token index (1-based)

        Returns:
            New CoNLLUToken with transferred annotations
        """
        # Create new token starting from target
        new_token = CoNLLUToken(
            id=target_token.id,
            form=target_token.form,
            lemma=target_token.lemma,
            upos=target_token.upos,
            xpos=target_token.xpos,
            feats=target_token.feats,
            head=target_token.head,
            deprel=target_token.deprel,
            deps=target_token.deps,
            misc=target_token.misc
        )

        if strategy == AlignmentStrategy.UNALIGNED:
            # Use default values for unaligned tokens
            new_token.upos = self.config.default_upos
            new_token.deprel = self.config.default_deprel
            if self.config.default_lemma_strategy == "copy_form":
                new_token.lemma = new_token.form.lower()
            else:
                new_token.lemma = "_"
            new_token.xpos = "_"
            new_token.feats = "_"

        elif strategy == AlignmentStrategy.DIRECT:
            # Direct 1-to-1 transfer
            source_idx = source_indices[0]
            if source_idx in source_token_map:
                source_token = source_token_map[source_idx]
                self._copy_annotations(new_token, source_token)
            else:
                logger.warning(f"Source index {source_idx} not in token map")
                # Fall back to unaligned defaults
                new_token.upos = self.config.default_upos
                new_token.deprel = self.config.default_deprel

        elif strategy == AlignmentStrategy.ONE_TO_MANY:
            # One source token aligned to multiple target tokens
            source_idx = source_indices[0]
            if source_idx not in source_token_map:
                logger.warning(f"Source index {source_idx} not in token map")
                new_token.upos = self.config.default_upos
                new_token.deprel = self.config.default_deprel
            else:
                source_token = source_token_map[source_idx]

                # Find all targets aligned to this source
                # Query using 0-based index
                aligned_targets = alignment.get_aligned_targets(source_idx - 1)
                if aligned_targets:
                    # aligned_targets are already in correct format from alignment
                    aligned_targets_1based = sorted(aligned_targets)

                    # Determine position in the aligned group
                    try:
                        position = aligned_targets_1based.index(target_idx)
                    except ValueError:
                        position = 0

                    if position == 0 or self.config.one_to_many_head_strategy == "first":
                        # First token gets full annotation
                        self._copy_annotations(new_token, source_token)
                    elif self.config.one_to_many_head_strategy == "last" and position == len(aligned_targets_1based) - 1:
                        # Last token gets full annotation
                        self._copy_annotations(new_token, source_token)
                    else:
                        # Other tokens get derived annotations
                        self._copy_annotations(new_token, source_token)
                        # Adjust deprel for non-first tokens
                        if source_token.upos in ["NOUN", "PROPN", "NUM"]:
                            new_token.deprel = "flat" if source_token.upos == "PROPN" else "compound"
                        elif source_token.upos in ["ADP", "SCONJ", "CCONJ", "PART"]:
                            new_token.deprel = "fixed"
                else:
                    # Couldn't find aligned targets, just copy
                    self._copy_annotations(new_token, source_token)

        elif strategy == AlignmentStrategy.MANY_TO_ONE:
            # Multiple source tokens aligned to one target token
            source_token = self._select_primary_source(
                source_indices,
                source_token_map,
                self.config.many_to_one_priority
            )
            if source_token:
                self._copy_annotations(new_token, source_token)
            else:
                # No valid source found, use defaults
                new_token.upos = self.config.default_upos
                new_token.deprel = self.config.default_deprel
                new_token.lemma = new_token.form.lower()
                new_token.xpos = "_"
                new_token.feats = "_"

        return new_token

    def _copy_annotations(self, target: CoNLLUToken, source: CoNLLUToken) -> None:
        """
        Copy annotations from source to target based on config.

        Args:
            target: Target token to receive annotations (modified in place)
            source: Source token to copy from
        """
        if self.config.transfer_lemma:
            target.lemma = source.lemma
        if self.config.transfer_upos:
            target.upos = source.upos
        if self.config.transfer_xpos:
            target.xpos = source.xpos
        if self.config.transfer_feats:
            target.feats = source.feats
        if self.config.transfer_deprel:
            target.deprel = source.deprel
        if self.config.transfer_deps:
            target.deps = source.deps

    def _select_primary_source(
        self,
        source_indices: List[int],
        source_token_map: Dict[int, CoNLLUToken],
        priority: str
    ) -> Optional[CoNLLUToken]:
        """
        Select primary source token when multiple sources align to one target.

        Args:
            source_indices: List of source token indices (1-based)
            source_token_map: Mapping of indices to tokens
            priority: Priority strategy ("content", "first", "last")

        Returns:
            Selected source token, or None if no valid indices
        """
        # Filter to valid indices
        valid_indices = [idx for idx in source_indices if idx in source_token_map]

        if not valid_indices:
            logger.warning(f"No valid source indices from {source_indices}")
            return None

        if priority == "first":
            return source_token_map[min(valid_indices)]
        elif priority == "last":
            return source_token_map[max(valid_indices)]
        else:  # "content"
            # Prioritize content words over function words
            content_pos = {"NOUN", "VERB", "ADJ", "ADV", "PROPN", "NUM"}
            content_tokens = [
                source_token_map[idx] for idx in valid_indices
                if source_token_map[idx].upos in content_pos
            ]
            if content_tokens:
                # Return first content word
                return content_tokens[0]
            else:
                # No content words, return first
                return source_token_map[min(valid_indices)]

    def _transfer_dependency_heads(
        self,
        target_sentence: CoNLLUSentence,
        source_sentence: CoNLLUSentence,
        alignment: WordAlignedSentenceStringPair,
        reverse_alignment: Dict[int, List[int]]
    ) -> None:
        """
        Transfer and adjust dependency head relations.

        This is done in a second pass after all token annotations are transferred.

        Args:
            target_sentence: Target sentence (modified in place)
            source_sentence: Source sentence with original annotations
            alignment: Word alignment
            reverse_alignment: Reverse alignment mapping
        """
        source_tokens = source_sentence.get_regular_tokens()
        target_tokens = target_sentence.get_regular_tokens()

        for target_idx, target_token in enumerate(target_tokens, start=1):
            source_indices = reverse_alignment.get(target_idx, [])

            if not source_indices:
                # Unaligned: attach to root
                target_token.head = "0"
                target_token.deprel = self.config.default_deprel
                continue

            # Get primary source token (first one)
            primary_source_idx = source_indices[0]
            if primary_source_idx <= len(source_tokens):
                source_token = source_tokens[primary_source_idx - 1]

                # Get source head
                try:
                    source_head_idx = int(source_token.head)
                except (ValueError, AttributeError):
                    target_token.head = "0"
                    continue

                if source_head_idx == 0:
                    # Source is root, target should be root too
                    target_token.head = "0"
                else:
                    # Find target token(s) aligned to source head
                    # get_aligned_targets expects 0-based source index and returns 1-based target indices
                    aligned_head_targets = alignment.get_aligned_targets(source_head_idx - 1)

                    if aligned_head_targets:
                        # aligned_head_targets contains 1-based target indices, use directly
                        target_token.head = str(aligned_head_targets[0])
                    else:
                        # Source head has no aligned target, attach to root
                        target_token.head = "0"

    def get_statistics(self) -> Dict[str, int]:
        """Get transfer statistics."""
        return self.stats.copy()

    def reset_statistics(self) -> None:
        """Reset transfer statistics."""
        self.stats = {
            'total_sentences': 0,
            'total_tokens': 0,
            'direct_transfers': 0,
            'one_to_many': 0,
            'many_to_one': 0,
            'unaligned': 0,
        }
