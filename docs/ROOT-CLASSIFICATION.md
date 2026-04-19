# Root Classification For BhaashikPyAlign

## Purpose

This document captures the first consolidation pass for the PyAlign repo root.
The goal is to make the canonical alignment package, the compatibility
namespaces, the bridge material, and the generated local artifacts visibly
separate.

PyAlign is an active alignment library, so the current shape is already mostly
usable. The consolidation work here is primarily about naming clarity and
current-vs-legacy separation.

## Current Supported Roots

These roots belong to the current supported PyAlign surface:

- `src/bhaashik/`
  - canonical `bhaashik.align` package tree
- `tests/`
  - current unit and integration tests
- `Django/`
  - current Django bridge contract and host metadata
- `examples/`
  - runnable alignment examples
- `notebooks/`
  - current tutorial and workflow notebooks
- `input/`
  - sample alignment inputs used by examples and tests
- `README.md`
- `pyproject.toml`
- `setup.py`
- `LICENSE`
- `run_word_aligner.py`
- `align_hindi_bhojpuri.py`
- `test_gdfa_only.py`

## Compatibility And Transitional Material

These items still work and should remain supported during the transition, but
they are not the long-term canonical surface:

- `src/bhaashik_py_align/`
  - compatibility namespace and transitional import path
- `src/bhaashik_align/`
  - legacy distribution-style namespace
- `src/bhaashik_pyalign/`
  - alternate legacy namespace spelling
- `requirements.txt`
- `requirements-dev.txt`
- `requirements-optional.txt`
- `environment.yml`
- `environment-minimal.yml`
- `environment-legacy-gpu.yml`
- `CLAUDE.md`
- `ALIGNMENT_SCORING.md`
- `AWESOME_ALIGN_INTEGRATION.md`
- `BERT_MODEL_SUPPORT.md`
- `DEPENDENCIES.md`
- `DOCUMENTATION.md`
- `HANDOFF.md`
- `INSTALL.md`
- `INSTALL-LEGACY-GPU.md`
- `INTEGRATION_COMPLETE.md`
- `INTEGRATION_PLAN.md`
- `LOGGING_GUIDE.md`
- `PORTING_STATUS.md`
- `SESSION_COMPLETE.md`
- `SESSION_NOTES.md`
- `TEST_REPORT.md`
- `USAGE.md`
- `VERIFIED.md`

## Local-Only And Scratch Material

These items are not part of the supported runtime:

- `.claude/`
- `.codex`
- `.coverage`
- `.pytest_cache/`
- `.ruff_cache/`
- `.idea/`
- `build/`
- `dist/`
- `htmlcov/`
- `tmp/`
- `output/`
- `__pycache__/`
- `*.pyc`
- `*.egg-info/`
- `alignment_log.txt`
- `claude-conv-log-14-01-26-b.txt`
- `claude-conv-log-14-01-26.txt`

These are generated build/test outputs, local assistant artifacts, or retained
scratch material that should not be treated as current product surface.

## Naming Direction

The long-term family naming direction should keep the `bhaashik` root visible
once at the top level and use short stems underneath where practical.

For this repo:

- `bhaashik.align` is the canonical import namespace
- `bhaashik_py_align` remains as a compatibility package during the transition
- the older short variants are compatibility paths only

## Immediate Follow-Up

The next cleanup steps for this repo are:

1. keep the canonical `bhaashik.align` package as the current runtime surface
2. keep the compatibility namespaces isolated and warning-enabled
3. treat the old dependency files and environment files as transition support
4. keep build and output artifacts out of the current product surface

