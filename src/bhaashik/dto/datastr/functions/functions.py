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
