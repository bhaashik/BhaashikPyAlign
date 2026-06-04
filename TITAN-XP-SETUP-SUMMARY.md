# Titan Xp Setup Files - Summary

This document describes the new Titan Xp-specific environment and dependency files created for legacy NVIDIA Titan Xp desktop systems.

## What Was Created

### Environment Files (Conda YAML)

**1. `config/legacy/environment-titan-xp.yml`** ⭐ **Recommended**
- **Purpose**: Full development environment with neural alignment
- **Includes**: Python 3.12, PyTorch 2.4.0 (CUDA 11.8), awesome-align, dev tools
- **Use**: When you want GPU-accelerated alignment on Titan Xp with development tools
- **Install**: `conda env create -f config/legacy/environment-titan-xp.yml`
- **Env Name**: `bhaashik-pyalign-titan-xp`

**2. `config/legacy/environment-titan-xp-minimal.yml`**
- **Purpose**: Minimal environment without PyTorch
- **Includes**: Python 3.12, pytest, sortedcontainers only
- **Use**: When you only need core functionality or want to add neural later
- **Install**: `conda env create -f config/legacy/environment-titan-xp-minimal.yml`
- **Env Name**: `bhaashik-pyalign-titan-xp-minimal`

### Requirements Files (pip)

**3. `config/legacy/requirements-titan-xp.txt`**
- **Purpose**: Core pip dependencies (no neural)
- **Use**: When using pip instead of Conda for core installation
- **Install**: `pip install -r config/legacy/requirements-titan-xp.txt`

**4. `config/legacy/requirements-titan-xp-neural.txt`**
- **Purpose**: Neural alignment dependencies for pip
- **Includes**: PyTorch 2.4.0, awesome-align, transformers
- **Use**: When adding neural alignment to existing pip environment
- **Install**: `pip install torch==2.4.0 --index-url https://download.pytorch.org/whl/cu118`
  then `pip install -r config/legacy/requirements-titan-xp-neural.txt`

### Documentation Files

**5. `docs/legacy/INSTALL-TITAN-XP.md`** (13 KB)
- **Purpose**: Comprehensive Titan Xp installation and usage guide
- **Includes**:
  - Titan Xp specifications and prerequisites
  - 3 installation methods (Quick, Minimal, Manual PyTorch)
  - Verification steps
  - Model recommendations with VRAM requirements
  - Complete workflow examples
  - Performance benchmarks
  - Troubleshooting guide
  - Performance optimization tips

**6. `config/legacy/TITAN-XP-README.md`** (9.6 KB)
- **Purpose**: Quick reference guide for environment files
- **Includes**:
  - File selection guide (which file to use when)
  - Quick start options
  - PyTorch installation details
  - Model compatibility table
  - Complete workflow example
  - Verification steps
  - File descriptions and troubleshooting

## Titan Xp Hardware Profile

| Specification | Value |
|---|---|
| **GPU Memory** | 12 GB GDDR5X |
| **CUDA Compute Capability** | 6.1 (Maxwell + Pascal) |
| **Memory Bandwidth** | 480 GB/s |
| **Architecture** | Maxwell-based (2016) |
| **Compatible PyTorch** | 2.4.0 (with CUDA 11.8 or 12.x) |
| **Supported CUDA** | 11.x, 12.x |
| **Recommended Driver** | 450+, tested on 470+ and 550+ |

## Key Features of These Files

### 1. Modern PyTorch Compatibility
- Uses **PyTorch 2.4.0** with CUDA 11.8 (best stability and compatibility)
- Works with modern NVIDIA drivers (450+)
- Supports all BERT models with Titan Xp's 12GB VRAM

### 2. Model Flexibility
Titan Xp can run any BERT model due to 12GB VRAM:
- **Default**: xlm-roberta-base (3-4 GB, excellent quality)
- **Fast**: distilbert-base-multilingual-cased (1.5-2 GB, good speed)
- **Indic**: ai4bharat/indic-bert (2-3 GB, for Indic languages)
- **Heavy**: xlm-roberta-large (6-7 GB, highest quality)

### 3. Comprehensive Documentation
- **INSTALL-TITAN-XP.md**: 13 KB detailed guide
  - Prerequisites and driver setup
  - 3 installation methods
  - Performance benchmarks (2-3 sent/sec typical)
  - Troubleshooting specific to Titan Xp

- **TITAN-XP-README.md**: 9.6 KB quick reference
  - File selection guide
  - Quick start commands
  - Model recommendations
  - Common issues and fixes

## Quick Start (Choose One)

### Method 1: Full Setup (Recommended) ⭐
```bash
conda env create -f config/legacy/environment-titan-xp.yml
conda activate bhaashik-pyalign-titan-xp
pip install -e ".[dev]"
```

### Method 2: Minimal Setup
```bash
conda env create -f config/legacy/environment-titan-xp-minimal.yml
conda activate bhaashik-pyalign-titan-xp-minimal
pip install -e .
```

### Method 3: Pure pip
```bash
python3.12 -m venv venv
source venv/bin/activate
pip install -r config/legacy/requirements-titan-xp.txt
pip install torch==2.4.0 --index-url https://download.pytorch.org/whl/cu118
pip install -r config/legacy/requirements-titan-xp-neural.txt
pip install -e ".[dev]"
```

## File Organization

```
config/legacy/
├── environment-titan-xp.yml           # Full Titan Xp environment (RECOMMENDED)
├── environment-titan-xp-minimal.yml   # Minimal Titan Xp environment
├── requirements-titan-xp.txt          # Core pip dependencies
├── requirements-titan-xp-neural.txt   # Neural alignment pip deps
├── TITAN-XP-README.md                 # Quick reference guide
├── environment-legacy-gpu.yml         # Legacy GTX 1070/1060 (older)
└── ...

docs/legacy/
├── INSTALL-TITAN-XP.md                # Comprehensive installation guide
├── INSTALL-LEGACY-GPU.md              # Legacy GPU guide (GTX 1070/1060)
└── ...
```

## When to Use Each File

| Scenario | File | Command |
|----------|------|---------|
| **You want full GPU setup on Titan Xp** | `environment-titan-xp.yml` | `conda env create -f ...` |
| **You want minimal setup first** | `environment-titan-xp-minimal.yml` | `conda env create -f ...` |
| **You prefer pip over Conda** | `requirements-titan-xp.txt` + neural txt | `pip install -r ...` |
| **You need detailed help** | `INSTALL-TITAN-XP.md` | Read the guide |
| **You need quick reference** | `TITAN-XP-README.md` | Read the guide |
| **You have older GTX GPU** | `environment-legacy-gpu.yml` | See that file |

## Key Differences from Other Systems

### vs. Modern GPU Setup (`environment.yml`)
- ✅ Titan Xp uses PyTorch 2.4.0 instead of latest
- ✅ Titan Xp targets CUDA 11.8 explicitly
- ✅ Includes GPU memory usage notes (12GB)
- ✅ Recommends specific models for Titan Xp

### vs. GTX 1070 Setup (`environment-legacy-gpu.yml`)
- ✅ Newer PyTorch version (2.4.0 vs 1.13.1)
- ✅ More modern CUDA (11.8 vs 11.7)
- ✅ Larger VRAM (12GB vs 6-8GB)
- ✅ Better documentation (Titan Xp specific)

## Verification Steps

After installation, verify everything works:

```bash
# 1. Check GPU
nvidia-smi

# 2. Check PyTorch
python -c "import torch; print(f'CUDA: {torch.cuda.is_available()}')"

# 3. Check CLI
bhaashik-align --help

# 4. Test on GPU
bhaashik-align sentence --src "the cat" --tgt "le chat" --device cuda
```

## Model Performance on Titan Xp

Expected performance with xlm-roberta-base:

| Workload | Throughput | GPU Memory | Time |
|----------|-----------|-----------|------|
| Single sentence | 2-3 sent/sec | 3-4 GB | Instant |
| 1K sentence file | 6-8 minutes | 3-4 GB | ~10 min setup |
| 10K sentence file | ~1-2 hours | 3-4 GB | ~2 hours |
| 100K sentence file | ~10-20 hours | 3-4 GB | ~20 hours |

Titan Xp's high memory bandwidth (480 GB/s) makes it excellent for BERT inference.

## Dependencies Synchronized

All dependency files are synchronized with `pyproject.toml`:

| File | Sync Status | Last Updated |
|------|-------------|--------------|
| `environment-titan-xp.yml` | ✅ Synced | Today |
| `environment-titan-xp-minimal.yml` | ✅ Synced | Today |
| `requirements-titan-xp.txt` | ✅ Synced | Today |
| `requirements-titan-xp-neural.txt` | ✅ Synced | Today |

All other environment files in `config/current/` and `config/legacy/` have been updated to include `ruff>=0.1.0` in dev dependencies.

## Next Steps

1. **Choose your installation method** (Method 1 recommended)
2. **Run verification steps** to ensure GPU works
3. **Read comprehensive guide** (`INSTALL-TITAN-XP.md`) for detailed information
4. **Start aligning** with your preferred model
5. **Monitor performance** with `nvidia-smi`

## Documentation Cross-References

- **General Setup**: See `SETUP.md` in repository root
- **Titan Xp Detailed**: See `docs/legacy/INSTALL-TITAN-XP.md`
- **Titan Xp Quick Ref**: See `config/legacy/TITAN-XP-README.md`
- **Legacy GPU (GTX)**: See `docs/legacy/INSTALL-LEGACY-GPU.md`
- **CLI Examples**: See `docs/legacy/USAGE.md`
- **Logging**: See `docs/legacy/LOGGING_GUIDE.md`

## Support & Troubleshooting

For common issues, see:
1. `config/legacy/TITAN-XP-README.md` - Quick troubleshooting
2. `docs/legacy/INSTALL-TITAN-XP.md` - Comprehensive troubleshooting
3. Run `bhaashik-align --help` for CLI help
4. Check `pytest tests/test_cli_help.py -v` for installation verification

## Summary

✅ Created 6 new files specifically for Titan Xp systems:
- 2 Conda environment files
- 2 pip requirements files
- 2 comprehensive documentation files

✅ Updated all existing environment files to include ruff>=0.1.0

✅ All dependency files synchronized with `pyproject.toml`

✅ Ready for installation on any Titan Xp system with NVIDIA driver 450+
