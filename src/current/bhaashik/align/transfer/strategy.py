"""
Alignment strategies for annotation transfer.

Defines how to handle different alignment patterns.
"""

from enum import Enum


class AlignmentStrategy(Enum):
    """
    Strategy for transferring annotations based on alignment pattern.

    Different alignment patterns require different transfer strategies:

    - DIRECT: 1-to-1 alignment (one source token → one target token)
      Strategy: Straightforward transfer of all annotations

    - ONE_TO_MANY: 1 source → N targets (e.g., synthetic language → analytic)
      Example: Hindi "खाया" (ate) → Bhojpuri "खा" (eat) + "इस" (past marker)
      Strategy: First token gets main annotation, others get derived

    - MANY_TO_ONE: N sources → 1 target (e.g., analytic → synthetic)
      Example: English "did" + "not" → French "ne...pas" contracted
      Strategy: Select primary source (content word priority)

    - UNALIGNED: No alignment (token not aligned)
      Strategy: Use default values (e.g., UPOS=X, deprel=dep)

    Usage:
        >>> strategy = AlignmentStrategy.DIRECT
        >>> if strategy == AlignmentStrategy.ONE_TO_MANY:
        ...     # Handle one-to-many case
    """

    DIRECT = "direct"
    ONE_TO_MANY = "one_to_many"
    MANY_TO_ONE = "many_to_one"
    UNALIGNED = "unaligned"

    def __str__(self) -> str:
        """String representation."""
        return self.value

    def __repr__(self) -> str:
        """Developer representation."""
        return f"AlignmentStrategy.{self.name}"
