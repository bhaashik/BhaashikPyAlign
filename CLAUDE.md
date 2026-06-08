# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

BhaashikPyAlign is a Python API library for alignment of linguistic units (especially word alignment) from parallel corpora. It's a faithful Python port of the Java BhaashikAlignmentAPI library, extended with neural and statistical word alignment capabilities.

**Current Status**: ✅ **Version 5.0 - Production Ready**
- Migrated to src/bhaashik/ package layout with shortened module names
- All core functionality ported and tested
- Neural alignment via awesome-align with universal BERT model support
- Statistical alignment via fast_align
- Alignment scoring with GIZA++-style sentence-level scores
- Full UTF-8/Indic language support
- API follows Java BhaashikAlignmentAPI architecture patterns

**Package Structure**: Uses `src/bhaashik/` layout with shortened module names:
- `align_ds.py` (was: alignment_data_structure.py)
- `sent_pair.py` (was: word_aligned_sentence_string_pair.py)
- `giza_file.py` (was: gizappa3_final_file.py)
- `aligner.py` (was: word_aligner.py)
- etc. (see architecture section for full details)

## Development Commands

### Environment Setup
```bash
# Create conda environment
conda env create -f environment.yml
conda activate bhaashik
pip install -e .

# Or manual
conda create -n bhaashik python=3.12
conda activate bhaashik
pip install -e .[dev]  # includes testing tools
```

### Testing
```bash
pytest tests/                   # Run all tests
pytest tests/test_basic.py -v  # Specific test file
pytest --cov=bhaashik          # With coverage
TMPDIR=./tmp pytest            # Custom temp dir
```

### CLI Usage
```bash
# All commands use the new bhaashik package name
bhaashik-align --help
bhaashik-align sentence --src "the cat" --tgt "le chat"
bhaashik-align file --src-file data.eng.tok --tgt-file data.fra.tok --output-dir out/
bhaashik-align dir --src-dir data/eng --tgt-dir data/fra --output-root out/ --src-lang eng --tgt-lang fra
```

## Architecture

### New Package Layout (src/bhaashik/)
```
src/bhaashik/
  align/
    word/
      aligner.py           (was: word_aligner.py)
      model.py             (was: word_alignment_model.py)
      file_aligner.py      (was: file_word_aligner.py)
      dir_aligner.py       (was: dir_word_aligner.py)
      cli.py
    sent/__init__.py        (sentence alignment stub)
  dto/datastr/
    align_ds.py            (was: alignment_data_structure.py)
    align_block.py         (was: alignment_block.py)
    sent_pair.py           (was: word_aligned_sentence_string_pair.py)
    giza_file.py           (was: gizappa3_final_file.py)
    linked_map.py          (was: concurrent_linked_hash_map.py)
    pair_factory.py        (was: sentence_pair_factory.py)
    align_meta.py          (was: alignment_ds_metadata.py)
    pair_meta.py           (was: wrd_align_sen_pair_str_metadata.py)
    pair.py                (unchanged)
    conllu/                (CoNLL-U format support)
    functions/functions.py (merged: unary/binary/ternary)
  utils/
    scorer.py              (was: alignment_scorer.py)
    backends/
      awesome.py           (was: awesome_align_wrapper.py)
      transformers.py      (was: transformers_align_wrapper.py)
      fast_align.py        (was: fast_align_wrapper.py)
    gizapp_utils.py        (GDFA symmetrization)
    file_utils.py
    treebank_loader.py
    ssf_alignment_mapper.py
  preprocessing/
    tokenizer.py
    file_preprocessor.py

scripts/                   (moved from root level)
  align_hindi_bhojpuri.py
  run_aligner.py           (was: run_word_aligner.py)
  test_gdfa.py             (was: test_gdfa_only.py)

scratch/excluded/          (excluded from package)
  transfer/               (treebank annotation transfer)
  utils/                  (treebank alignment refinement)
  tests/test_annotation_transfer.py
```

### Import Changes (Update Your Code)

**Old** → **New**:
- `from bhaashik_py_align import WordAligner` → `from bhaashik import WordAligner`
- `from bhaashik_py_align.align.word.word_aligner import WordAligner` → `from bhaashik.align.word.aligner import WordAligner`
- `from bhaashik_py_align.utils.awesome_align_wrapper import AwesomeAlignWrapper` → `from bhaashik.utils.backends.awesome import AwesomeAlignWrapper`
- `from bhaashik_py_align.dto.datastr.word_aligned_sentence_string_pair import WordAlignedSentenceStringPair` → `from bhaashik.dto.datastr.sent_pair import WordAlignedSentenceStringPair`

**Module Name Changes**:
- `alignment_data_structure` → `align_ds`
- `word_aligned_sentence_string_pair` → `sent_pair`
- `gizappa3_final_file` → `giza_file`
- `concurrent_linked_hash_map` → `linked_map`
- `sentence_pair_factory` → `pair_factory`
- `alignment_ds_metadata` → `align_meta`
- `wrd_align_sen_pair_str_metadata` → `pair_meta`
- `alignment_scorer` → `scorer`
- `word_aligner` → `aligner`
- `word_alignment_model` → `model`
- `file_word_aligner` → `file_aligner`
- `dir_word_aligner` → `dir_aligner`

## Key Implementation Notes

### File Format Conventions
- **Parallel Files**: `corpus.eng` + `corpus.fra` (language code suffixes)
- **GIZA++ A3.final**: 3-line triplets (metadata, source, target with indices)
- **Output Files**: `basename.src-tgt.A3.final`, `basename.tgt-src.A3.final`, `basename.sym.A3.final`

### Thread Safety
- AlignmentDataStructure uses RLock for thread-safe bidirectional access
- ConcurrentLinkedHashMap provides ordered, thread-safe dict
- Symmetrization creates new objects (immutable)

### UTF-8 Encoding
**CRITICAL**: Always use `encoding='utf-8'` in file I/O for Indic language support.

### Alignment Scoring
- Automatic GIZA++-style scoring (normalized product of sub-word probabilities)
- Methods: `normalized_product` (default), `geometric_mean`, `average`, `log_prob`
- Stored in pair metadata, accessible via `pair.get_metadata().get_alignment_score()`

## Testing

Run tests after changes:
```bash
pytest tests/ -v          # All tests with verbose output
pytest --cov=bhaashik     # Coverage report
```

Well-tested: GIZA++ parsing, alignment operations, GDFA symmetrization, UTF-8/Indic support
Needs more coverage: awesome-align integration, file/directory alignment, tokenization preprocessing

## Related Projects

- **BhaashikAlignmentAPI** (Java): ../BhaashikAlignmentAPI
- **BilingualEmbeddings**: ../BilingualEmbeddings (cross-lingual embeddings)
- **SyntheticWrdAlignedUDTB**: ../SyntheticWrdAlignedUDTB (uses BhaashikPyAlign for alignment)

## Excluded (Scratch) Content

The `scratch/excluded/` directory contains code moved out of the main project:

**Treebank Annotation Transfer** (`transfer/`):
- Moved to SyntheticWrdAlignedUDTB project scope
- Classes: `HeuristicTransfer`, `TransferConfig`, `AlignmentStrategy`
- Not needed for core word alignment functionality

**Treebank-Based Alignment Refinement** (`utils/`):
- Moved to SyntheticWrdAlignedUDTB project scope
- Modules: `alignment_refiner.py`, `linguistic_heuristics.py`
- Uses SSF treebank annotations to refine word alignments
- Not needed for core alignment

**Test Coverage for Annotation Transfer** (`tests/test_annotation_transfer.py`):
- Moved to SyntheticWrdAlignedUDTB project scope

These are kept in the repository for reference during the transition but are NOT part of the main BhaashikPyAlign package.
