"""
Binary function interface for alignment operations.

Ported from Java BhaashikAlignmentAPI.
"""

from typing import Protocol, TypeVar, Callable

A = TypeVar('A')
B = TypeVar('B')
R = TypeVar('R')


class BinaryFunction(Protocol[A, B, R]):
    """
    A functional interface for two-argument functions.

    This is a protocol (structural type) that any callable with two
    arguments can satisfy.

    Type Parameters:
        A: First argument type
        B: Second argument type
        R: Return type
    """

    def __call__(self, a: A, b: B) -> R:
        """
        Apply the function to two arguments.

        Args:
            a: The first input argument
            b: The second input argument

        Returns:
            The result of applying the function
        """
        ...


# Type alias for convenience
BinaryFunctionType = Callable[[A, B], R]
