"""
Alignment Scoring Module

Provides sentence-level alignment scoring based on sub-word alignment probabilities,
similar to GIZA++ alignment scores. Uses normalized products of alignment probabilities
from awesome-align or other alignment models.
"""

import math
from typing import List, Tuple, Dict, Optional
import logging

logger = logging.getLogger(__name__)


class AlignmentScorer:
    """
    Calculate sentence-level alignment scores from sub-word alignment probabilities.

    This class provides GIZA++-style alignment scores by computing normalized products
    of sub-word alignment probabilities. The scores indicate alignment quality/confidence
    for each sentence pair.

    Scoring Methods:
        - Normalized Product: Product of alignment probabilities, normalized by length
        - Geometric Mean: Geometric mean of alignment probabilities
        - Average Probability: Simple average of alignment probabilities
        - Log Probability: Sum of log probabilities (handles very small values)

    Example:
        >>> scorer = AlignmentScorer(method='normalized_product')
        >>> alignments = [(0, 0, 0.95), (1, 1, 0.87), (2, 2, 0.91)]
        >>> score = scorer.score_alignments(alignments, src_len=3, tgt_len=3)
        >>> print(f"Alignment score: {score:.6f}")
    """

    def __init__(self, method: str = 'normalized_product', smoothing: float = 1e-10):
        """
        Initialize alignment scorer.

        Args:
            method: Scoring method to use
                - 'normalized_product': Product of probs normalized by sentence length
                - 'geometric_mean': Geometric mean of alignment probabilities
                - 'average': Simple average of alignment probabilities
                - 'log_prob': Sum of log probabilities (negative log likelihood)
            smoothing: Small value to prevent log(0) errors (default: 1e-10)
        """
        self.method = method
        self.smoothing = smoothing

        valid_methods = {'normalized_product', 'geometric_mean', 'average', 'log_prob'}
        if method not in valid_methods:
            raise ValueError(f"Invalid method '{method}'. Choose from: {valid_methods}")

    def score_alignments(
        self,
        alignments: List[Tuple[int, int, float]],
        src_len: int,
        tgt_len: int
    ) -> float:
        """
        Calculate sentence-level alignment score from sub-word alignments.

        Args:
            alignments: List of (src_idx, tgt_idx, probability) tuples
            src_len: Source sentence length (number of tokens)
            tgt_len: Target sentence length (number of tokens)

        Returns:
            Alignment score for the sentence pair

        Example:
            >>> scorer = AlignmentScorer()
            >>> alignments = [(0, 0, 0.95), (1, 1, 0.87)]
            >>> score = scorer.score_alignments(alignments, src_len=2, tgt_len=2)
        """
        if not alignments:
            logger.warning("No alignments provided, returning zero score")
            return 0.0

        # Extract probabilities
        probabilities = [prob for _, _, prob in alignments]

        # Apply smoothing to prevent numerical issues
        probabilities = [max(p, self.smoothing) for p in probabilities]

        if self.method == 'normalized_product':
            return self._normalized_product(probabilities, src_len, tgt_len)
        elif self.method == 'geometric_mean':
            return self._geometric_mean(probabilities)
        elif self.method == 'average':
            return self._average(probabilities)
        elif self.method == 'log_prob':
            return self._log_probability(probabilities)
        else:
            raise ValueError(f"Unknown scoring method: {self.method}")

    def _normalized_product(
        self,
        probabilities: List[float],
        src_len: int,
        tgt_len: int
    ) -> float:
        """
        Compute normalized product of alignment probabilities.

        Formula: (∏ p_i)^(1/N) where N = max(src_len, tgt_len)

        This is similar to GIZA++ alignment scores, providing a measure of
        overall alignment quality normalized by sentence length.
        """
        if not probabilities:
            return 0.0

        # Compute product
        product = 1.0
        for p in probabilities:
            product *= p

        # Normalize by sentence length (use max to be conservative)
        normalizer = max(src_len, tgt_len)
        if normalizer == 0:
            return 0.0

        # Take Nth root for normalization
        score = product ** (1.0 / normalizer)

        return score

    def _geometric_mean(self, probabilities: List[float]) -> float:
        """
        Compute geometric mean of alignment probabilities.

        Formula: (∏ p_i)^(1/n) where n = number of alignments

        Geometric mean is less sensitive to extreme values than arithmetic mean.
        """
        if not probabilities:
            return 0.0

        # Compute product
        product = 1.0
        for p in probabilities:
            product *= p

        # Take nth root
        n = len(probabilities)
        score = product ** (1.0 / n)

        return score

    def _average(self, probabilities: List[float]) -> float:
        """
        Compute simple average of alignment probabilities.

        Formula: (∑ p_i) / n

        Simple and interpretable, but sensitive to outliers.
        """
        if not probabilities:
            return 0.0

        return sum(probabilities) / len(probabilities)

    def _log_probability(self, probabilities: List[float]) -> float:
        """
        Compute sum of log probabilities (negative log likelihood).

        Formula: ∑ log(p_i)

        Returns negative value (more negative = worse alignment).
        Useful for very small probabilities to avoid numerical underflow.
        """
        if not probabilities:
            return float('-inf')

        log_sum = sum(math.log(p) for p in probabilities)

        return log_sum

    def score_alignment_matrix(
        self,
        alignment_matrix: List[List[float]],
        alignments: List[Tuple[int, int]]
    ) -> float:
        """
        Score alignments given a full alignment probability matrix.

        Args:
            alignment_matrix: 2D matrix of alignment probabilities [src_len][tgt_len]
            alignments: List of (src_idx, tgt_idx) alignment pairs

        Returns:
            Alignment score

        Example:
            >>> matrix = [[0.95, 0.05], [0.10, 0.90]]
            >>> alignments = [(0, 0), (1, 1)]
            >>> score = scorer.score_alignment_matrix(matrix, alignments)
        """
        if not alignment_matrix or not alignments:
            return 0.0

        src_len = len(alignment_matrix)
        tgt_len = len(alignment_matrix[0]) if alignment_matrix else 0

        # Extract probabilities for aligned pairs
        probabilities = []
        for src_idx, tgt_idx in alignments:
            if 0 <= src_idx < src_len and 0 <= tgt_idx < tgt_len:
                prob = alignment_matrix[src_idx][tgt_idx]
                probabilities.append(max(prob, self.smoothing))
            else:
                logger.warning(f"Alignment ({src_idx}, {tgt_idx}) out of bounds")

        if not probabilities:
            return 0.0

        # Convert to alignment format and score
        alignments_with_probs = [
            (src_idx, tgt_idx, prob)
            for (src_idx, tgt_idx), prob in zip(alignments, probabilities)
        ]

        return self.score_alignments(alignments_with_probs, src_len, tgt_len)

    def compare_alignments(
        self,
        alignments1: List[Tuple[int, int, float]],
        alignments2: List[Tuple[int, int, float]],
        src_len: int,
        tgt_len: int
    ) -> Dict[str, float]:
        """
        Compare two sets of alignments (e.g., forward vs backward).

        Args:
            alignments1: First set of alignments
            alignments2: Second set of alignments
            src_len: Source sentence length
            tgt_len: Target sentence length

        Returns:
            Dictionary with scores and comparison metrics

        Example:
            >>> fwd = [(0, 0, 0.95), (1, 1, 0.87)]
            >>> bwd = [(0, 0, 0.92), (1, 1, 0.85)]
            >>> comparison = scorer.compare_alignments(fwd, bwd, 2, 2)
        """
        score1 = self.score_alignments(alignments1, src_len, tgt_len)
        score2 = self.score_alignments(alignments2, src_len, tgt_len)

        # Compute agreement
        set1 = {(src, tgt) for src, tgt, _ in alignments1}
        set2 = {(src, tgt) for src, tgt, _ in alignments2}

        intersection = set1 & set2
        union = set1 | set2

        agreement = len(intersection) / len(union) if union else 0.0

        return {
            'score_1': score1,
            'score_2': score2,
            'average_score': (score1 + score2) / 2,
            'agreement': agreement,
            'num_alignments_1': len(alignments1),
            'num_alignments_2': len(alignments2),
            'num_common': len(intersection)
        }


class GIZAPPAlignmentScorer(AlignmentScorer):
    """
    GIZA++-style alignment scorer.

    Uses normalized product scoring method to produce scores similar to GIZA++.
    This is a convenience class that defaults to GIZA++-style scoring.

    Example:
        >>> scorer = GIZAPPAlignmentScorer()
        >>> alignments = [(0, 0, 0.95), (1, 1, 0.87), (2, 2, 0.91)]
        >>> score = scorer.score_alignments(alignments, src_len=3, tgt_len=3)
        >>> print(f"GIZA++ style score: {score:.6f}")
    """

    def __init__(self, smoothing: float = 1e-10):
        """
        Initialize GIZA++-style scorer.

        Args:
            smoothing: Small value to prevent numerical issues (default: 1e-10)
        """
        super().__init__(method='normalized_product', smoothing=smoothing)
