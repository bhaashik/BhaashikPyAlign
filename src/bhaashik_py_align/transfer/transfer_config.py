"""
Transfer configuration for annotation transfer.

Controls which annotations to transfer and strategies to use.
"""

from dataclasses import dataclass
from typing import Optional


@dataclass
class TransferConfig:
    """
    Configuration for UD annotation transfer.

    Controls which linguistic annotations are transferred from source
    to target language, and strategies for handling various alignment types.

    Attributes:
        transfer_lemma: Transfer lemma annotations (default: True)
        transfer_upos: Transfer UPOS tags (default: True)
        transfer_xpos: Transfer XPOS tags (default: True)
        transfer_feats: Transfer morphological features (default: True)
        transfer_deprel: Transfer dependency relations (default: True)
        transfer_deps: Transfer enhanced dependencies (default: False)

        one_to_many_head_strategy: Strategy for one-to-many alignments
            - "first": First target token gets full annotation
            - "last": Last target token gets full annotation
            - "distribute": Distribute annotation across targets (default)

        many_to_one_priority: Priority for selecting source in many-to-one
            - "content": Prioritize content words over function words (default)
            - "first": Use first source token
            - "last": Use last source token

        default_upos: Default UPOS for unaligned tokens (default: "X")
        default_deprel: Default deprel for unaligned tokens (default: "dep")
        default_lemma_strategy: How to set lemma for unaligned tokens
            - "copy_form": Copy from form field, lowercased (default)
            - "underscore": Use "_"

    Example:
        >>> config = TransferConfig(
        ...     transfer_lemma=True,
        ...     transfer_upos=True,
        ...     many_to_one_priority="content"
        ... )
        >>> transfer = HeuristicTransfer(config)
    """

    # What to transfer
    transfer_lemma: bool = True
    transfer_upos: bool = True
    transfer_xpos: bool = True
    transfer_feats: bool = True
    transfer_deprel: bool = True
    transfer_deps: bool = False  # Enhanced dependencies (often incomplete)

    # Strategies for alignment types
    one_to_many_head_strategy: str = "distribute"  # "first", "last", "distribute"
    many_to_one_priority: str = "content"  # "content", "first", "last"

    # Defaults for unaligned tokens
    default_upos: str = "X"
    default_deprel: str = "dep"
    default_lemma_strategy: str = "copy_form"  # "copy_form", "underscore"

    def __post_init__(self):
        """Validate configuration values."""
        # Validate strategy values
        valid_one_to_many = {"first", "last", "distribute"}
        if self.one_to_many_head_strategy not in valid_one_to_many:
            raise ValueError(
                f"Invalid one_to_many_head_strategy: {self.one_to_many_head_strategy}. "
                f"Must be one of {valid_one_to_many}"
            )

        valid_many_to_one = {"content", "first", "last"}
        if self.many_to_one_priority not in valid_many_to_one:
            raise ValueError(
                f"Invalid many_to_one_priority: {self.many_to_one_priority}. "
                f"Must be one of {valid_many_to_one}"
            )

        valid_lemma_strategy = {"copy_form", "underscore"}
        if self.default_lemma_strategy not in valid_lemma_strategy:
            raise ValueError(
                f"Invalid default_lemma_strategy: {self.default_lemma_strategy}. "
                f"Must be one of {valid_lemma_strategy}"
            )

    def copy(self, **changes) -> 'TransferConfig':
        """
        Create a copy of the config with specified changes.

        Args:
            **changes: Fields to change

        Returns:
            New TransferConfig with changes applied

        Example:
            >>> config = TransferConfig()
            >>> config2 = config.copy(transfer_feats=False)
        """
        current_values = {
            'transfer_lemma': self.transfer_lemma,
            'transfer_upos': self.transfer_upos,
            'transfer_xpos': self.transfer_xpos,
            'transfer_feats': self.transfer_feats,
            'transfer_deprel': self.transfer_deprel,
            'transfer_deps': self.transfer_deps,
            'one_to_many_head_strategy': self.one_to_many_head_strategy,
            'many_to_one_priority': self.many_to_one_priority,
            'default_upos': self.default_upos,
            'default_deprel': self.default_deprel,
            'default_lemma_strategy': self.default_lemma_strategy,
        }
        current_values.update(changes)
        return TransferConfig(**current_values)
