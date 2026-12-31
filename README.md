# BhaashikPyAlign

[Lightning AI quickstart for all three repositories — CPU, GPU, checkpoint recovery and results import](scripts/lightning/README.md) from this branch. One toolkit runs all three projects. Start with CPU and import the private results JSON into the 16-check worksheet.

[Lightning AI checklist](docs/lightning-checklist.md) · [Interactive Lightning worksheet](docs/lightning-checklist-interactive.html)

D01 passed on all three reviewed branches. Review CPU editing, approvals and exchange for a squash merge. Check the staged result excludes all 12 generated reports. Their metadata survives in old commits. Hold CUDA claims for G03.

Download the raw HTML and open it locally. Start on CPU. Export the record before closing and keep it outside Git.

[Manual testing checklist](docs/manual-testing.md) · [Interactive worksheet](docs/manual-testing-interactive.html)

Test all three refactor branches on Lightning CPU first, then GPU. Download the raw HTML file and open it locally. Export the record before closing and keep it outside Git.

For Phase 5.6 R1, see the [handoff](HANDOFF.md) and the
[shared task menu](https://github.com/bhaashik/BhaashikMTFinetuning/blob/refactor/parallel-data/scripts/ui/README.md).
From this checkout with the MT repository alongside it, run
`python ../BhaashikMTFinetuning/scripts/ui/launch.py --list py`.

## Project scope

See [Phase 1 corpus preparation](docs/PARALLEL.md) for the three-project workflow.

**Use PyAlign to create, inspect and correct alignments in parallel text.**
The Python API and [CLI](docs/current/CLI.md) support tokenization, automatic
word alignment, refinement, format conversion and coverage checks. The
[optional reviewer](docs/REVIEW.md) lets a person correct translations,
sentence boundaries and word links. Run `bhaashik-review` after installation.
Local review requires neither a trained model nor Django. **Verification is
the default.** Choose Edit text to preview corrections before annotation,
Correct links to change word alignments, or Structural editing to change
segments and tokens. Approve both translations and sentence alignments
before exporting MT JSONL.

| If you need to… | Start here |
| --- | --- |
| Correct translated sentence pairs or individual word links | Use PyAlign and save the review project to retain originals and decisions. |
| Train bilingual embeddings or induce a dictionary | Use [BhaashikEmbedAlign](https://github.com/bhaashik/BhaashikEmbedAlign). Both projects can generate word links and exchange explicit-NULL A3 files. |
| Fine-tune or evaluate a translation model | Export approved MT JSONL to [BhaashikMTFinetuning](https://github.com/bhaashik/BhaashikMTFinetuning). Word alignment is optional for this workflow. |

## Overview

This library is a Python port of the Java API **BhaashikAlignmentAPI** (located in `../BhaashikAlignmentAPI`). The purpose is to completely reproduce, in structure as well as in function, the BhaashikAlignmentAPI library while maintaining Pythonic code practices.

### Goals

1. **Faithful Port**: Reproduce the Java library's structure and functionality in Python
2. **Object-Oriented Design**: Use OOP principles while remaining Pythonic
3. **awesome-align Integration**: Extend with Python's awesome-align library for word alignment
4. **Deep Learning Ready**: Serve as basis for DL models at various linguistic granularities
5. **Web Frontend Support**: Backend for React-based manual alignment correction tools and Django-hosted bridge views

## Current Status

Integration candidate 1.1.0rc1. See the [reconciliation notes](docs/RECONCILIATION.md)
for the compatibility matrix, test commands and known limitations. Use
`bhaashik.align` for new code. The installed `bhaashik-align` command and
`python -m bhaashik.align` use the same parser.

See [current handoff](HANDOFF.md#regression-checks) for the current regression commands.

See [docs/ROOT-CLASSIFICATION.md](docs/ROOT-CLASSIFICATION.md) for the current
root classification and compatibility split.

### Completed Components

**Core Alignment**
- ✅ Core data structures (AlignmentDataStructure, Pair, metadata classes)
- ✅ Thread-safe operations with RLock
- ✅ GIZA++ A3.final format parser (WordAlignedSentenceStringPair)
- ✅ GIZAPPA3FinalFile (file container for multiple sentence pairs)
- ✅ GIZAPPUtils (GDFA symmetrization algorithm)
- ✅ Property change event system (observer pattern)
- ✅ Function abstractions for operations
- ✅ Factory pattern for sentence pair creation

**Neural Alignment**
- ✅ awesome-align integration (neural word alignment)
- ✅ TransformersAlignWrapper (any BERT model support)
- ✅ fast_align wrapper (statistical alignment)

**UD Treebank Support (NEW in v0.5.0)**
- ✅ CoNLL-U format parser/writer (CoNLLUToken, CoNLLUSentence)
- ✅ UD annotation transfer engine (HeuristicTransfer)
- ✅ Multiple alignment strategies (direct, one-to-many, many-to-one)
- ✅ Configurable transfer options (TransferConfig)

**Testing & Documentation**
- ✅ Comprehensive testing (96/96 unit tests passing)
- ✅ Example scripts and documentation
- ✅ CLI for alignment workflows

### Django Host Integration

The project now includes a lightweight Django plugin bridge for
`DjangoCoreExtensibleProject`:

- app: `bhaashik.align.web.django`
- urls: `bhaashik.align.web.django.urls`
- docs: `Django/README.md`

This keeps generic multi-app web hosting in Django while leaving standalone
desktop packaging to `BhaashikPyClient`.

### Optional Enhancements

Future improvements you might want:
- [ ] React-based web frontend for manual alignment correction
- [ ] Jupyter notebook tutorials
- [ ] Additional file format support (TMX, XLIFF, etc.)
- [ ] Performance optimizations for large corpora
- [ ] Support for additional neural models (XLM-R, mT5, etc.)
- [ ] Alignment confidence scores
- [ ] Batch processing optimizations

## Installation

### Quick Start (Recommended)

**Option 1: Full Installation with Neural Alignment**
```bash
# Create environment with all dependencies (PyTorch, transformers, ~3GB)
conda env create -f config/current/environment.yml
conda activate bhaashik-pyalign

# Install package in development mode
pip install -e .

# Verify installation
python -c "import bhaashik.align; print(f'Version: {bhaashik.align.__version__}')"
```

**Option 2: Minimal Installation (No Neural Alignment)**
```bash
# Lightweight installation (~100MB, no PyTorch)
conda env create -f config/current/environment-minimal.yml
conda activate bhaashik-pyalign

# Install package
pip install -e .
```

This minimal installation supports:
- GIZA++ format parsing/writing
- GDFA symmetrization
- CoNLL-U format support
- UD annotation transfer
- fast_align integration (if binary installed)

### Installation with pip

**Minimal Installation:**
```bash
pip install -e .
```

**With Neural Alignment Support:**
```bash
pip install -e ".[neural]"
```

**Development Installation:**
```bash
pip install -e ".[dev]"
```

Legacy `requirements*.txt` files are retained under `config/legacy/` only for
transition and audit purposes. Use `pyproject.toml` extras for new installs.

### Using pyproject extras

```bash
# Minimal installation
pip install -e .

# With neural alignment
pip install -e ".[neural]"

# With Indic language support
pip install -e ".[indic]"

# With all optional dependencies
pip install -e ".[all]"

# For development
pip install -e ".[dev]"
```

### External Tools

**fast_align** (optional, for statistical alignment):
```bash
# Compile from source
git clone https://github.com/clab/fast_align.git
cd fast_align
mkdir build
cd build
cmake ..
make

# Add to PATH or set environment variable
export FAST_ALIGN_BIN=/path/to/fast_align/build/fast_align
```

See [docs/current/INSTALL.md](docs/current/INSTALL.md) for detailed installation
options and GPU setup.

## Quick Examples

### Example 1: Parse GIZA++ Format

```python
from bhaashik.align import WordAlignedSentenceStringPair

# GIZA++ A3.final format triplet
metadata = "# Sentence pair (1) source length 5 target length 6 alignment score : 1.23e-10"
src_sentence = "the cat sat on mat"
tgt_sentence = "le ({ 1 }) chat ({ 2 }) assis ({ 3 }) sur ({ 4 }) le ({ 5 }) tapis ({ 5 })"

# Parse alignment
pair = WordAlignedSentenceStringPair(metadata, src_sentence, tgt_sentence)

# Access alignments
aligned_targets = pair.get_aligned_targets(2)  # Targets aligned to source word 2
print(f"Targets aligned to source[2]: {aligned_targets}")

# Modify alignments
pair.add_alignment(0, 1)
pair.remove_alignment(2, 3)

# Serialize back to GIZA++ format
print(pair)
```

### Example 2: Automatic Alignment with awesome-align

```python
from bhaashik.align import AwesomeAlignWrapper

# Initialize neural aligner (downloads model on first use)
aligner = AwesomeAlignWrapper()

# Automatically align sentence pairs
pair = aligner.align_sentences(
    "the cat sat on the mat",
    "le chat assis sur le tapis"
)

# Access and modify alignments like any WordAlignedSentenceStringPair
for src_idx in range(pair.src_sentence_length):
    src_word = pair.get_source_unit(src_idx)
    aligned_tgt_indices = pair.get_aligned_targets(src_idx)
    aligned_tgt_words = [pair.get_target_unit(idx) for idx in aligned_tgt_indices]
    print(f"'{src_word}' → {aligned_tgt_words}")

# Works with Indic languages too!
pair_hi_bho = aligner.align_sentences("मैं घर जाता हूं", "हम घर जाईं")
```

### Example 3: Automatic Alignment with fast_align (statistical)

```python
from bhaashik.align import FastAlignWrapper
import os

# Point to your compiled fast_align binary (defaults to FAST_ALIGN_BIN env var or 'fast_align' on PATH)
aligner = FastAlignWrapper(binary_path=os.getenv("FAST_ALIGN_BIN", "fast_align"))

pair = aligner.align_sentences("the cat sat", "le chat assis")

print(pair.get_aligned_targets(0))  # target indices aligned to source[0]
```

See `examples/` directory for more examples.

**FastAlign example script**: `examples/fast_align_example.py` (requires compiled `fast_align` binary).

### CLI: Alignment, Coverage Audits, Collocations

Keep generated coverage reports private. They can include document paths.
See the [coverage guide](docs/current/CLI.md#validate-reconstructed-output-coverage)
for regeneration and storage instructions.

Use the module CLI with `python -m bhaashik.align`, or the script CLI in
`scripts/current/run_word_aligner.py`. Both paths support tokenization,
sentence/file/directory alignment, refinement, coverage audits, and frequent
collocation extraction.

```bash
# Show command map and detailed command help
python -m bhaashik.align --help
python -m bhaashik.align coverage --help
python -m bhaashik.align collocations --help

# Quick test - align a single sentence pair
python -m bhaashik.align sentence \
  --src "the cat sat on the mat" \
  --tgt "le chat était sur le tapis"

# With logging (recommended for debugging)
python -m bhaashik.align --log-level INFO sentence \
  --src "the cat" --tgt "le chat"

# Using different BERT models (see docs/legacy/USAGE.md for historical examples)
python -m bhaashik.align sentence \
  --src "the cat" --tgt "le chat" \
  --awesome-model xlm-roberta-base \
  --device cuda

# Align file pair with progress logging
python -m bhaashik.align --log-level INFO --log-file alignment.log file \
  --src-file data/corpus.eng.tok \
  --tgt-file data/corpus.fra.tok \
  --output-dir output

# Align nested directories (mirrors structure)
python -m bhaashik.align dir \
  --src-dir data/eng --tgt-dir data/fra \
  --output-root output \
  --src-lang eng --tgt-lang fra \
  --verbose

# Using fast_align (statistical, external binary)
python -m bhaashik.align sentence \
  --src "the cat" --tgt "le chat" \
  --aligner fast \
  --fast-align-bin /path/to/fast_align

# Tokenize raw files (preprocessing step)
python -m bhaashik.align tokenize \
  --src-file data/corpus.eng --tgt-file data/corpus.fra \
  --src-lang eng --tgt-lang fra \
  --verbose

# Audit reconstructed A3.final coverage after a batch run
# Use a private location outside any checkout.
REPORT_DIR=$(mktemp -d /tmp/pyalign-coverage.XXXXXXXX) || exit 1
echo "$REPORT_DIR"
python -m bhaashik.align coverage \
  --data-root data \
  --output-root aligned \
  --pairs hin-ben \
  --expect-sym \
  --report-json "$REPORT_DIR/coverage-report.json" \
  --pair-csv "$REPORT_DIR/coverage-pairs.csv" \
  --missing-csv "$REPORT_DIR/coverage-missing.csv"

# Extract frequent aligned words and word groups
python -m bhaashik.align collocations \
  --alignment-root aligned \
  --output-root collocations \
  --pairs hin-ben \
  --threshold 5 \
  --direction both
```

**GPU Options:**
```bash
# Modern GPU (default)
--device cuda

# Legacy GPU with smaller model (GTX 1070)
--awesome-model distilbert-base-multilingual-cased --device cuda

# CPU mode (no GPU)
--device cpu
```

**Logging Options:**
```bash
--log-level {DEBUG,INFO,WARNING,ERROR,CRITICAL}  # Default: WARNING
--log-file alignment.log                          # Write logs to file
```

See [docs/current/CLI.md](docs/current/CLI.md) for the current CLI quickstart,
common usage scenarios, and detailed coverage/collocation examples. See
[docs/legacy/USAGE.md](docs/legacy/USAGE.md) for the historical CLI reference and
[docs/legacy/LOGGING_GUIDE.md](docs/legacy/LOGGING_GUIDE.md) for logging examples.

## Recreate on Another Machine (summary)

```bash
git clone --branch refactor/reconcile-pyalign --single-branch https://github.com/bhaashik/BhaashikPyAlign.git
cd BhaashikPyAlign
conda create -n bhaashik-pyalign python=3.12 -y
conda activate bhaashik-pyalign
pip install -e .
pip install sortedcontainers pytest pytest-cov
# Optional neural: pip install awesome-align
# Optional statistical: build fast_align (see docs) and set FAST_ALIGN_BIN or put on PATH
# Tests (set TMPDIR to a writable dir if needed): TMPDIR=./tmp pytest -q
```

## 📓 Interactive Tutorials (Jupyter Notebooks)

Try our interactive tutorials on Google Colab or Jupyter!

| Notebook | Description | Open in Colab |
|----------|-------------|---------------|
| **API Tutorial** | Manual alignment operations, GIZA++ format, Indic languages | [![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/bhaashik/BhaashikPyAlign/blob/refactor/reconcile-pyalign/notebooks/BhaashikPyAlign_API_Tutorial.ipynb) |
| **Auto-Alignment Tutorial** | Neural alignment with BERT, 104+ languages, batch processing | [![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/bhaashik/BhaashikPyAlign/blob/refactor/reconcile-pyalign/notebooks/BhaashikPyAlign_AutoAlign_Tutorial.ipynb) |

See [notebooks/README.md](notebooks/README.md) for details.

## Features

- **Generic Alignment API**: Support for any sequence type (words, phonemes, characters, etc.)
- **GIZA++ Integration**: Read/write GIZA++ A3.final format files
- **Neural Word Alignment**: Automatic alignment using awesome-align (multilingual BERT)
- **Universal BERT Support**: Use ANY BERT model from HuggingFace Hub (automatic fallback)
- **Statistical Word Alignment**: fast_align CLI wrapper support
- **Alignment Scoring**: GIZA++-style sentence-level scores from sub-word probabilities
- **Thread-Safe**: Concurrent data structures with RLock for multi-threaded applications
- **Bidirectional Tracking**: Maintains source↔target alignments automatically
- **Rich Manipulation**: Add/remove alignments, merge/split units, automatic reindexing
- **UTF-8 Support**: Full support for Indic languages (Devanagari, etc.)
- **Observer Pattern**: Property change events for GUI integration
- **GDFA Symmetrization**: Grow-Diag-Final-And heuristic for combining bidirectional alignments

## Documentation

### Quick Start
- [README.md](README.md) - This file (overview and quick examples)
- [docs/current/INSTALL.md](docs/current/INSTALL.md) - Installation guide for current environments
- [docs/current/DEPENDENCIES.md](docs/current/DEPENDENCIES.md) - Current dependency notes
- [docs/legacy/INSTALL-LEGACY-GPU.md](docs/legacy/INSTALL-LEGACY-GPU.md) - **Legacy GPU setup (GTX 1070, 1060, etc.)**
- [docs/legacy/USAGE.md](docs/legacy/USAGE.md) - **Historical CLI reference and usage guide**
- [docs/legacy/LOGGING_GUIDE.md](docs/legacy/LOGGING_GUIDE.md) - **Historical logging examples and troubleshooting**
- [docs/legacy/ALIGNMENT_SCORING.md](docs/legacy/ALIGNMENT_SCORING.md) - **Historical sentence-level alignment scores guide**

### Interactive Tutorials
- [notebooks/](notebooks/) - Jupyter tutorials for Google Colab
  - API Tutorial - Manual alignment operations, GIZA++ format
  - Auto-Alignment Tutorial - Neural alignment with BERT
- [examples/](examples/) - Python example scripts

### Detailed Guides
- [docs/legacy/AWESOME_ALIGN_INTEGRATION.md](docs/legacy/AWESOME_ALIGN_INTEGRATION.md) - Historical neural alignment guide
- [docs/legacy/BERT_MODEL_SUPPORT.md](docs/legacy/BERT_MODEL_SUPPORT.md) - **Universal BERT model support context**
- [docs/legacy/ALIGNMENT_SCORING.md](docs/legacy/ALIGNMENT_SCORING.md) - **Historical sentence-level alignment scores guide**
- [CLAUDE.md](CLAUDE.md) - Historical architecture and porting guide
- [docs/legacy/DOCUMENTATION.md](docs/legacy/DOCUMENTATION.md) - Historical documentation index

### Reference
- [current handoff](HANDOFF.md#regression-checks) - Regression commands and results
- [docs/legacy/PORTING_STATUS.md](docs/legacy/PORTING_STATUS.md) - Java -> Python mapping
- `../BhaashikAlignmentAPI/` - Original Java library

### Environment Files
- `config/current/environment.yml` - Current full Conda environment
- `config/current/environment-minimal.yml` - Current minimal Conda environment
- `config/legacy/environment-legacy-gpu.yml` - Legacy GPU environment context
- `config/legacy/requirements*.txt` - Legacy pip requirements retained for transition only

## Requirements

### Core Dependencies
- Python 3.12+
- sortedcontainers >= 2.4.0

### Optional Dependencies
- awesome-align >= 0.1.7 (for neural word alignment)
  - Includes PyTorch and multilingual BERT model (~700MB download on first use)

### Development Dependencies
- pytest >= 7.4.0 (for testing)
- pytest-cov >= 4.1.0 (for coverage reports)

## Project Structure

```
BhaashikPyAlign/
├── src/
│   ├── bhaashik/                   # Canonical namespace package
│   │   └── align/                  # Canonical public API
│   └── legacy/                     # Historical context retained outside runtime
├── config/
│   ├── current/                    # Current Conda environment manifests
│   └── legacy/                     # Legacy requirements/env manifests
├── scripts/
│   └── current/                    # Current standalone workflow scripts
├── packaging/
│   └── legacy/                     # Old setup.py/Dockerfile context
├── notebooks/                      # Jupyter tutorials
│   ├── BhaashikPyAlign_API_Tutorial.ipynb
│   ├── BhaashikPyAlign_AutoAlign_Tutorial.ipynb
│   └── README.md
├── examples/                       # Python examples
│   ├── basic_usage.py
│   └── awesome_align_example.py
├── tests/                          # Test suite
│   └── test_basic.py
├── docs/                           # Current docs plus legacy context
│   ├── current/                    # Current install/dependency docs
│   ├── ROOT-CLASSIFICATION.md
│   └── legacy/                     # Historical notes, handoffs, audits
└── scratch/                        # Local-only retained scratch material
```

## License

See project repository for license information.
