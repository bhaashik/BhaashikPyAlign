"""Function type abstractions for generic operations on alignment data.

Provides Protocol-based type definitions for unary, binary, and ternary functions,
enabling flexible callback-based operations on alignment units.
"""

from .functions import (
    UnaryFunction,
    UnaryFunctionType,
    BinaryFunction,
    BinaryFunctionType,
    TernaryFunction,
    TernaryFunctionType,
)

__all__ = [
    "UnaryFunction",
    "UnaryFunctionType",
    "BinaryFunction",
    "BinaryFunctionType",
    "TernaryFunction",
    "TernaryFunctionType",
]
