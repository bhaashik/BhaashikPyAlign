"""
Simple alignment block extension built on top of AlignmentDataStructure.

This mirrors the Java AlignmentBlock class and provides a concrete, typed
container for higher-level alignment groupings (phrases, paragraphs, etc.).
"""

from typing import Generic, Optional, TypeVar

from .alignment_data_structure import AlignmentDataStructure
from .alignment_ds_metadata import AlignmentDSMetaData

S = TypeVar("S")  # Source linguistic unit type
T = TypeVar("T")  # Target linguistic unit type
U = TypeVar("U")  # Source units container type
V = TypeVar("V")  # Target units container type


class AlignmentBlock(AlignmentDataStructure[S, T, U, V], Generic[S, T, U, V]):
    """
    Represents a generic alignment block for linguistic units.

    No new behavior beyond AlignmentDataStructure is required; this class
    exists to provide a clearer domain-level name and parity with the Java API.
    """

    def __init__(
        self,
        src_to_tgt_metadata: Optional[AlignmentDSMetaData[S, T, U, V]] = None,
        tgt_to_src_metadata: Optional[AlignmentDSMetaData[S, T, U, V]] = None,
        source_units_container: Optional[U] = None,
        target_units_container: Optional[V] = None,
    ):
        super().__init__(
            src_to_tgt_metadata,
            tgt_to_src_metadata,
            source_units_container,
            target_units_container,
        )
