"""
BilingualTransformerWrapper — word alignment using a BilingualEmbeddings-trained
Song et al. (2020) NMT + AlignmentLayer checkpoint.

Requires the ``bilingual-embeddings`` package to be installed (not on PyPI;
install from source: ``pip install -e /path/to/BilingualEmbeddings``).

The checkpoint is produced by the ``be-train`` pipeline in BilingualEmbeddings:

    be-train \\
        --corpus-src NLLB.mai --corpus-tgt NLLB.hi \\
        --use-parallel-for-training \\
        --pair mai-hin --phase all --device cuda

After training the checkpoint layout is::

    models/{pair}/
        dapt/        — NMT EncoderDecoderModel checkpoint (--phase pretrain output)
        nmt/         — NMT EncoderDecoderModel fine-tuned on parallel data
        align/       — NMT checkpoint + alignment_layer.pt + alignment_layer.json

Pass ``--checkpoint models/{pair}/align`` and optionally
``--align-layer-checkpoint models/{pair}/align/alignment_layer.pt``.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, List, Optional, Tuple

if TYPE_CHECKING:
    pass

from ..dto.datastr.word_aligned_sentence_string_pair import WordAlignedSentenceStringPair


def _pharaoh_to_giza(
    sent_src: List[str],
    sent_tgt: List[str],
    pairs: List[Tuple[int, int]],
    position: int,
    score: float = 1.0,
) -> WordAlignedSentenceStringPair:
    """Convert Pharaoh index pairs to a ``WordAlignedSentenceStringPair``."""
    src_len, tgt_len = len(sent_src), len(sent_tgt)

    tgt_to_src: dict[int, List[int]] = {i: [] for i in range(tgt_len)}
    for src_idx, tgt_idx in pairs:
        if 0 <= src_idx < src_len and 0 <= tgt_idx < tgt_len:
            tgt_to_src[tgt_idx].append(src_idx)

    metadata = (
        f"# Sentence pair ({position}) source length {src_len} "
        f"target length {tgt_len} alignment score : {score:.6f}"
    )
    src_line = " ".join(sent_src)

    tgt_parts: List[str] = []
    for tgt_idx in range(tgt_len):
        word = sent_tgt[tgt_idx]
        src_indices = sorted(tgt_to_src[tgt_idx])
        if src_indices:
            indices_str = " ".join(str(i) for i in src_indices)
            tgt_parts.append(f"{word} ({{ {indices_str} }})")
        else:
            tgt_parts.append(f"{word} ({{ }})")

    tgt_line = " ".join(tgt_parts)
    return WordAlignedSentenceStringPair(metadata, src_line, tgt_line)


class BilingualTransformerWrapper:
    """Word aligner backed by a BilingualEmbeddings Song et al. (2020) checkpoint.

    Args:
        nmt_model_path: Directory of the NMT ``EncoderDecoderModel`` checkpoint.
        align_layer_path: Path to the ``alignment_layer.pt`` state dict.  If
            empty the plain NMT attention is used for alignment instead of the
            dedicated layer.
        device: Torch device string (``'cpu'``, ``'cuda'``, ``'cuda:0'``, …).
        method: Alignment extraction method — ``'inter'`` (intersection of
            forward and backward argmax, higher precision) or ``'argmax'``
            (forward argmax only, every source word gets at least one link).
        softmax_threshold: Minimum normalised attention weight to include a link.

    Raises:
        ImportError: If ``bilingual-embeddings`` is not installed.
        FileNotFoundError: If ``nmt_model_path`` does not exist.
    """

    def __init__(
        self,
        nmt_model_path: str,
        align_layer_path: str = "",
        device: str = "cpu",
        method: str = "inter",
        softmax_threshold: float = 0.001,
    ) -> None:
        try:
            from bilingual_embeddings.alignment.dedicated_layer import (
                TransformerWordAligner,
            )
        except ImportError as exc:
            raise ImportError(
                "BilingualTransformerWrapper requires the bilingual-embeddings package.\n"
                "Install from source:\n"
                "  pip install -e /path/to/BilingualEmbeddings\n"
                "or set PYTHONPATH to include the BilingualEmbeddings source tree."
            ) from exc

        self._aligner = TransformerWordAligner(
            nmt_model_path=nmt_model_path,
            align_layer_path=align_layer_path,
            device=device,
            method=method,
            softmax_threshold=softmax_threshold,
        )

    def align_sentences(
        self,
        src_sentence: str,
        tgt_sentence: str,
        sentence_pair_position: int = 1,
    ) -> WordAlignedSentenceStringPair:
        """Align a pre-tokenised sentence pair.

        Args:
            src_sentence: Space-separated source tokens.
            tgt_sentence: Space-separated target tokens.
            sentence_pair_position: Sentence-pair index for GIZA++ metadata.

        Returns:
            ``WordAlignedSentenceStringPair`` in GIZA++ A3.final format.
        """
        sent_src = src_sentence.strip().split()
        sent_tgt = tgt_sentence.strip().split()

        pairs: List[Tuple[int, int]] = self._aligner.align(sent_src, sent_tgt)
        return _pharaoh_to_giza(sent_src, sent_tgt, pairs, sentence_pair_position)

    def align_sentences_raw(
        self,
        src_sentence: str,
        tgt_sentence: str,
    ) -> List[Tuple[int, int]]:
        """Return raw Pharaoh (src_idx, tgt_idx) pairs."""
        sent_src = src_sentence.strip().split()
        sent_tgt = tgt_sentence.strip().split()
        return self._aligner.align(sent_src, sent_tgt)
