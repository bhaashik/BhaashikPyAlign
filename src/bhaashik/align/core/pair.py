"""
Generic pair container for bidirectional alignments.

Ported from Java BhaashikAlignmentAPI.
"""

from typing import Generic, TypeVar, Optional
import copy

S = TypeVar('S')
T = TypeVar('T')


class Pair(Generic[S, T]):
    """
    A generic pair container that holds two values of potentially different types.

    Used throughout the alignment API for representing bidirectional relationships.

    Type Parameters:
        S: Type of the first element
        T: Type of the second element
    """

    def __init__(self, first: Optional[S] = None, second: Optional[T] = None):
        """
        Initialize a Pair with optional first and second values.

        Args:
            first: The first element (default: None)
            second: The second element (default: None)
        """
        self._first = first if first is not None else self._get_default_first()
        self._second = second if second is not None else self._get_default_second()

    def _get_default_first(self) -> Optional[S]:
        """
        Get default value for first element. Override in subclasses for custom defaults.

        Returns:
            None by default
        """
        return None

    def _get_default_second(self) -> Optional[T]:
        """
        Get default value for second element. Override in subclasses for custom defaults.

        Returns:
            None by default
        """
        return None

    @property
    def first(self) -> Optional[S]:
        """Get the first element."""
        return self._first

    @first.setter
    def first(self, value: S) -> None:
        """Set the first element."""
        self._first = value

    @property
    def second(self) -> Optional[T]:
        """Get the second element."""
        return self._second

    @second.setter
    def second(self, value: T) -> None:
        """Set the second element."""
        self._second = value

    def __eq__(self, other: object) -> bool:
        """
        Check equality with another Pair.

        Args:
            other: Object to compare with

        Returns:
            True if both elements are equal, False otherwise
        """
        if self is other:
            return True

        if not isinstance(other, Pair):
            return False

        return self._first == other._first and self._second == other._second

    def __hash__(self) -> int:
        """
        Compute hash code for the pair.

        Returns:
            Hash value based on both elements
        """
        return hash((self._first, self._second))

    def __str__(self) -> str:
        """
        String representation of the pair.

        Returns:
            String in format "(first, second)"
        """
        return f"({self._first}, {self._second})"

    def __repr__(self) -> str:
        """
        Developer-friendly representation.

        Returns:
            String showing class name and values
        """
        return f"Pair({self._first!r}, {self._second!r})"

    def __copy__(self) -> 'Pair[S, T]':
        """
        Create a shallow copy of the pair.

        Returns:
            New Pair instance with same values
        """
        return Pair(self._first, self._second)

    def __deepcopy__(self, memo: dict) -> 'Pair[S, T]':
        """
        Create a deep copy of the pair.

        Args:
            memo: Dictionary of already copied objects

        Returns:
            New Pair instance with deep-copied values
        """
        return Pair(
            copy.deepcopy(self._first, memo),
            copy.deepcopy(self._second, memo)
        )

    def clone(self) -> 'Pair[S, T]':
        """
        Clone the pair (creates a shallow copy).

        This method maintains compatibility with the Java API.

        Returns:
            New Pair instance with same values
        """
        return copy.copy(self)
