# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

BhaashikPyAlign is a Python API library for alignment of linguistic units (especially word alignment) from parallel corpora. It's a faithful Python port of the Java BhaashikAlignmentAPI library, extended with neural and statistical word alignment capabilities.

**Current Status**: ✅ **Version 4.0 - Production Ready**
- All core functionality ported and tested
- Neural alignment via awesome-align with universal BERT model support
- Statistical alignment via fast_align
- Alignment scoring with GIZA++-style sentence-level scores
- Comprehensive CLI with tokenization, sentence, file, and directory modes
- Full UTF-8/Indic language support
- API follows Java BhaashikAlignmentAPI architecture patterns

**Target Use Cases**:
- Word alignment from parallel corpora (neural or statistical)
- Manual alignment correction tools (desktop or web)
- Automated alignment symmetrization pipelines (GDFA)
- Treebank development for low-resource languages

## Development Commands

### Environment Setup
```bash
# Create conda environment from environment.yml
conda env create -f environment.yml
conda activate bhaashik_py_align

# Or manual setup
conda create -n bhaashik_py_align python=3.12
conda activate bhaashik_py_align
pip install -e .
pip install sortedcontainers pytest pytest-cov

# Optional: Neural alignment
pip install awesome-align

# Optional: Statistical alignment (requires compilation)
# Download and compile fast_align from https://github.com/clab/fast_align
# Set FAST_ALIGN_BIN environment variable or add to PATH
```

### Testing
```bash
# Run all tests
pytest

# Run with verbose output
pytest -v

# Run specific test file
pytest tests/test_basic.py

# Run specific test
pytest tests/test_basic.py::TestWordAlignedSentenceStringPair::test_parse_giza_triplet

# Run with coverage
pytest --cov=bhaashik_py_align

# Set custom temp directory for tests (if /tmp not writable)
TMPDIR=./tmp pytest
```

### CLI Usage

The CLI follows the Java API architecture with support for parallel file pairs using language code suffixes (e.g., `.eng`, `.fra`, or `.eng.txt`, `.fra.txt`).

#### Tokenization (Preprocessing)
```bash
# Tokenize a file pair
bhaashik-align tokenize \
  --src-file data/corpus.eng \
  --tgt-file data/corpus.fra \
  --src-lang eng \
  --tgt-lang fra

# Tokenize nested directories (creates .tok files)
bhaashik-align tokenize \
  --src-dir data/eng \
  --tgt-dir data/fra \
  --src-lang eng \
  --tgt-lang fra \
  --verbose
```

#### Sentence Alignment
```bash
# Align a tokenized sentence pair (default: mBERT)
bhaashik-align sentence \
  --src "the cat sat" \
  --tgt "le chat assis"

# Use any BERT model from HuggingFace
bhaashik-align sentence \
  --src "the cat" \
  --tgt "le chat" \
  --awesome-model xlm-roberta-base \
  --device cuda

# Use smaller model for legacy GPUs
bhaashik-align sentence \
  --src "the cat" \
  --tgt "le chat" \
  --awesome-model distilbert-base-multilingual-cased \
  --device cuda

# With alignment scoring options
bhaashik-align --log-level INFO sentence \
  --src "the cat" \
  --tgt "le chat" \
  --scoring-method geometric_mean
```

#### File Alignment
```bash
# Align parallel files (one sentence per line)
# Creates .src-tgt.A3.final, .tgt-src.A3.final, .sym.A3.final in output directory
bhaashik-align file \
  --src-file data/corpus.eng.tok \
  --tgt-file data/corpus.fra.tok \
  --output-dir output/alignments \
  --verbose
```

#### Directory Alignment
```bash
# Align nested parallel directories with mirrored structure
# Output structure preserves input hierarchy
# Each leaf directory contains three files: forward, backward, symmetrized
bhaashik-align dir \
  --src-dir data/eng \
  --tgt-dir data/fra \
  --output-root output \
  --src-lang eng \
  --tgt-lang fra \
  --verbose

# With additional file extensions (e.g., .eng.txt)
bhaashik-align dir \
  --src-dir data/eng \
  --tgt-dir data/fra \
  --output-root output \
  --src-lang eng \
  --tgt-lang fra \
  --src-extension .txt \
  --tgt-extension .txt \
  --verbose
```

### Running Examples
```bash
# Basic manual alignment examples
python examples/basic_usage.py

# Neural alignment with awesome-align
python examples/awesome_align_example.py

# Statistical alignment with fast_align (requires binary)
export FAST_ALIGN_BIN=/path/to/fast_align
python examples/fast_align_example.py
```

## Architecture

### Package Structure (Following Java API Patterns)

```
bhaashik_py_align/
├── dto/datastr/              # Core data structures (ported from Java)
│   ├── alignment_data_structure.py    # Generic bidirectional alignment container
│   ├── alignment_block.py             # Simple alignment block extension
│   ├── word_aligned_sentence_string_pair.py  # GIZA++ sentence pair
│   ├── gizappa3_final_file.py         # GIZA++ file container
│   ├── sentence_pair_factory.py       # Factory for creating pairs
│   ├── pair.py                        # Generic pair container
│   ├── concurrent_linked_hash_map.py  # Thread-safe ordered map
│   ├── alignment_ds_metadata.py       # Metadata storage
│   ├── wrd_align_sen_pair_str_metadata.py  # Sentence pair metadata
│   └── utils/functions/               # Function abstractions
│       ├── unary_function.py
│       ├── binary_function.py
│       └── ternary_function.py
├── utils/                    # Utility modules (ported from Java)
│   ├── gizapp_utils.py              # GDFA symmetrization algorithm
│   ├── file_utils.py                # File I/O utilities
│   ├── awesome_align_wrapper.py     # Neural aligner wrapper (awesome-align)
│   ├── transformers_align_wrapper.py # Universal BERT model aligner
│   ├── fast_align_wrapper.py        # Statistical aligner wrapper
│   └── alignment_scorer.py          # Alignment scoring (GIZA++ style)
└── align/                    # High-level alignment API (v4.0)
    ├── preprocessing/               # Tokenization preprocessing
    │   ├── tokenizer.py            # Tokenization strategies
    │   └── file_preprocessor.py    # File/directory tokenization
    └── word/                        # Word alignment API
        ├── word_alignment_model.py # Alignment backend enum
        ├── word_aligner.py         # Core alignment API
        ├── file_word_aligner.py    # File pair alignment
        ├── dir_word_aligner.py     # Directory traversal (mirrored structure)
        └── cli.py                  # CLI interface
```

### Key Design Principles (From Java API)

1. **Parallel File Pairs**: Files have matching basenames with language code suffixes
   - `corpus.eng` and `corpus.fra`
   - `corpus.eng.txt` and `corpus.fra.txt`
   - One sentence per line, parallel by line number

2. **Mirrored Directory Structure**: Output preserves input hierarchy
   ```
   Input:
     data/eng/chapter1/file.eng
     data/fra/chapter1/file.fra

   Output:
     output/chapter1/
       file.src-tgt.A3.final  (forward)
       file.tgt-src.A3.final  (backward)
       file.sym.A3.final      (symmetrized)
   ```

3. **Tokenization as Preprocessing**: Separate step creates `.tok` files
   - Input: `corpus.eng` → Output: `corpus.eng.tok`
   - Alignment operates on tokenized files

4. **Bidirectional Alignment**: Every alignment generates forward, backward, and symmetrized outputs

### Core Components

#### AlignmentDataStructure (Java Port)
Generic thread-safe data structure for bidirectional alignments between linguistic units.

**Key Features**:
- Bidirectional alignment tracking (`src_to_tgt` and `tgt_to_src` dicts)
- Thread-safe with RLock
- Observer pattern for property change events
- Automatic reindexing after modifications
- Generic type parameters: `S`, `T`, `U`, `V`

#### WordAlignedSentenceStringPair (Java Port)
Specialization for word-aligned sentence pairs. Parses/generates GIZA++ A3.final format.

**GIZA++ Format** (3-line triplet):
```
# Sentence pair (N) source length X target length Y alignment score : Z
source word1 word2 word3 ...
target1 ({ src_idx1 src_idx2 }) target2 ({ src_idx3 }) ...
```

**Index Conventions**:
- Source indices: 0-based (internal)
- Target indices in file: 1-based (1 reserved for NULL)
- Internally uses 0-based for both

#### GIZAPPUtils - GDFA Symmetrization (Java Port)
Implements Grow-Diag-Final-And heuristic:
1. Start with intersection of forward and backward
2. Iteratively grow by adding neighbors from union
3. Final pass adds remaining alignments
4. Ensures bidirectional consistency

#### WordAligner (v4.0 Core API)
High-level alignment API operating on tokenized sentences.

```python
from bhaashik_py_align import WordAligner, WordAlignmentModel

# Using default awesome-align
aligner = WordAligner(model=WordAlignmentModel.AWESOME_ALIGN)
fwd, bwd, sym = aligner.align_bidirectional("the cat", "le chat")

# Using any BERT model from HuggingFace
aligner = WordAligner(
    model=WordAlignmentModel.AWESOME_ALIGN,
    awesome_model="xlm-roberta-base",  # or any HuggingFace model
    device="cuda"
)

# With alignment scoring (automatic by default)
fwd, bwd, sym = aligner.align_bidirectional("the cat", "le chat")
print(f"Forward score: {fwd.get_metadata().get_alignment_score()}")
```

#### FileWordAligner (v4.0 API)
Aligns parallel file pairs with language code suffixes.

```python
from bhaashik_py_align import FileWordAligner, WordAligner

aligner = WordAligner()
file_aligner = FileWordAligner(aligner)
fwd, bwd, sym = file_aligner.align_file_pair(
    Path("corpus.eng.tok"),
    Path("corpus.fra.tok"),
    Path("output")
)
```

#### DirectoryWordAligner (v4.0 API)
Traverses nested parallel directories with mirrored output structure.

```python
from bhaashik_py_align import DirectoryWordAligner, WordAligner

aligner = WordAligner()
dir_aligner = DirectoryWordAligner(aligner)
processed, skipped = dir_aligner.align_directories(
    Path("data/eng"),
    Path("data/fra"),
    Path("output"),
    src_lang="eng",
    tgt_lang="fra",
    src_extension=".txt",  # Optional: for .eng.txt files
    verbose=True
)
```

### Design Patterns (From Java API)

1. **Bidirectional Alignment**: All alignments stored in both directions, kept synchronized
2. **Thread Safety**: Uses `threading.RLock` for concurrent access
3. **Observer Pattern**: Property change callbacks for GUI integration
4. **Factory Pattern**: `SentencePairFactory` for creating sentence pairs
5. **Generic Types**: `typing.Generic` for flexible linguistic unit types
6. **Immutability**: Symmetrization creates new objects (doesn't modify originals)
7. **Strategy Pattern**: Tokenizer and aligner backends swappable
8. **Mirror Structure**: Directory operations preserve hierarchy

## File Format Conventions

### Parallel File Naming
Files must have matching basenames with language code suffixes:
- Basic: `filename.eng`, `filename.fra`
- With extension: `filename.eng.txt`, `filename.fra.txt`
- Tokenized: `filename.eng.tok`, `filename.fra.tok`

### GIZA++ A3.final Format
Each sentence pair is a 3-line triplet:

**Line 1** (metadata):
```
# Sentence pair (N) source length X target length Y alignment score : Z
```

**Line 2** (source):
```
source word1 word2 word3 ...
```

**Line 3** (target with alignments):
```
target1 ({ src_idx1 src_idx2 }) target2 ({ src_idx3 }) ...
```

### Output File Naming
Three files generated for each input pair:
- `basename.src-tgt.A3.final` - Forward alignment (source→target)
- `basename.tgt-src.A3.final` - Backward alignment (target→source)
- `basename.sym.A3.final` - Symmetrized alignment (GDFA)

## Key Implementation Notes

### Thread Safety
- All AlignmentDataStructure operations protected by RLock
- ConcurrentLinkedHashMap provides thread-safe ordered dict
- Symmetrization is immutable (creates new objects)

### UTF-8 Encoding
**CRITICAL for Indic languages**: Always use `encoding='utf-8'` in all file I/O operations.

### Tokenization
- Default: whitespace tokenization
- IndicNLP: Indic language-specific (requires `indic-nlp-library`)
- Custom: User-provided callable
- Preprocessing creates `.tok` files alongside originals

### Directory Traversal
- Discovers parallel files by matching basenames and language codes
- Preserves directory hierarchy in output
- Places all three files (forward, backward, sym) in mirrored leaf directories

### Alignment Scoring
- **Automatic**: Scores computed by default for all alignments
- **GIZA++ Style**: Normalized products of sub-word alignment probabilities
- **Multiple Methods**: Normalized product (default), geometric mean, average, log probability
- **Stored in Metadata**: Access via `pair.get_metadata().get_alignment_score()`
- **CLI Control**: Use `--compute-scores` (default) or `--no-compute-scores` to disable
- **Scoring Method**: Use `--scoring-method {normalized_product,geometric_mean,average,log_prob}`
- See [ALIGNMENT_SCORING.md](ALIGNMENT_SCORING.md) for details

## Common Development Tasks

### Adding a New Alignment Backend
1. Create wrapper in `bhaashik_py_align/utils/`
2. Implement method returning `WordAlignedSentenceStringPair`
3. Add to `WordAlignmentModel` enum in `align/word/word_alignment_model.py`
4. Update `WordAligner.__init__()` in `align/word/word_aligner.py` to support new backend
5. Add CLI arguments in `align/word/cli.py` if needed
6. Add tests and documentation

**Note**: Recent wrappers like `TransformersAlignWrapper` show how to support any HuggingFace model with automatic fallback.

### Adding a New Tokenizer
1. Add to `TokenizerChoice` enum in `align/preprocessing/tokenizer.py`
2. Implement tokenization logic in `Tokenizer.tokenize()`
3. Update CLI if needed
4. Add tests

### Extending AlignmentDataStructure
1. Subclass `AlignmentDataStructure` (see `AlignmentBlock` example)
2. Override necessary methods
3. Maintain thread safety (use `with self._lock:`)
4. Call `super()` methods where appropriate
5. Add factory method if needed

## Testing Guidelines

### Test Structure
- `tests/test_basic.py`: Core functionality (AlignmentDataStructure, GIZA++ parsing, GDFA, fast_align wrapper stub)
- `tests/test_integration_giza.py`: GIZA++ file I/O integration tests
- Use `pytest.fixture` for shared test data
- Use `tmp_path` fixture for file operations

### Well-tested Components
- GIZA++ parsing/serialization
- Alignment add/remove operations
- GDFA symmetrization
- UTF-8/Indic language support
- fast_align wrapper (with stub for testing)

### Areas Needing More Tests
- awesome-align integration (requires model download)
- TransformersAlignWrapper (universal BERT support)
- Alignment scoring methods
- File/directory alignment (FileWordAligner, DirectoryWordAligner)
- Tokenization preprocessing
- Thread safety under concurrent access
- Property change observers
- Error handling (malformed input)

## Related Projects

- **BhaashikAlignmentAPI**: Java source at `../BhaashikAlignmentAPI`
- See `../BhaashikAlignmentAPI/CLAUDE.md` for original Java architecture
- See `../BhaashikAlignmentAPI/USAGE.md` for Java usage examples

## Environment Notes

**WSL2 Considerations**:
- Running in WSL2 Ubuntu 24.04 on Windows 11
- File paths use `/mnt/d/` format for Windows drives
- JDK preference: Can use Windows 11 host JDK if needed (per user config)
- Ensure cross-platform path handling with `pathlib.Path`

## Documentation

- **[README.md](README.md)**: Installation, quick start, examples
- **[USAGE.md](USAGE.md)**: Complete CLI and API reference with all options
- **[AWESOME_ALIGN_INTEGRATION.md](AWESOME_ALIGN_INTEGRATION.md)**: Neural alignment guide
- **[BERT_MODEL_SUPPORT.md](BERT_MODEL_SUPPORT.md)**: Universal BERT model support (ANY HuggingFace model)
- **[ALIGNMENT_SCORING.md](ALIGNMENT_SCORING.md)**: Sentence-level alignment scores (GIZA++ style)
- **[LOGGING_GUIDE.md](LOGGING_GUIDE.md)**: Logging examples and troubleshooting
- **[INSTALL.md](INSTALL.md)**: Detailed installation instructions
- **[INSTALL-LEGACY-GPU.md](INSTALL-LEGACY-GPU.md)**: Legacy GPU setup (GTX 1070, 1060, etc.)
- **[DOCUMENTATION.md](DOCUMENTATION.md)**: Complete documentation index
- **[TEST_REPORT.md](TEST_REPORT.md)**: Test results and coverage
- **notebooks/**: Interactive Jupyter tutorials
- **examples/**: Working code examples
