# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project

BhaashikPyAlign is a Python word-alignment library for parallel corpora — a port of the Java BhaashikAlignmentAPI, extended with neural (awesome-align) and statistical (fast_align) backends. Version 0.5.0, 96/96 tests passing.

The library provides multiple alignment backends:
- **Neural** (awesome-align): Multilingual BERT-based, ~104 languages, download model on first use
- **Statistical** (fast_align): Lightweight, external binary dependency
- **Transformers**: Universal BERT model support via HuggingFace Hub
- **Manual GIZA++**: Parse/write A3.final format files directly

## Quick Setup

```bash
# Minimal (core only)
pip install -e .

# With neural alignment (PyTorch, BERT models ~700MB)
pip install -e ".[neural]"

# For development
pip install -e ".[dev]"

# Full environment with Conda (includes all optional dependencies)
conda env create -f config/current/environment.yml
conda activate bhaashik-pyalign
pip install -e ".[dev]"
```

## Commands

```bash
# Install (editable, all extras)
pip install -e ".[all]"

# Install with specific extras
pip install -e ".[neural]"   # awesome-align / PyTorch
pip install -e ".[indic]"    # Indic language tokenization
pip install -e ".[dev]"      # lint/test tools

# Full conda environment
conda env create -f config/current/environment.yml
conda activate bhaashik-pyalign

# Run all tests
pytest

# Run single test file
pytest tests/test_basic.py

# Run single test
pytest tests/test_basic.py::TestWordAlignedSentenceStringPair::test_parse_giza_triplet

# With coverage
pytest --cov=bhaashik.align

# If /tmp is not writable
TMPDIR=./tmp pytest

# Lint
black .
ruff check .
pylint src/
mypy src/

# Type checking
mypy src/bhaashik --ignore-missing-imports
```

### Testing Strategy

```bash
# Fast smoke test (just CLI help and basic imports)
pytest tests/test_cli_help.py tests/test_bhaashik_align_alias.py -v

# Core data structure tests (GIZA++, CoNLL-U, alignment operations)
pytest tests/test_basic.py tests/test_conllu.py tests/test_integration_giza.py -v

# Feature tests (annotation transfer, collocations, coverage)
pytest tests/test_annotation_transfer.py tests/test_frequent_collocations.py tests/test_check_word_alignment_coverage.py -v

# API and backend tests (aligner API, file alignment)
pytest tests/test_api_aligner.py tests/test_batch_word_align_script.py -v

# All tests with coverage
pytest --cov=bhaashik.align --cov-report=html --cov-report=term

# Run specific test class or method
pytest tests/test_basic.py::TestWordAlignedSentenceStringPair::test_parse_giza_triplet -xvs
```

## CLI Entry Points

Entry point: `bhaashik-align` (aliases: `bhaashik-pyalign`, `bhaashik-py-align`)

Main sub-commands: `sentence`, `file`, `dir`, `tokenize`, `coverage`, `collocations`

### Common CLI Usage

```bash
# Show all commands
bhaashik-align --help

# Align a single sentence pair (neural, default)
bhaashik-align sentence \
  --src "the cat sat on the mat" \
  --tgt "le chat était sur le tapis" \
  --log-level INFO

# Align a sentence pair with fast_align (statistical)
bhaashik-align sentence \
  --src "the cat" --tgt "le chat" \
  --aligner fast \
  --fast-align-bin /path/to/fast_align

# Align file pair with progress logging
bhaashik-align file \
  --src-file data/corpus.eng.tok \
  --tgt-file data/corpus.fra.tok \
  --output-dir output \
  --aligner awesome \
  --device cuda \
  --log-level INFO

# Align all file pairs in nested directories
bhaashik-align dir \
  --src-dir data/eng --tgt-dir data/fra \
  --output-root output \
  --src-lang eng --tgt-lang fra \
  --aligner awesome

# Tokenize files before alignment (preprocessing)
bhaashik-align tokenize \
  --src-file corpus.eng --tgt-file corpus.fra \
  --src-lang eng --tgt-lang fra

# Audit alignment coverage after batch run
REPORT_DIR=$(mktemp -d /tmp/pyalign-coverage.XXXXXXXX) || exit 1
echo "$REPORT_DIR"
bhaashik-align coverage \
  --data-root data \
  --output-root aligned \
  --pairs hin-ben \
  --expect-sym \
  --report-json "$REPORT_DIR/coverage-report.json"

# Extract frequent aligned collocations
bhaashik-align collocations \
  --alignment-root aligned \
  --output-root collocations \
  --pairs hin-ben \
  --threshold 5
```

**Logging**: Add `--log-level {DEBUG,INFO,WARNING,ERROR}` to any command (default: WARNING). Use `--log-file alignment.log` to write to a file.

**GPU/Device**: Use `--device cuda` for GPU (default), `--device cpu` for CPU mode. For older GPUs, try `--awesome-model distilbert-base-multilingual-cased`.

## External Dependencies

### fast_align (Optional, for Statistical Alignment)

If using `--aligner fast`, you must install the fast_align binary:

```bash
# Clone and build
git clone https://github.com/clab/fast_align.git
cd fast_align
mkdir build && cd build
cmake ..
make

# Either add to PATH or set environment variable
export FAST_ALIGN_BIN=/path/to/fast_align/build/fast_align

# Verify
$FAST_ALIGN_BIN --help
```

The binary is **not** installed automatically via pip. If you forget to set `FAST_ALIGN_BIN` or it's not on PATH, the error will be clear: `FileNotFoundError: fast_align binary not found`.

## Gotchas and Common Issues

**TMPDIR when testing**: If `/tmp` is not writable (common in restricted environments), set `TMPDIR=./tmp` before running pytest:
```bash
TMPDIR=./tmp pytest
```

**awesome-align first use**: The neural model (~700MB) downloads on first use and may take 2-3 minutes. Progress is logged.

**Namespace package**: `bhaashik` is a shared namespace package. When `BhaashikSSFPyAPI/src` is on sys.path, `bhaashik.ssf` becomes available automatically. This is handled transparently by `treebank.py`.

## Architecture

### Source layout (current/legacy split)

```
src/
  bhaashik/
    __init__.py                    ← pkgutil.extend_path namespace package
    align/                         ← canonical implementation (import from here)
      core/         ds, block, pair, align_pair, hash_map, pair_factory, pair_meta
      formats/      giza.py (GIZAPPA3FinalFile + GIZAPPUtils merged), conllu/
      transfer/     config, strategy, heuristic
      utils/        files, scorer, refiner, heuristics, treebank, ssf
      backends/     awesome, fast, transformers, bilingual (all optional)
      preprocess/   tokenizer (Tokenizer + WordTokenizer), preprocessor
      api/          model, aligner, file_aligner, dir_aligner, pipeline, cli
      web/django/   apps, payloads, views, urls
      cli.py        → api/cli:main
      __main__.py   guarded by __name__ == "__main__"
  legacy/                          ← retained historical context outside runtime
```

**Important**: `bhaashik` is a pkgutil namespace package shared with `BhaashikSSFPyAPI` (sibling project). When `BhaashikSSFPyAPI/src` is added to sys.path by `treebank.py`, `bhaashik.__path__` is extended so that `bhaashik.ssf` resolves correctly.

### setuptools configuration

`pyproject.toml` uses `package-dir = {"" = "src"}` with
`packages.find.where = ["src", "src/legacy"]`. Pytest `pythonpath = ["src",
"src/legacy"]` ensures both roots are on the path during tests.

### Core data flow

1. **Input**: parallel text files with language-code suffixes (e.g. `corpus.eng` / `corpus.fra`), one sentence per line.
2. **Tokenization** (optional): produces `.tok` variants via `preprocess/`.
3. **Alignment**: three output files per pair — `src-tgt.A3.final` (forward), `tgt-src.A3.final` (backward), `sym.A3.final` (symmetrized via GDFA in `formats/giza.py`).
4. **Post-processing** (optional): refinement with UD heuristics, annotation transfer to CoNLL-U.

### Key canonical modules

| New path | Role |
|---|---|
| `core/ds.py` | Thread-safe bidirectional alignment container (RLock + ConcurrentLinkedHashMap) |
| `core/align_pair.py` | GIZA++ A3.final format parser/writer for a single sentence pair |
| `formats/giza.py` | Multi-sentence container + GDFA symmetrization (merged from two legacy files) |
| `core/pair_factory.py` | Factory for sentence-pair objects |
| `api/aligner.py` | High-level word-alignment API |
| `api/file_aligner.py` | File-pair alignment |
| `api/dir_aligner.py` | Recursive directory alignment |
| `api/pipeline.py` | Full pipeline (tokenize → align → symmetrize) |
| `backends/awesome.py` | Neural alignment (optional, requires torch) |
| `backends/fast.py` | Statistical alignment; requires `fast_align` binary |
| `backends/transformers.py` | Universal BERT model support |
| `formats/conllu/` | CoNLL-U format (parser, writer, token/sentence types) |
| `transfer/heuristic.py` | UD annotation transfer engine |
| `preprocess/tokenizer.py` | Whitespace / Indic tokenizers (Tokenizer + WordTokenizer) |

### Format details

**GIZA++ A3.final** (3 lines per sentence pair):
```
# Sentence pair (N) source length X target length Y alignment score : Z
source_word1 source_word2 ...
target1 ({ src_idx }) target2 ({ src_idx1 src_idx2 }) NULL ({ ... })
```
- Source indices in the file are **1-based** (1 = NULL); converted to **0-based** internally.
- Target positions are **0-based** internally.

**Optional dependency feature flags** (check before using):
- `AWESOME_ALIGN_AVAILABLE`
- `FAST_ALIGN_AVAILABLE`
- `BILINGUAL_TRANSFORMER_AVAILABLE`
- `ALIGN_CLI_AVAILABLE`

### Design patterns

- **Strategy**: `WordAlignmentModel` enum selects backend; `TokenizerChoice` enum selects tokenizer.
- **Factory**: `SentencePairFactory` abstracts sentence-pair construction.
- **Observer**: `AlignmentDataStructure` fires property-change callbacks.
- **Thread safety**: all alignment mutations go through `threading.RLock`; symmetrization returns new objects.

### Django bridge

`bhaashik.align.web.django` — lightweight web hosting bridge. Mount at `tools/align` in `urls.py`. Provides HTML dashboard, JSON overview, and sample alignment endpoints.

## Common Development Tasks

**Add a new CLI sub-command**:
1. Add the command implementation to `api/cli.py` or a new `api/cli_*.py` module
2. Register in the argument parser within `api/cli.py:main()`
3. Add tests in `tests/test_*.py`

**Add a new alignment backend**:
1. Create `backends/newbackend.py` implementing the alignment interface
2. Update `api/model.py` to add a new `WordAlignmentModel` enum value
3. Update `api/aligner.py` to instantiate the new backend
4. Add optional dependency to `pyproject.toml` under `[project.optional-dependencies]`
5. Add feature flag check (e.g., `NEWBACKEND_AVAILABLE`) before importing

**Refactor or extend format support**:
- GIZA++ format: `formats/giza.py` (3-line triplets, 1-based source indices)
- CoNLL-U format: `formats/conllu/` (round-trip parser/writer)
- Format specs: consult `docs/legacy/CLAUDE.md` for full details

**Coverage and quality checks**:
```bash
# Check test coverage
pytest --cov=bhaashik.align --cov-report=term-missing

# Run linters
black --check .
ruff check .
pylint src/bhaashik/align

# Type checking (Python 3.12+)
mypy src/bhaashik --ignore-missing-imports
```

## Detailed reference

`docs/legacy/CLAUDE.md` contains the exhaustive architecture guide, file-format specs, CLI examples, and a detailed Java→Python mapping from the original port. Consult it for deep-dive details on data structures, alignment scoring, and format internals.
