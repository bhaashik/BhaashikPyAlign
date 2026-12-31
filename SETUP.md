# Setup Guide for BhaashikPyAlign

This guide explains how to set up BhaashikPyAlign on a fresh system for development or production use.

## Prerequisites

- **Python 3.12+** (required)
- **Git** (for cloning the repository)
- **Conda** (recommended) or **pip** (alternative)

## Quick Start (Recommended: Conda)

### Option 1: Full Development Setup (with Neural Alignment)

```bash
# Clone the repository
git clone --branch refactor/reconcile-pyalign --single-branch https://github.com/bhaashik/BhaashikPyAlign.git
cd BhaashikPyAlign

# Create environment from YAML (includes all dependencies)
conda env create -f config/current/environment.yml

# Activate environment
conda activate bhaashik-pyalign

# Install package in development mode
pip install -e ".[dev]"

# Verify installation
pytest tests/test_cli_help.py -v
bhaashik-align --help
```

### Option 2: Minimal Setup (Core Only, No Neural Alignment)

```bash
# Clone and setup
git clone --branch refactor/reconcile-pyalign --single-branch https://github.com/bhaashik/BhaashikPyAlign.git
cd BhaashikPyAlign

# Create minimal environment
conda env create -f config/current/environment-minimal.yml
conda activate bhaashik-pyalign

# Install core package
pip install -e .

# Verify
bhaashik-align --help
```

### Option 3: Pure pip Installation (No Conda)

```bash
# Clone the repository
git clone --branch refactor/reconcile-pyalign --single-branch https://github.com/bhaashik/BhaashikPyAlign.git
cd BhaashikPyAlign

# Create virtual environment
python3.12 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies (use requirements files from config/legacy/)
pip install -r config/legacy/requirements.txt
pip install -r config/legacy/requirements-dev.txt  # For development

# Or use pyproject.toml directly (modern Python)
pip install -e ".[dev]"  # Install with all dev tools
# or
pip install -e ".[all]"  # Install everything (neural, indic, dev, docs)
```

## Installation Variants

### Minimal Installation (Core Only)

```bash
pip install -e .
```

Supports:
- GIZA++ format parsing/writing
- GDFA symmetrization
- CoNLL-U format support
- UD annotation transfer
- Manual alignment operations
- static analysis/audit scripts

Does **not** include:
- Neural alignment (awesome-align)
- Indic language tokenization

### With Neural Alignment

```bash
pip install -e ".[neural]"
```

Adds:
- awesome-align (multilingual BERT, ~104 languages)
- PyTorch and transformers
- TransformerAlignWrapper (any HuggingFace BERT model)
- Model downloads automatically (~700MB on first use)

### With Indic Language Support

```bash
pip install -e ".[indic]"
```

Adds: indic-nlp-library for better tokenization of Indic scripts.

### Full Installation (Everything)

```bash
pip install -e ".[all]"
```

Includes neural, indic, dev tools (black, ruff, pylint, mypy), and documentation tools (sphinx).

## External Tool Setup

### fast_align (Optional, for Statistical Alignment)

If you want to use `--aligner fast` for statistical word alignment:

```bash
# Clone fast_align repository
git clone https://github.com/clab/fast_align.git
cd fast_align

# Build
mkdir build
cd build
cmake ..
make

# Set up PATH or environment variable
export FAST_ALIGN_BIN=/path/to/fast_align/build/fast_align

# Add to ~/.bashrc or ~/.zshrc for persistence:
echo 'export FAST_ALIGN_BIN=/path/to/fast_align/build/fast_align' >> ~/.bashrc

# Verify
$FAST_ALIGN_BIN --help
```

## Verification

After installation, run these commands to verify everything works:

```bash
# Check CLI is accessible
bhaashik-align --help

# Run quick smoke tests
pytest tests/test_cli_help.py tests/test_bhaashik_align_alias.py -v

# Run full test suite
pytest  # or pytest --cov=bhaashik.align for coverage

# Test neural alignment (if installed)
bhaashik-align sentence \
  --src "the cat" \
  --tgt "le chat" \
  --log-level INFO
```

## Dependency Files Reference

The project provides multiple ways to capture dependencies:

| File | Purpose | When to Use |
|---|---|---|
| `pyproject.toml` | Primary build/metadata config | Modern Python projects, pip install |
| `config/current/environment.yml` | Full Conda environment (with neural) | Conda users, reproducible full environments |
| `config/current/environment-minimal.yml` | Conda without neural deps | Conda users, minimal setup |
| `config/legacy/requirements.txt` | Core pip deps | Legacy pip workflows |
| `config/legacy/requirements-dev.txt` | Development tools | Adding dev tools to existing env |
| `config/legacy/requirements-optional.txt` | Neural/optional deps | Adding optional features |

## Troubleshooting

### Python Version

```bash
# Check Python version (must be 3.12+)
python --version

# If not 3.12, explicitly use correct version
python3.12 -m venv venv
python3.12 -m pip install -e .
```

### TMPDIR Issues When Testing

If `/tmp` is not writable (common in restricted environments):

```bash
mkdir -p ./tmp
TMPDIR=./tmp pytest
```

### GPU/CUDA Setup (for Neural Alignment)

By default, PyTorch installs CPU-only. For GPU support:

```bash
# Install PyTorch with CUDA support (choose your version)
pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu118

# Or follow PyTorch's official setup: https://pytorch.org/get-started/locally/
```

Then test with GPU:

```bash
bhaashik-align sentence \
  --src "the cat" --tgt "le chat" \
  --device cuda
```

### awesome-align Model Download

The BERT model (~700MB) downloads on first use and may take 2-3 minutes. You can pre-download it:

```bash
python -c "from awesome_align.models import load_model; load_model('xlm-roberta-base')"
```

### Missing fast_align Binary

If you get `FileNotFoundError: fast_align binary not found`:

```bash
# Verify binary exists and is executable
ls -la /path/to/fast_align/build/fast_align

# Add to PATH or set FAST_ALIGN_BIN environment variable
export FAST_ALIGN_BIN=/path/to/fast_align/build/fast_align
echo $FAST_ALIGN_BIN

# Test alignment
bhaashik-align sentence \
  --src "the cat" --tgt "le chat" \
  --aligner fast
```

## Updating Dependencies

If you need to update dependencies in the future:

```bash
# Update Conda environment
conda env update -f config/current/environment.yml --prune

# Or update pip requirements
pip install -e ".[all]" --upgrade
```

## Monorepo Setup (BhaashikSSFPyAPI Integration)

If you're using this alongside **BhaashikSSFPyAPI** (the sibling UD treebank library):

```bash
# After cloning both repositories in the same parent directory:
# BhaashikPyAlign/
# BhaashikSSFPyAPI/

# Set PYTHONPATH to include both
export PYTHONPATH=/path/to/BhaashikSSFPyAPI/src:$PYTHONPATH

# Now bhaashik.ssf will be available in addition to bhaashik.align
python -c "import bhaashik.align; import bhaashik.ssf; print('Both imports work!')"
```

This is handled automatically by `bhaashik.align.utils.treebank` when it detects the sibling project.
