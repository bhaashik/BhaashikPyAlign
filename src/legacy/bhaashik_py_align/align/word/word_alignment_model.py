"""Word alignment model backends."""

from enum import Enum


class WordAlignmentModel(str, Enum):
    """Supported word alignment backends.

    awesome
        Neural alignment via the ``awesome-align`` pip package (fast, high quality,
        limited to BERT-family models in its hardcoded list).  Falls back to
        ``TransformersAlignWrapper`` for models not in the list.

    fast
        Statistical IBM-model alignment via the external ``fast_align`` binary.
        Requires ``fast_align`` compiled and available on PATH or passed via
        ``--fast-align-bin``.

    transformer
        Neural alignment using a BilingualEmbeddings-trained NMT + AlignmentLayer
        checkpoint (Song et al. 2020 "Towards Better Word Alignment in Transformer").
        Requires the ``bilingual-embeddings`` package installed from source and a
        checkpoint produced by ``be-train``.  Pass ``--checkpoint <dir>`` and
        optionally ``--align-layer-checkpoint <path>``.
    """

    AWESOME_ALIGN = "awesome"
    FAST_ALIGN = "fast"
    TRANSFORMER_ALIGN = "transformer"
