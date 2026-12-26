> **Legacy reference** — Import paths in this document reflect the retired
> `bhaashik_py_align` package. The canonical path is `bhaashik.align`. The old
> compatibility shims are no longer shipped; these examples are retained for
> historical context only.

# Alignment Scoring

## Overview

BhaashikPyAlign computes sentence-level alignment scores based on sub-word alignment probabilities, similar to GIZA++ alignment scores. These scores indicate the overall quality/confidence of alignments for each sentence pair.

## Features

- **GIZA++-style scoring**: Normalized products of alignment probabilities
- **Multiple scoring methods**: Normalized product, geometric mean, average, log probability
- **Automatic integration**: Scores computed automatically for all alignments
- **Model-agnostic**: Works with awesome-align, TransformersAlignWrapper, and any BERT model

## Scoring Methods

### 1. Normalized Product (Default)

Computes the product of all alignment probabilities, normalized by sentence length:

```
score = (∏ p_i)^(1/N)
where N = max(src_len, tgt_len)
```

This is similar to GIZA++ alignment scores and provides a measure of overall alignment quality.

**Use case**: General-purpose scoring, compatible with GIZA++ pipelines

### 2. Geometric Mean

Computes the geometric mean of alignment probabilities:

```
score = (∏ p_i)^(1/n)
where n = number of alignments
```

Less sensitive to sentence length than normalized product.

**Use case**: When you want to focus on average alignment quality regardless of sentence length

### 3. Average

Simple arithmetic mean of alignment probabilities:

```
score = (∑ p_i) / n
```

Most interpretable but sensitive to outliers.

**Use case**: When you want a simple, easy-to-interpret score

### 4. Log Probability

Sum of log probabilities (negative log likelihood):

```
score = ∑ log(p_i)
```

Returns negative values (more negative = worse alignment). Useful for very small probabilities.

**Use case**: Statistical modeling, handling very small probabilities

## Usage

### Automatic Scoring (Default)

Alignment scores are computed automatically when using `WordAligner`:

```python
from bhaashik_py_align import WordAligner, WordAlignmentModel

# Scoring is enabled by default
aligner = WordAligner(
    model=WordAlignmentModel.AWESOME_ALIGN,
    awesome_model='bert-base-multilingual-cased'
)

fwd, bwd, sym = aligner.align_bidirectional(
    "the cat sat on the mat",
    "le chat était assis sur le tapis"
)

# Score is in the metadata
print(fwd.get_metadata())
# Output: # Sentence pair (1) source length 6 target length 7 alignment score : 0.9473
```

### Choosing a Scoring Method

You can specify the scoring method when creating the aligner:

```python
from bhaashik_py_align import WordAligner, WordAlignmentModel

# Use geometric mean instead of normalized product
aligner = WordAligner(
    model=WordAlignmentModel.AWESOME_ALIGN,
    awesome_model='bert-base-multilingual-cased',
    scoring_method='geometric_mean'  # Options: normalized_product, geometric_mean, average, log_prob
)

fwd, bwd, sym = aligner.align_bidirectional("the cat", "le chat")
```

### Disabling Scoring

If you don't need scores (for performance):

```python
aligner = WordAligner(
    model=WordAlignmentModel.AWESOME_ALIGN,
    awesome_model='bert-base-multilingual-cased',
    compute_scores=False  # Disable scoring
)

fwd, bwd, sym = aligner.align_bidirectional("the cat", "le chat")
# Score will default to 1.0
```

### Direct Use of AlignmentScorer

You can use the scorer independently:

```python
from bhaashik_py_align import AlignmentScorer

# Manual alignments with probabilities
alignments = [
    (0, 0, 0.95),  # the -> le (95% confident)
    (1, 1, 0.87),  # cat -> chat (87% confident)
]

scorer = AlignmentScorer(method='normalized_product')
score = scorer.score_alignments(alignments, src_len=2, tgt_len=2)
print(f"Alignment score: {score:.6f}")
# Output: Alignment score: 0.909120
```

### Comparing Scoring Methods

```python
from bhaashik_py_align import AlignmentScorer

alignments = [(0, 0, 0.95), (1, 1, 0.87)]
methods = ['normalized_product', 'geometric_mean', 'average', 'log_prob']

for method in methods:
    scorer = AlignmentScorer(method=method)
    score = scorer.score_alignments(alignments, src_len=2, tgt_len=2)
    print(f"{method:20s}: {score:.6f}")

# Output:
# normalized_product  : 0.909120
# geometric_mean      : 0.909120
# average             : 0.910000
# log_prob            : -0.190555
```

### Comparing Forward and Backward Alignments

```python
from bhaashik_py_align import AlignmentScorer

scorer = AlignmentScorer()

# Get probabilities from awesome-align
from bhaashik_py_align import AwesomeAlignWrapper

aligner = AwesomeAlignWrapper()
fwd_alignments, src_len, tgt_len = aligner.get_alignment_probabilities(
    "the cat", "le chat"
)
bwd_alignments, _, _ = aligner.get_alignment_probabilities(
    "le chat", "the cat"
)

# Compare alignments
comparison = scorer.compare_alignments(
    fwd_alignments, bwd_alignments, src_len, tgt_len
)

print(f"Forward score: {comparison['score_1']:.6f}")
print(f"Backward score: {comparison['score_2']:.6f}")
print(f"Agreement: {comparison['agreement']:.2%}")
```

## Integration with File Processing

Alignment scores are automatically included in `.A3.final` output files:

```python
from bhaashik_py_align import FileWordAligner, WordAlignmentModel

file_aligner = FileWordAligner(
    src_file="source.tok",
    tgt_file="target.tok",
    output_dir="output",
    model=WordAlignmentModel.AWESOME_ALIGN
)

file_aligner.align()  # Scores included in output files
```

Output format (GIZA++ A3.final):
```
# Sentence pair (1) source length 6 target length 7 alignment score : 0.9473
the cat sat on the mat
le ({ 0 }) chat ({ 1 }) était ({ 2 }) assis ({  }) sur ({ 3 }) le ({ 4 }) tapis ({ 5 })
```

## Understanding Scores

### Score Interpretation

- **High scores (> 0.8)**: Strong, confident alignments
- **Medium scores (0.5-0.8)**: Reasonable alignments with some uncertainty
- **Low scores (< 0.5)**: Weak alignments, may need review

### Factors Affecting Scores

1. **Model quality**: Better models produce more confident alignments
2. **Sentence similarity**: More parallel sentences get higher scores
3. **Sentence length**: Longer sentences may have lower scores (more opportunities for errors)
4. **Language pair**: Some language pairs are harder to align than others

### Model Comparison

Different models produce different score ranges:

```python
# awesome-align (BERT multilingual)
# Typical scores: 0.7-0.95 for good alignments

# XLM-RoBERTa
# Typical scores: 0.2-0.6 for good alignments (different calibration)

# DistilBERT
# Typical scores: 0.3-0.7 for good alignments
```

**Note**: Scores are not directly comparable across models. Use scores to compare alignments within the same model/configuration.

## CLI Usage

Alignment scores are automatically computed and displayed in CLI output:

```bash
python -m bhaashik.align sentence \
  --src "the cat sat" \
  --tgt "le chat assis" \
  --awesome-model bert-base-multilingual-cased \
  --device cpu
```

Output:
```
=== Forward (src→tgt) ===
# Sentence pair (1) source length 3 target length 3 alignment score : 0.9234
the cat sat
le ({ 0 }) chat ({ 1 }) assis ({ 2 })
```

## Advanced Usage

### Custom Smoothing

Prevent numerical issues with very small probabilities:

```python
from bhaashik_py_align import AlignmentScorer

# Use larger smoothing for numerical stability
scorer = AlignmentScorer(method='log_prob', smoothing=1e-6)

alignments = [(0, 0, 1e-8), (1, 1, 0.5)]  # Very small probability
score = scorer.score_alignments(alignments, src_len=2, tgt_len=2)
```

### Score Alignment Matrices

Score alignments from a full probability matrix:

```python
from bhaashik_py_align import AlignmentScorer

scorer = AlignmentScorer()

# Alignment probability matrix [src_len][tgt_len]
matrix = [
    [0.95, 0.05],  # the -> {le: 0.95, chat: 0.05}
    [0.10, 0.90]   # cat -> {le: 0.10, chat: 0.90}
]

alignments = [(0, 0), (1, 1)]  # Hard alignments

score = scorer.score_alignment_matrix(matrix, alignments)
print(f"Score: {score:.6f}")
```

## API Reference

### AlignmentScorer

```python
class AlignmentScorer:
    def __init__(
        self,
        method: str = 'normalized_product',
        smoothing: float = 1e-10
    ):
        """Initialize alignment scorer."""

    def score_alignments(
        self,
        alignments: List[Tuple[int, int, float]],
        src_len: int,
        tgt_len: int
    ) -> float:
        """Calculate sentence-level alignment score."""

    def compare_alignments(
        self,
        alignments1: List[Tuple[int, int, float]],
        alignments2: List[Tuple[int, int, float]],
        src_len: int,
        tgt_len: int
    ) -> Dict[str, float]:
        """Compare two sets of alignments."""
```

### GIZAPPAlignmentScorer

```python
class GIZAPPAlignmentScorer(AlignmentScorer):
    """GIZA++-style scorer (normalized product method)."""

    def __init__(self, smoothing: float = 1e-10):
        """Initialize with normalized_product method."""
```

## Performance Considerations

- **Scoring overhead**: Minimal (~5-10% increase in processing time)
- **Memory**: No significant memory overhead
- **Disable for speed**: Set `compute_scores=False` if scores not needed

## Troubleshooting

### Scores too low

- Check alignment probabilities (may be inherently low for difficult pairs)
- Try different scoring methods
- Consider model quality and language pair difficulty

### Scores all the same

- Ensure `compute_scores=True` (default)
- Check that alignment probabilities are being extracted (not all 1.0)
- Verify model supports probability extraction

### Numerical issues

- Increase smoothing parameter
- Use `log_prob` method for very small probabilities
- Check for zero probabilities in alignments

## Examples

See `examples/alignment_scoring_demo.py` for comprehensive examples of:
- Automatic scoring with different models
- Direct scorer usage
- Comparing scoring methods
- File-based alignment with scores

## References

- **GIZA++**: Statistical alignment tool that pioneered sentence-level scores
- **awesome-align**: Neural word alignment with attention-based probabilities
- **Geometric mean**: Standard statistical measure for multiplicative data
- **Log likelihood**: Common metric in statistical modeling
