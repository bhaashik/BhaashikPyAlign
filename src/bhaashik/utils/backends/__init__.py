"""Alignment backend implementations.

Provides multiple neural and statistical alignment models:
- awesome: Multilingual BERT-based alignment via awesome-align
- transformers: Support for any HuggingFace BERT-family model
- fast_align: Statistical word alignment via fast_align binary
"""

from .awesome import AwesomeAlignWrapper
from .transformers import TransformersAlignWrapper
from .fast_align import FastAlignWrapper

__all__ = [
    "AwesomeAlignWrapper",
    "TransformersAlignWrapper",
    "FastAlignWrapper",
]
