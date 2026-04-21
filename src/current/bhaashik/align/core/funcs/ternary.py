"""
Ternary function interface for alignment operations.

Ported from Java BhaashikAlignmentAPI.
Used for deserialization operations requiring three parameters.
"""

from typing import Protocol, TypeVar, Callable

A = TypeVar('A')
B = TypeVar('B')
C = TypeVar('C')
R = TypeVar('R')


class TernaryFunction(Protocol[A, B, C, R]):
    """
    A functional interface for three-argument functions.

    This is a protocol (structural type) that any callable with three
    arguments can satisfy. Used primarily for deserialization operations.

    Type Parameters:
        A: First argument type
        B: Second argument type
        C: Third argument type
        R: Return type
    """

    def __call__(self, a: A, b: B, c: C) -> R:
        """
        Apply the function to three arguments.

        Args:
            a: The first input argument
            b: The second input argument
            c: The third input argument

        Returns:
            The result of applying the function
        """
        ...


# Type alias for convenience
TernaryFunctionType = Callable[[A, B, C], R]
