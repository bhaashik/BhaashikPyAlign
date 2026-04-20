"""
Unary function interface for alignment operations.

Ported from Java BhaashikAlignmentAPI.
"""

from typing import Protocol, TypeVar, Callable

A = TypeVar('A')
R = TypeVar('R')


class UnaryFunction(Protocol[A, R]):
    """
    A functional interface for single-argument functions.

    This is a protocol (structural type) that any callable with a single
    argument can satisfy.

    Type Parameters:
        A: Argument type
        R: Return type
    """

    def __call__(self, a: A) -> R:
        """
        Apply the function to the argument.

        Args:
            a: The input argument

        Returns:
            The result of applying the function
        """
        ...


# Type alias for convenience
UnaryFunctionType = Callable[[A], R]
