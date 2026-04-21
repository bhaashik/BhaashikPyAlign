# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project

BhaashikPyAlign is a Python word-alignment library for parallel corpora — a port of the Java BhaashikAlignmentAPI, extended with neural (awesome-align) and statistical (fast_align) backends. Version 0.5.0, 67/67 tests passing.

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
```

CLI entry point: `bhaashik-align` (aliases: `bhaashik-pyalign`, `bhaashik-py-align`)
Sub-commands: `tokenize`, `sentence`, `file`, `dir`

## Architecture

### Source layout (current/legacy split)

```
src/
  current/                           ← setuptools root ("" = "src/current")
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
    bhaashik_py_align/               ← shim, deprecated warning → bhaashik.align
    bhaashik_pyalign/                ← shim, deprecated warning → bhaashik.align
    bhaashik_align/                  ← shim, deprecated warning → bhaashik.align
  legacy/
    bhaashik_py_align/               ← legacy shim; __init__.py re-exports bhaashik.align
      dto/datastr/                   ← legacy source files (kept for deep backward compat)
      align/word/
      transfer/
      utils/
```

**Important**: `bhaashik` is a pkgutil namespace package shared with `BhaashikSSFPyAPI` (sibling project). When `BhaashikSSFPyAPI/src` is added to sys.path by `treebank.py`, `bhaashik.__path__` is extended so that `bhaashik.ssf` resolves correctly.

### setuptools configuration

`pyproject.toml` uses `package-dir = {"" = "src/current"}` with `packages.find.where = ["src/current", "src/legacy"]`. Pytest `pythonpath = ["src/current", "src/legacy"]` ensures both roots are on the path during tests.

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

## Detailed reference

`docs/legacy/CLAUDE.md` contains the exhaustive architecture guide, file-format specs, and CLI examples from the original port. Consult it for deep-dive details.
