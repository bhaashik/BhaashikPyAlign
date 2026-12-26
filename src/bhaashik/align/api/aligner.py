"""
Core word alignment API.

Provides alignment functionality using awesome-align or fast_align backends.
"""

import logging
import os
from typing import Iterable, Optional, Tuple

from bhaashik.align import (
    AWESOME_ALIGN_IMPORT_ERROR,
    FAST_ALIGN_IMPORT_ERROR,
    AwesomeAlignWrapper,
    FastAlignWrapper,
    GIZAPPUtils,
    Pair,
    WordAlignedSentenceStringPair,
)

from .model import WordAlignmentModel

logger = logging.getLogger(__name__)

# Models supported by awesome-align (hardcoded in the library)
AWESOME_ALIGN_SUPPORTED_MODELS = {
    "bert-base-uncased", "bert-large-uncased", "bert-base-cased", "bert-large-cased",
    "bert-base-multilingual-uncased", "bert-base-multilingual-cased",
    "bert-base-chinese", "bert-base-german-cased",
    "bert-large-uncased-whole-word-masking", "bert-large-cased-whole-word-masking",
    "bert-large-uncased-whole-word-masking-finetuned-squad",
    "bert-large-cased-whole-word-masking-finetuned-squad",
    "bert-base-cased-finetuned-mrpc",
    "bert-base-german-dbmdz-cased", "bert-base-german-dbmdz-uncased",
    "bert-base-finnish-cased-v1", "bert-base-finnish-uncased-v1",
    "bert-base-dutch-cased",
}


def _backend_unavailable_message(
    backend_name: str,
    install_hint: str,
    import_error: str,
) -> str:
    message = f"{backend_name} backend is not available. {install_hint}"
    if import_error:
        message = f"{message} Original import error: {import_error}"
    return message


def _create_symmetrized_pair(
    forward_pair: WordAlignedSentenceStringPair,
    backward_pair: WordAlignedSentenceStringPair,
) -> WordAlignedSentenceStringPair:
    """
    Create symmetrized alignment using GDFA algorithm.

    Args:
        forward_pair: Source-to-target alignment
        backward_pair: Target-to-source alignment

    Returns:
        Symmetrized WordAlignedSentenceStringPair
    """
    # Historical wrappers store zero-based source, one-based target, no NULL.
    # GDFA already reverses its second input. Normalize both inputs first.
    def raw(pair):
        return {Pair(p.first, p.second - 1)
                for p in pair.get_aligned_indices_for_sentence_pair()}

    links = GIZAPPUtils.symmetrize_alignment_indices_gdfa(raw(forward_pair), raw(backward_pair))
    target = " ".join(
        f"{forward_pair.get_target_unit(i)} ({{ }})"
        for i in range(1, forward_pair.tgt_sentence_length + 1)
    )
    result = WordAlignedSentenceStringPair(
        forward_pair.get_metadata() or "", forward_pair.get_src_sentence() or "", target
    )
    for link in links:
        result.add_alignment(link.first, link.second + 1)
    return result


class WordAligner:
    """
    Word alignment API using awesome-align, fast_align, or transformer backends.

    This class provides the core alignment functionality, operating on
    tokenized parallel sentences.

    Args:
        model: Alignment backend (awesome, fast, or transformer).
        awesome_model: HuggingFace model name for awesome / transformers backends.
        cache_dir: Cache directory for model downloads.
        align_layer: Transformer layer to extract alignments from.
        extraction: Extraction method (softmax or entmax15, awesome-align only).
        softmax_threshold: Minimum alignment weight to include a link.
        device: PyTorch device string (cpu, cuda, cuda:0, …).
        fast_align_bin: Path to fast_align binary.
        fast_align_args: Additional arguments for fast_align.
        compute_scores: Whether to compute sentence-level alignment scores.
        scoring_method: GIZA++-style scoring method.
        nmt_checkpoint: NMT model checkpoint directory (transformer backend).
            Produced by ``be-train --phase nmt`` / ``--phase all``.
        align_layer_checkpoint: AlignmentLayer .pt path (transformer backend,
            optional).  Produced by ``be-train --phase align`` / ``--phase all``.
        method: Alignment extraction for transformer backend — ``'inter'``
            (intersection of fwd + bwd argmax, higher precision) or ``'argmax'``
            (fwd argmax only, every source word aligned).

    Example:
        >>> aligner = WordAligner(model=WordAlignmentModel.AWESOME_ALIGN)
        >>> fwd, bwd, sym = aligner.align_bidirectional("the cat", "le chat")
        >>> print(sym)

        >>> aligner = WordAligner(
        ...     model=WordAlignmentModel.TRANSFORMER_ALIGN,
        ...     nmt_checkpoint="models/mai-hin/align",
        ...     device="cuda",
        ... )
        >>> pair = aligner.align_sentences("हिमालय ऊँचा है", "Himalaya ooncha hai")
    """

    def __init__(
        self,
        model: WordAlignmentModel = WordAlignmentModel.AWESOME_ALIGN,
        awesome_model: str = "bert-base-multilingual-cased",
        cache_dir: Optional[str] = None,
        align_layer: int = 8,
        extraction: str = "softmax",
        softmax_threshold: float = 0.001,
        device: Optional[str] = None,
        fast_align_bin: Optional[str] = None,
        fast_align_args: Optional[Iterable[str]] = None,
        compute_scores: bool = True,
        scoring_method: str = "normalized_product",
        # Transformer-backend-specific
        nmt_checkpoint: Optional[str] = None,
        align_layer_checkpoint: Optional[str] = None,
        method: str = "inter",
        *,
        tokenizer=None,
        src_lang_code: Optional[str] = None,
        tgt_lang_code: Optional[str] = None,
    ) -> None:
        """Initialize word aligner with specified backend."""
        self.tokenizer = tokenizer
        self.src_lang_code = src_lang_code
        self.tgt_lang_code = tgt_lang_code
        self.model = model
        self.compute_scores = compute_scores
        self.scoring_method = scoring_method

        logger.info(f"Initializing WordAligner with backend: {model.value}")
        if compute_scores:
            logger.info(f"Alignment scoring: enabled (method={scoring_method})")
        else:
            logger.info("Alignment scoring: disabled")

        if model == WordAlignmentModel.AWESOME_ALIGN:
            if awesome_model in AWESOME_ALIGN_SUPPORTED_MODELS and AwesomeAlignWrapper is None:
                raise ImportError(
                    _backend_unavailable_message(
                        "awesome-align",
                        (
                            "Install the GPU environment from "
                            "config/current/environment-gpu.yml or install "
                            "awesome-align, torch, and transformers in this environment."
                        ),
                        AWESOME_ALIGN_IMPORT_ERROR,
                    )
                )
            # Check if model is supported by awesome-align
            if awesome_model in AWESOME_ALIGN_SUPPORTED_MODELS:
                # Use native awesome-align
                logger.debug(f"awesome-align config: model={awesome_model}, layer={align_layer}, "
                            f"extraction={extraction}, threshold={softmax_threshold}, device={device}")
                try:
                    self._aligner = AwesomeAlignWrapper(
                        model_name_or_path=awesome_model,
                        cache_dir=cache_dir,
                        align_layer=align_layer,
                        extraction=extraction,
                        softmax_threshold=softmax_threshold,
                        device=device,
                        compute_scores=compute_scores,
                        scoring_method=scoring_method,
                    )
                    logger.info("awesome-align initialized successfully")
                except Exception as e:
                    logger.error(f"Failed to initialize awesome-align: {e}", exc_info=True)
                    raise
            else:
                # Model not supported by awesome-align, use TransformersAlignWrapper
                logger.warning(f"Model '{awesome_model}' is not in awesome-align's supported list. "
                             f"Using standard HuggingFace Transformers instead.")
                logger.info(f"Supported awesome-align models: {', '.join(sorted(AWESOME_ALIGN_SUPPORTED_MODELS))}")
                logger.debug(f"transformers config: model={awesome_model}, layer={align_layer}, "
                            f"threshold={softmax_threshold}, device={device}")
                try:
                    from bhaashik.align.backends.transformers import (
                        TransformersAlignWrapper,
                    )

                    self._aligner = TransformersAlignWrapper(
                        model_name=awesome_model,
                        cache_dir=cache_dir,
                        align_layer=align_layer,
                        threshold=softmax_threshold,
                        device=device,
                        compute_scores=compute_scores,
                        scoring_method=scoring_method,
                    )
                    logger.info(f"Transformers aligner initialized successfully with model: {awesome_model}")
                except Exception as e:
                    logger.error(f"Failed to initialize Transformers aligner: {e}", exc_info=True)
                    raise
        elif model == WordAlignmentModel.FAST_ALIGN:
            if FastAlignWrapper is None:
                raise ImportError(
                    _backend_unavailable_message(
                        "fast_align",
                        "Install the fast_align backend dependencies for this environment.",
                        FAST_ALIGN_IMPORT_ERROR,
                    )
                )
            binary_path = fast_align_bin or os.getenv("FAST_ALIGN_BIN", "fast_align")
            logger.debug(f"fast_align config: binary={binary_path}, args={fast_align_args}")
            try:
                self._aligner = FastAlignWrapper(
                    binary_path=binary_path,
                    extra_args=list(fast_align_args) if fast_align_args else None,
                )
                logger.info(f"fast_align initialized successfully (binary: {binary_path})")
            except Exception as e:
                logger.error(f"Failed to initialize fast_align: {e}", exc_info=True)
                raise
        elif model == WordAlignmentModel.TRANSFORMER_ALIGN:
            if not nmt_checkpoint:
                raise ValueError(
                    "--checkpoint (NMT model directory) is required for "
                    "--aligner transformer.  Pass the directory produced by "
                    "'be-train --phase all' from the BilingualEmbeddings project."
                )
            logger.debug(
                f"transformer config: checkpoint={nmt_checkpoint}, "
                f"align_layer_checkpoint={align_layer_checkpoint}, "
                f"method={method}, threshold={softmax_threshold}, device={device}"
            )
            try:
                from bhaashik.align.backends.bilingual import (
                    BilingualTransformerWrapper,
                )

                self._aligner = BilingualTransformerWrapper(
                    nmt_model_path=nmt_checkpoint,
                    align_layer_path=align_layer_checkpoint or "",
                    device=device or "cpu",
                    method=method,
                    softmax_threshold=softmax_threshold,
                )
                logger.info(
                    f"BilingualTransformerWrapper initialized (checkpoint: {nmt_checkpoint})"
                )
            except ImportError as e:
                logger.error(f"Failed to initialise transformer aligner: {e}", exc_info=True)
                raise
        else:
            error_msg = f"Unsupported alignment model: {model}"
            logger.error(error_msg)
            raise ValueError(error_msg)

    def _prepare(self, source, target):
        if self.tokenizer is None:
            return source, target
        return (
            " ".join(self.tokenizer.tokenize(source, self.src_lang_code)),
            " ".join(self.tokenizer.tokenize(target, self.tgt_lang_code)),
        )

    def align_sentences(
        self,
        src_sentence: str,
        tgt_sentence: str,
        position: int = 1,
    ) -> WordAlignedSentenceStringPair:
        """
        Align a single tokenized sentence pair.

        Args:
            src_sentence: Tokenized source sentence (space-separated tokens)
            tgt_sentence: Tokenized target sentence (space-separated tokens)
            position: Sentence pair position (for metadata)

        Returns:
            WordAlignedSentenceStringPair with alignments

        Example:
            >>> aligner = WordAligner()
            >>> pair = aligner.align_sentences("the cat sat", "le chat assis")
            >>> print(pair.get_aligned_targets(0))  # Targets aligned to source[0]
        """
        logger.debug(f"Aligning sentence pair {position}: src='{src_sentence[:50]}...' "
                    f"tgt='{tgt_sentence[:50]}...'")
        try:
            src_sentence, tgt_sentence = self._prepare(src_sentence, tgt_sentence)
            result = self._aligner.align_sentences(src_sentence, tgt_sentence, sentence_pair_position=position)
            logger.debug(f"Sentence pair {position} aligned successfully")
            return result
        except Exception as e:
            logger.error(f"Failed to align sentence pair {position}: {e}", exc_info=True)
            raise

    def align_bidirectional(
        self,
        src_sentence: str,
        tgt_sentence: str,
        position: int = 1,
    ) -> Tuple[WordAlignedSentenceStringPair, WordAlignedSentenceStringPair, WordAlignedSentenceStringPair]:
        """
        Align in both directions and create symmetrized alignment.

        Args:
            src_sentence: Tokenized source sentence
            tgt_sentence: Tokenized target sentence
            position: Sentence pair position

        Returns:
            Tuple of (forward, backward, symmetrized) alignments

        Example:
            >>> aligner = WordAligner()
            >>> fwd, bwd, sym = aligner.align_bidirectional("the cat", "le chat")
            >>> print("Forward:", fwd)
            >>> print("Backward:", bwd)
            >>> print("Symmetrized:", sym)
        """
        logger.debug(f"Bidirectional alignment for sentence pair {position}")
        try:
            src, tgt = self._prepare(src_sentence, tgt_sentence)
            forward = self._aligner.align_sentences(src, tgt, sentence_pair_position=position)
            backward = self._aligner.align_sentences(tgt, src, sentence_pair_position=position)
            if self.model == WordAlignmentModel.TRANSFORMER_ALIGN:
                from ..formats.links import from_pharaoh, to_pharaoh

                # Symmetrize in word coordinates, never with the IBM NULL offsets.
                links = GIZAPPUtils.symmetrize_alignment_indices_gdfa(
                    {Pair(i, j) for i, j in to_pharaoh(forward)},
                    {Pair(i, j) for i, j in to_pharaoh(backward)},
                )
                sym = from_pharaoh(src.split(), tgt.split(),
                                   [(p.first, p.second) for p in links], position)
                return forward, backward, sym
            logger.debug(f"Creating symmetrized alignment for sentence pair {position}")
            symmetrized = _create_symmetrized_pair(forward, backward)
            logger.debug(f"Bidirectional alignment completed for sentence pair {position}")
            return forward, backward, symmetrized
        except Exception as e:
            logger.error(f"Failed bidirectional alignment for sentence pair {position}: {e}", exc_info=True)
            raise
