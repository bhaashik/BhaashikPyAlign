"""
Annotation transfer module.

Transfers UD annotations from high-resource to low-resource languages
using word alignments and heuristics.

Main components:
- TransferConfig: Configuration for what to transfer and strategies
- AlignmentStrategy: Enum for alignment patterns (DIRECT, ONE_TO_MANY, etc.)
- HeuristicTransfer: Core transfer engine

Example usage:
    >>> from bhaashik_py_align import (
    ...     HeuristicTransfer, TransferConfig,
    ...     CoNLLUParser, WordAlignedSentenceStringPair
    ... )
    >>>
    >>> # Load data
    >>> parser = CoNLLUParser()
    >>> source_sent = parser.parse_file("hindi.conllu")[0]
    >>> target_sent = parser.parse_file("bhojpuri.conllu")[0]
    >>> alignment = ...  # WordAlignedSentenceStringPair from alignment
    >>>
    >>> # Configure transfer
    >>> config = TransferConfig(
    ...     transfer_lemma=True,
    ...     transfer_upos=True,
    ...     many_to_one_priority="content"
    ... )
    >>>
    >>> # Transfer annotations
    >>> transfer = HeuristicTransfer(config)
    >>> transferred = transfer.transfer_sentence(source_sent, target_sent, alignment)
    >>>
    >>> # Check statistics
    >>> stats = transfer.get_statistics()
    >>> print(f"Direct transfers: {stats['direct_transfers']}")
"""

from .transfer_config import TransferConfig
from .alignment_strategy import AlignmentStrategy
from .heuristic_transfer import HeuristicTransfer

__all__ = [
    'TransferConfig',
    'AlignmentStrategy',
    'HeuristicTransfer',
]
