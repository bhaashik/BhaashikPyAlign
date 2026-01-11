# BhaashikPyAlign

A Python API library for alignment of linguistic units based on parallel data, such as word alignment, using libraries such as awesome-align. Also meant to be used as the base for using such aligned data.

## Overview

This library is a Python port of the Java API **BhaashikAlignmentAPI** (located in `../BhaashikAlignmentAPI`). The purpose is to completely reproduce, in structure as well as in function, the BhaashikAlignmentAPI library while maintaining Pythonic code practices.

### Goals

1. **Faithful Port**: Reproduce the Java library's structure and functionality in Python
2. **Object-Oriented Design**: Use OOP principles while remaining Pythonic
3. **awesome-align Integration**: Extend with Python's awesome-align library for word alignment
4. **Deep Learning Ready**: Serve as basis for DL models at various linguistic granularities
5. **Web Frontend Support**: Backend for React-based manual alignment correction tools

## Current Status

✅ **FULLY FUNCTIONAL & TESTED** - All core functionality ported and verified!

- ✅ 11/11 unit tests passing
- ✅ All examples working
- ✅ UTF-8/Indic languages tested
- ✅ GDFA symmetrization verified

See [TEST_REPORT.md](TEST_REPORT.md) for test results.

### Completed Components

- ✅ Core data structures (AlignmentDataStructure, Pair, metadata classes)
- ✅ Thread-safe operations with RLock
- ✅ GIZA++ A3.final format parser (WordAlignedSentenceStringPair)
- ✅ GIZAPPA3FinalFile (file container for multiple sentence pairs)
- ✅ GIZAPPUtils (GDFA symmetrization algorithm)
- ✅ Property change event system (observer pattern)
- ✅ Function abstractions for operations
- ✅ Factory pattern for sentence pair creation
- ✅ awesome-align integration (neural word alignment)
- ✅ Comprehensive testing (11/11 unit tests passing)
- ✅ Example scripts and documentation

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

```bash
# Create conda environment
conda create -n bhaashik_py_align python=3.12
conda activate bhaashik_py_align

# Install core dependencies
pip install sortedcontainers>=2.4.0

# Optional: Install awesome-align for neural word alignment
pip install awesome-align

# Optional: Install fast_align (compile binary from https://github.com/clab/fast_align)
# Ensure the compiled 'fast_align' executable is on your PATH or export FAST_ALIGN_BIN=/path/to/fast_align.

# Optional: Install Indic NLP tokenizer support
pip install indic-nlp-library

# Install in development mode
pip install -e .
```

## Quick Examples

### Example 1: Parse GIZA++ Format

```python
from bhaashik_py_align import WordAlignedSentenceStringPair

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
from bhaashik_py_align import AwesomeAlignWrapper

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
from bhaashik_py_align import FastAlignWrapper
import os

# Point to your compiled fast_align binary (defaults to FAST_ALIGN_BIN env var or 'fast_align' on PATH)
aligner = FastAlignWrapper(binary_path=os.getenv("FAST_ALIGN_BIN", "fast_align"))

pair = aligner.align_sentences("the cat sat", "le chat assis")

print(pair.get_aligned_targets(0))  # target indices aligned to source[0]
```

See `examples/` directory for more examples.

**FastAlign example script**: `examples/fast_align_example.py` (requires compiled `fast_align` binary).

### CLI: Word Alignment (sentences, files, directories)

The CLI is available as `bhaashik-align` after install, or via module path `bhaashik_py_align.align.word.align_pipeline`. Examples:

```bash
# Align a single sentence pair (prints forward/backward/symmetrized)
python -m bhaashik_py_align.align.word.align_pipeline sentence \
  --src "the cat sat" --tgt "le chat assis"

# Same via console entry point
bhaashik-align sentence --src "the cat sat" --tgt "le chat assis"

# Align a file pair (one sentence per line)
python -m bhaashik_py_align.align.word.align_pipeline file \
  --src-file data/src.txt \
  --tgt-file data/tgt.txt \
  --output-dir out \
  --aligner awesome

bhaashik-align file \
  --src-file data/src.txt \
  --tgt-file data/tgt.txt \
  --output-dir out

# Align parallel nested directories, preserving structure, writing forward/backward/sym .A3.final
python -m bhaashik_py_align.align.word.align_pipeline dir \
  --src-dir data/eng \
  --tgt-dir data/fra \
  --output-root out \
  --src-lang eng --tgt-lang fra \
  --aligner fast \
  --verbose

bhaashik-align dir \
  --src-dir data/eng \
  --tgt-dir data/fra \
  --output-root out \
  --src-lang eng --tgt-lang fra \
  --aligner fast \
  --verbose

# Optional tokenizer controls (whitespace default, IndicNLP requires indic-nlp-library)
bhaashik-align sentence \
  --src "मैं घर जाता हूं" --tgt "हम घर जाईं" \
  --tokenizer indicnlp --src-lang-code hi --tgt-lang-code bho
```

## Recreate on Another Machine (summary)

```bash
git clone https://github.com/YOUR_USERNAME/BhaashikPyAlign.git
cd BhaashikPyAlign
conda create -n bhaashik_py_align python=3.12 -y
conda activate bhaashik_py_align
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
| **API Tutorial** | Manual alignment operations, GIZA++ format, Indic languages | [![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/YOUR_USERNAME/BhaashikPyAlign/blob/main/notebooks/BhaashikPyAlign_API_Tutorial.ipynb) |
| **Auto-Alignment Tutorial** | Neural alignment with BERT, 104+ languages, batch processing | [![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/YOUR_USERNAME/BhaashikPyAlign/blob/main/notebooks/BhaashikPyAlign_AutoAlign_Tutorial.ipynb) |

See [notebooks/README.md](notebooks/README.md) for details.

## Features

- **Generic Alignment API**: Support for any sequence type (words, phonemes, characters, etc.)
- **GIZA++ Integration**: Read/write GIZA++ A3.final format files
- **Neural Word Alignment**: Automatic alignment using awesome-align (multilingual BERT)
- **Statistical Word Alignment**: fast_align CLI wrapper support
- **Thread-Safe**: Concurrent data structures with RLock for multi-threaded applications
- **Bidirectional Tracking**: Maintains source↔target alignments automatically
- **Rich Manipulation**: Add/remove alignments, merge/split units, automatic reindexing
- **UTF-8 Support**: Full support for Indic languages (Devanagari, etc.)
- **Observer Pattern**: Property change events for GUI integration
- **GDFA Symmetrization**: Grow-Diag-Final-And heuristic for combining bidirectional alignments

## Documentation

### Quick Start
- [README.md](README.md) - This file
- [INSTALL.md](INSTALL.md) - Fast path to recreate env on a new machine
- [notebooks/](notebooks/) - Interactive Jupyter tutorials for Google Colab
- [examples/](examples/) - Python example scripts

### Detailed Guides
- [AWESOME_ALIGN_INTEGRATION.md](AWESOME_ALIGN_INTEGRATION.md) - Complete neural alignment guide
- [CLAUDE.md](CLAUDE.md) - Architecture and porting guide
- [DOCUMENTATION.md](DOCUMENTATION.md) - Complete documentation index

### Reference
- [TEST_REPORT.md](TEST_REPORT.md) - Test results and coverage
- [PORTING_STATUS.md](PORTING_STATUS.md) - Java → Python mapping
- `../BhaashikAlignmentAPI/` - Original Java library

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
├── bhaashik_py_align/              # Main library
│   ├── dto/datastr/                # Core data structures
│   │   ├── alignment_data_structure.py
│   │   ├── word_aligned_sentence_string_pair.py
│   │   ├── gizappa3_final_file.py
│   │   ├── pair.py
│   │   └── utils/functions/        # Function abstractions
│   └── utils/                      # Utility classes
│       ├── gizapp_utils.py         # GDFA symmetrization
│       └── awesome_align_wrapper.py # Neural alignment
├── notebooks/                      # Jupyter tutorials
│   ├── BhaashikPyAlign_API_Tutorial.ipynb
│   ├── BhaashikPyAlign_AutoAlign_Tutorial.ipynb
│   └── README.md
├── examples/                       # Python examples
│   ├── basic_usage.py
│   └── awesome_align_example.py
├── tests/                          # Test suite
│   └── test_basic.py
└── docs/                           # Documentation
    ├── README.md
    ├── CLAUDE.md
    ├── AWESOME_ALIGN_INTEGRATION.md
    └── ... (11 markdown files total)
```

## License

See project repository for license information.
