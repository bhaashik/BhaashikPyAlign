"""
Core word alignment API.

Provides alignment functionality using awesome-align or fast_align backends.
"""

import logging
import os
from typing import Iterable, Optional, Tuple

from bhaashik import (
    GIZAPPUtils,
    Pair,
    WordAlignedSentenceStringPair,
)
from .model import WordAlignmentModel

# Optional backend imports - lazy load to avoid requiring torch
try:
    from bhaashik import AwesomeAlignWrapper, FastAlignWrapper
except ImportError:
    AwesomeAlignWrapper = None  # type: ignore
    FastAlignWrapper = None  # type: ignore

try:
    from bhaashik.utils.backends.transformers import TransformersAlignWrapper
except ImportError:
    TransformersAlignWrapper = None  # type: ignore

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
    # Get alignment indices from both directions
    src_to_tgt = forward_pair.get_aligned_indices_for_sentence_pair()
    tgt_to_src_original = {
        Pair(p.second, p.first) for p in backward_pair.get_aligned_indices_for_sentence_pair()
    }

    # Apply GDFA symmetrization
    sym_indices = GIZAPPUtils.symmetrize_alignment_indices_gdfa(src_to_tgt, tgt_to_src_original)

    # Create new sentence pair with empty alignments
    src_sentence = forward_pair.get_src_sentence() or ""
    target_tokens = [forward_pair.get_target_unit(i) for i in range(forward_pair.tgt_sentence_length)]
    target_tokens = [tok for tok in target_tokens if tok is not None]

    # Create GIZA++ target line with empty alignments
    target_line = " ".join(f"{tok} ({{ }})" for tok in target_tokens)

    sym_pair = WordAlignedSentenceStringPair(
        forward_pair.get_metadata() or "",
        src_sentence,
        target_line,
    )

    # Add symmetrized alignments
    for pair in sym_indices:
        sym_pair.add_alignment(pair.first, pair.second)

    return sym_pair


class WordAligner:
    """
    Word alignment API using awesome-align or fast_align backends.

    This class provides the core alignment functionality, operating on
    tokenized parallel sentences.

    Args:
        model: Alignment backend (awesome or fast)
        awesome_model: HuggingFace model name for awesome-align
        cache_dir: Cache directory for model downloads
        align_layer: Layer to extract alignments from (awesome-align)
        extraction: Extraction method (softmax or entmax15)
        softmax_threshold: Threshold for softmax extraction
        device: Device to use (cuda or cpu)
        fast_align_bin: Path to fast_align binary
        fast_align_args: Additional arguments for fast_align

    Example:
        >>> aligner = WordAligner(model=WordAlignmentModel.AWESOME_ALIGN)
        >>> fwd, bwd, sym = aligner.align_bidirectional("the cat", "le chat")
        >>> print(sym)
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
    ) -> None:
        """Initialize word aligner with specified backend."""
        self.model = model
        self.compute_scores = compute_scores
        self.scoring_method = scoring_method

        logger.info(f"Initializing WordAligner with backend: {model.value}")
        if compute_scores:
            logger.info(f"Alignment scoring: enabled (method={scoring_method})")
        else:
            logger.info("Alignment scoring: disabled")

        if model == WordAlignmentModel.AWESOME_ALIGN:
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
        else:
            error_msg = f"Unsupported alignment model: {model}"
            logger.error(error_msg)
            raise ValueError(error_msg)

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
            forward = self.align_sentences(src_sentence, tgt_sentence, position)
            backward = self.align_sentences(tgt_sentence, src_sentence, position)
            logger.debug(f"Creating symmetrized alignment for sentence pair {position}")
            symmetrized = _create_symmetrized_pair(forward, backward)
            logger.debug(f"Bidirectional alignment completed for sentence pair {position}")
            return forward, backward, symmetrized
        except Exception as e:
            logger.error(f"Failed bidirectional alignment for sentence pair {position}: {e}", exc_info=True)
            raise
