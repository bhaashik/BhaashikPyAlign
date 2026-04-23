try:
    from .awesome import AwesomeAlignWrapper
except ImportError:
    AwesomeAlignWrapper = None

try:
    from .fast import FastAlignWrapper
except ImportError:
    FastAlignWrapper = None

try:
    from .transformers import TransformersAlignWrapper
except ImportError:
    TransformersAlignWrapper = None

try:
    from .bilingual import BilingualTransformerWrapper
except ImportError:
    BilingualTransformerWrapper = None

__all__ = [
    "AwesomeAlignWrapper",
    "FastAlignWrapper",
    "TransformersAlignWrapper",
    "BilingualTransformerWrapper",
]
