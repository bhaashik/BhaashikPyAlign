"""
Metadata storage for AlignmentDataStructure generic types.

Ported from Java BhaashikAlignmentAPI.
"""

from typing import TypeVar, Generic, Type, Optional
from dataclasses import dataclass, field

S = TypeVar('S')
T = TypeVar('T')
U = TypeVar('U')
V = TypeVar('V')


@dataclass
class AlignmentDSMetaData(Generic[S, T, U, V]):
    """
    Stores generic type information for alignment data structures.

    This class maintains runtime type information for the four generic parameters
    used in AlignmentDataStructure.

    Type Parameters:
        S: Type of source linguistic unit
        T: Type of target linguistic unit
        U: Type of source units container
        V: Type of target units container
    """

    generic_type_s: Type[S] = field(default=object)
    generic_type_t: Type[T] = field(default=object)
    generic_type_u: Type[U] = field(default=object)
    generic_type_v: Type[V] = field(default=object)

    def make_copy(self, from_metadata: 'AlignmentDSMetaData[S, T, U, V]') -> None:
        """
        Copy metadata from another AlignmentDSMetaData instance.

        Args:
            from_metadata: Source metadata to copy from
        """
        if from_metadata is not None:
            self.generic_type_s = from_metadata.generic_type_s
            self.generic_type_t = from_metadata.generic_type_t
            self.generic_type_u = from_metadata.generic_type_u
            self.generic_type_v = from_metadata.generic_type_v
