# BhaashikPyAlign Dependencies Guide

This document explains the various dependency files in this project and how to use them.

## Overview

BhaashikPyAlign has a minimal core with optional dependencies for neural alignment. The project uses multiple dependency files to support different installation scenarios.

## Dependency Files

### 1. `requirements.txt` - Core Dependencies (MINIMAL)

**Purpose**: Minimal dependencies for basic functionality
**Size**: ~10MB
**Use When**: You only need GIZA++ format parsing, GDFA symmetrization, CoNLL-U support, and UD annotation transfer

**Install:**
```bash
pip install -r requirements.txt
```

**Includes:**
- `sortedcontainers>=2.4.0` - Thread-safe ordered dictionaries

**Supports:**
- GIZA++ A3.final format parsing/writing
- GDFA symmetrization algorithm
- CoNLL-U format support
- UD annotation transfer
- fast_align integration (if binary installed separately)

**Does NOT include:**
- Neural alignment (awesome-align, transformers)
- BERT-based models
- IndicNLP tokenization

---

### 2. `requirements-optional.txt` - Neural Alignment

**Purpose**: Optional dependencies for neural word alignment
**Size**: ~3GB (includes PyTorch + CUDA libraries)
**Use When**: You want to use awesome-align or BERT-based models for alignment

**Install:**
```bash
pip install -r requirements.txt
pip install -r requirements-optional.txt
```

**Includes:**
- `awesome-align>=0.1.7` - Neural word alignment with BERT
- `transformers>=4.30.0` - HuggingFace transformers for any BERT model
- `torch>=2.0.0` - PyTorch deep learning framework
- `indic-nlp-library>=0.92` - Indic language tokenization

**Additional Notes:**
- PyTorch installs CPU version by default
- For GPU support, see PyTorch installation guide: https://pytorch.org/get-started/locally/
- CUDA libraries (~2.5GB) are downloaded if using GPU

---

### 3. `requirements-dev.txt` - Development Tools

**Purpose**: Tools for development, testing, and documentation
**Use When**: Contributing to the project or running tests

**Install:**
```bash
pip install -r requirements-dev.txt
```

**Includes:**
- `pytest>=7.4.0` - Testing framework
- `pytest-cov>=4.1.0` - Code coverage
- `black>=23.0.0` - Code formatter
- `pylint>=2.17.0` - Code linter
- `mypy>=1.4.0` - Type checker
- `sphinx>=7.0.0` - Documentation generator
- `sphinx-rtd-theme>=2.0.0` - ReadTheDocs theme
- `sphinx-argparse>=0.4.0` - CLI documentation

---

### 4. `environment.yml` - Full Conda Environment

**Purpose**: Complete conda environment with all dependencies
**Size**: ~3GB
**Use When**: You want everything (neural alignment + development tools)

**Install:**
```bash
conda env create -f environment.yml
conda activate bhaashik_py_align
```

**Includes:**
- Python 3.12
- All core dependencies
- All optional dependencies (neural alignment)
- All development tools
- All documentation tools

**Best For:**
- Active development
- Using neural alignment features
- Complete feature set

---

### 5. `environment-minimal.yml` - Minimal Conda Environment

**Purpose**: Lightweight conda environment without neural alignment
**Size**: ~100MB
**Use When**: You don't need neural alignment (saves ~2.9GB)

**Install:**
```bash
conda env create -f environment-minimal.yml
conda activate bhaashik_py_align
```

**Includes:**
- Python 3.12
- Core dependencies (sortedcontainers)
- Testing tools (pytest, pytest-cov)

**Best For:**
- Production deployments
- Manual alignment correction tools
- GIZA++ format processing
- CoNLL-U format processing
- UD annotation transfer
- Working with pre-computed alignments

**To Add Neural Support Later:**
```bash
conda activate bhaashik_py_align
pip install -r requirements-optional.txt
```

---

### 6. `setup.py` - Package Configuration

**Purpose**: Python package installation with optional extras
**Use When**: Installing as a package (not development mode)

**Install Options:**

**Minimal:**
```bash
pip install .
```

**With Neural Alignment:**
```bash
pip install ".[neural]"
```

**With Indic Support:**
```bash
pip install ".[indic]"
```

**With All Optional Dependencies:**
```bash
pip install ".[all]"
```

**For Development:**
```bash
pip install -e ".[dev]"
```

**Available Extras:**
- `neural` - awesome-align, transformers, torch
- `indic` - indic-nlp-library
- `dev` - pytest, black, pylint, mypy
- `docs` - sphinx, sphinx-rtd-theme
- `all` - All optional dependencies

---

## Installation Decision Tree

```
Do you need neural alignment (awesome-align, BERT)?
│
├─ NO  → Use environment-minimal.yml or requirements.txt
│        (Saves ~2.9GB, still supports CoNLL-U and transfer)
│
└─ YES → Do you have GPU?
         │
         ├─ YES → conda env create -f environment.yml
         │        Then configure CUDA following PyTorch docs
         │
         └─ NO  → conda env create -f environment.yml
                  (Will use CPU, slower but works)
```

## Quick Reference

| Use Case | Command | Size |
|----------|---------|------|
| Minimal (no neural) | `pip install -r requirements.txt` | ~10MB |
| Neural alignment | `pip install -r requirements.txt -r requirements-optional.txt` | ~3GB |
| Development | `pip install -r requirements.txt -r requirements-dev.txt` | ~100MB |
| Full conda (all features) | `conda env create -f environment.yml` | ~3GB |
| Minimal conda | `conda env create -f environment-minimal.yml` | ~100MB |
| Package install | `pip install .` | ~10MB |
| Package with neural | `pip install ".[neural]"` | ~3GB |
| Package for dev | `pip install -e ".[dev]"` | ~100MB |

## External Dependencies

### fast_align (Optional)

**Purpose**: Statistical word alignment (alternative to neural)
**Type**: External binary (not a Python package)
**Install:**
```bash
git clone https://github.com/clab/fast_align.git
cd fast_align
mkdir build && cd build
cmake ..
make

# Add to PATH or set environment variable
export FAST_ALIGN_BIN=/path/to/fast_align/build/fast_align
```

## Dependency Graph

```
bhaashik-py-align
│
├── CORE (always required)
│   └── sortedcontainers (for ConcurrentLinkedHashMap)
│
├── NEURAL (optional, for awesome-align/transformers)
│   ├── awesome-align
│   ├── transformers
│   └── torch (PyTorch)
│
├── INDIC (optional, for Indic tokenization)
│   └── indic-nlp-library
│
├── DEV (optional, for development)
│   ├── pytest
│   ├── pytest-cov
│   ├── black
│   ├── pylint
│   └── mypy
│
└── DOCS (optional, for documentation)
    ├── sphinx
    ├── sphinx-rtd-theme
    └── sphinx-argparse
```

## Version Compatibility

- **Python**: 3.12+ (required)
- **PyTorch**: 2.0+ (if using neural alignment)
- **CUDA**: 11.7+ recommended for GPU (optional)
- **awesome-align**: 0.1.7+ (optional)
- **transformers**: 4.30+ (optional)

## Troubleshooting

### "No module named 'awesome_align'"
- Install optional dependencies: `pip install -r requirements-optional.txt`
- Or use minimal installation without neural alignment

### PyTorch CUDA version mismatch
- Check CUDA version: `nvidia-smi`
- Install matching PyTorch from: https://pytorch.org/get-started/locally/
- Example for CUDA 11.8: `pip install torch --index-url https://download.pytorch.org/whl/cu118`

### Out of memory (CUDA)
- Use smaller BERT model (distilbert instead of bert-base)
- Reduce batch size in alignment
- Use CPU instead of GPU
- Use fast_align (statistical, no GPU needed)

### Import errors after installation
- Verify installation: `python -c "import bhaashik_py_align; print(bhaashik_py_align.__version__)"`
- Reinstall in development mode: `pip install -e .`
- Check dependencies: `pip list | grep -E "(sortedcontainers|awesome-align|torch)"`

## FAQ

**Q: Do I need PyTorch for UD annotation transfer?**
A: No. UD annotation transfer only requires core dependencies (sortedcontainers). PyTorch is only needed for neural alignment.

**Q: Can I use GPU without CUDA?**
A: No. GPU support requires NVIDIA GPU with CUDA. For AMD/Intel GPUs or no GPU, use CPU version.

**Q: What's the difference between awesome-align and transformers?**
A: awesome-align is a pre-configured tool for alignment. TransformersAlignWrapper allows using ANY BERT model from HuggingFace.

**Q: Do I need conda?**
A: No. You can use pip with requirements.txt files. Conda is optional but recommended for environment isolation.

**Q: Can I use Python 3.11 or 3.10?**
A: Not recommended. The project is designed for Python 3.12+. Some features may not work on older versions.
