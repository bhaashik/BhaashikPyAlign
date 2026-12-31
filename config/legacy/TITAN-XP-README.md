# Titan Xp Environment Setup Guide

This directory contains Conda environment YAML files and pip requirements specifically optimized for NVIDIA Titan Xp desktop systems.

## Quick Reference

| File | Purpose | Includes Neural? | Use When |
|------|---------|-----------------|----------|
| `environment-titan-xp.yml` | **Recommended** - Full setup | ✅ Yes | You want neural alignment on GPU |
| `environment-titan-xp-minimal.yml` | Minimal setup | ❌ No | You only need core functionality or want to add neural later |
| `requirements-titan-xp.txt` | Core pip deps | ❌ No | Using pip instead of Conda |
| `requirements-titan-xp-neural.txt` | Neural pip deps | ✅ Yes | Adding neural to existing pip env |

## Titan Xp Specifications

The NVIDIA Titan Xp (2016) is a high-end legacy GPU with excellent specifications:

- **GPU Memory**: 12 GB GDDR5X (very generous)
- **CUDA Compute Capability**: 6.1 (Maxwell + Pascal hybrid)
- **Memory Bandwidth**: 480 GB/s (excellent for ML inference)
- **Architecture**: Maxwell-based with Pascal enhancements
- **Supported CUDA**: 11.x and 12.x
- **Recommended PyTorch**: 2.4.0 with CUDA 11.8

## Installation Quick Start

### Option 1: Full Setup with Neural Alignment (Conda) ⭐

```bash
# Clone repository
git clone --branch refactor/reconcile-pyalign --single-branch https://github.com/bhaashik/BhaashikPyAlign.git
cd BhaashikPyAlign

# Create environment
conda env create -f config/legacy/environment-titan-xp.yml

# Activate
conda activate bhaashik-pyalign-titan-xp

# Install package
pip install -e ".[dev]"

# Verify GPU works
python -c "import torch; print(f'GPU: {torch.cuda.get_device_name(0)}')"

# Test alignment
bhaashik-align sentence --src "the cat" --tgt "le chat" --device cuda
```

### Option 2: Minimal Setup (Conda)

```bash
# Create minimal environment
conda env create -f config/legacy/environment-titan-xp-minimal.yml

# Activate
conda activate bhaashik-pyalign-titan-xp-minimal

# Install package
pip install -e .

# Test (no GPU needed for core tests)
pytest tests/test_cli_help.py -v

# Add neural alignment later (if needed):
# pip install torch==2.4.0 --index-url https://download.pytorch.org/whl/cu118
# pip install -r requirements-titan-xp-neural.txt
```

### Option 3: Pure pip Installation

```bash
# Create virtual environment
python3.12 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install core dependencies
pip install -r requirements-titan-xp.txt
pip install -e .

# Add neural alignment
pip install torch==2.4.0 --index-url https://download.pytorch.org/whl/cu118
pip install -r requirements-titan-xp-neural.txt
pip install -e ".[dev]"
```

## PyTorch Installation Details

The environment files use PyTorch 2.4.0 which is the recommended version for Titan Xp:

```bash
# For CUDA 11.8 (recommended)
pip install torch==2.4.0 torchvision==0.19.0 torchaudio==2.4.0 \
  --index-url https://download.pytorch.org/whl/cu118

# For CUDA 12.x (if you have newer NVIDIA driver)
pip install torch==2.4.0 torchvision==0.19.0 torchaudio==2.4.0 \
  --index-url https://download.pytorch.org/whl/cu124
```

**Note**: The `--index-url` is required to get CUDA wheels. Without it, pip installs CPU-only PyTorch.

## Model Recommendations

With Titan Xp's 12GB VRAM, you can use any BERT model. Here are recommendations:

### Default: XLM-RoBERTa Base (Best Quality)
```bash
bhaashik-align sentence \
  --src "the cat" --tgt "le chat" \
  --awesome-model xlm-roberta-base \
  --device cuda
```
- **Quality**: Excellent (104+ languages)
- **Speed**: ~2-3 sentences/sec
- **VRAM**: 3-4 GB
- **Use**: Production alignment

### Fast: DistilBERT Base
```bash
bhaashik-align sentence \
  --src "the cat" --tgt "le chat" \
  --awesome-model distilbert-base-multilingual-cased \
  --device cuda
```
- **Quality**: Good
- **Speed**: ~5-6 sentences/sec
- **VRAM**: 1.5-2 GB
- **Use**: Large corpora, speed priority

### Indic: Indic-BERT
```bash
bhaashik-align sentence \
  --src "मैं घर जाता हूं" --tgt "হম বাড়ি যাই" \
  --awesome-model ai4bharat/indic-bert \
  --device cuda
```
- **Quality**: Excellent for Indic languages
- **Speed**: ~2-3 sentences/sec
- **VRAM**: 2-3 GB
- **Use**: Hindi, Bengali, Tamil, etc.

## Model Compatibility Table

All models work on Titan Xp. Here's what you can expect:

| Model | VRAM | Speed | Quality | Recommendation |
|-------|------|-------|---------|-----------------|
| xlm-roberta-base | 3-4 GB | 2-3 sent/s | Excellent | ⭐ Default |
| bert-base-multilingual-cased | 2-3 GB | 2 sent/s | Excellent | Good |
| distilbert-base-multilingual-cased | 1.5-2 GB | 5-6 sent/s | Good | Fast |
| xlm-roberta-large | 6-7 GB | 1-2 sent/s | Excellent+ | Heavy |
| ai4bharat/indic-bert | 2-3 GB | 2-3 sent/s | Excellent | Indic |

## Verification Steps

After installation, verify everything works:

```bash
# Step 1: Check GPU
nvidia-smi

# Step 2: Check PyTorch CUDA support
python << 'EOF'
import torch
print(f"CUDA available: {torch.cuda.is_available()}")
print(f"GPU: {torch.cuda.get_device_name(0)}")
print(f"Memory: {torch.cuda.get_device_properties(0).total_memory / 1e9:.1f} GB")
EOF

# Step 3: Check BhaashikPyAlign
bhaashik-align --help

# Step 4: Quick test (first run downloads model)
bhaashik-align sentence \
  --src "the cat sat on the mat" \
  --tgt "le chat était assis sur le tapis" \
  --device cuda \
  --log-level INFO
```

## Complete Workflow Example

```bash
# 1. Create environment
conda env create -f config/legacy/environment-titan-xp.yml
conda activate bhaashik-pyalign-titan-xp

# 2. Install package
cd BhaashikPyAlign
pip install -e ".[dev]"

# 3. Verify GPU
nvidia-smi
python -c "import torch; print(torch.cuda.is_available())"

# 4. Run tests
pytest tests/test_cli_help.py -v

# 5. Test alignment on GPU
bhaashik-align sentence \
  --src "the cat sat" \
  --tgt "le chat était assis" \
  --awesome-model xlm-roberta-base \
  --device cuda

# 6. Align a file
bhaashik-align file \
  --src-file corpus.eng.tok \
  --tgt-file corpus.fra.tok \
  --output-dir output \
  --awesome-model xlm-roberta-base \
  --device cuda
```

## File Descriptions

### environment-titan-xp.yml

Full Conda environment with all development tools and neural alignment:

```yaml
name: bhaashik-pyalign-titan-xp
dependencies:
  - python=3.12
  - pip>=24.0
  - pip:
      - sortedcontainers>=2.4.0
      - pytest>=7.4.0, pytest-cov>=4.1.0
      - torch==2.4.0  # PyTorch with CUDA support
      - awesome-align>=0.1.7  # Neural alignment
      - black, ruff, pylint, mypy  # Dev tools
      - sphinx, sphinx-rtd-theme  # Docs
```

**Use this** if you want a complete development environment on Titan Xp.

### environment-titan-xp-minimal.yml

Minimal Conda environment without PyTorch:

```yaml
name: bhaashik-pyalign-titan-xp-minimal
dependencies:
  - python=3.12
  - pip>=24.0
  - pip:
      - sortedcontainers>=2.4.0
      - pytest>=7.4.0, pytest-cov>=4.1.0
```

**Use this** if you want a lightweight core-only environment, then add neural later.

### requirements-titan-xp.txt

Core pip dependencies (no neural):
```
sortedcontainers>=2.4.0
pytest>=7.4.0
pytest-cov>=4.1.0
```

**Use this** with pip to install just the core package.

### requirements-titan-xp-neural.txt

Neural alignment dependencies for pip:
```
torch==2.4.0
awesome-align>=0.1.7
transformers>=4.30.0
indic-nlp-library>=0.92
```

**Use this** with pip to add neural alignment to an existing environment.

## Troubleshooting

### GPU Not Detected

```bash
# Check if NVIDIA driver is installed
nvidia-smi

# If not found, install driver:
# Ubuntu: sudo apt install nvidia-driver-550
# Other: Visit https://www.nvidia.com/Download/driverDetails.aspx

# Then verify PyTorch sees GPU:
python -c "import torch; print(torch.cuda.is_available())"
```

### Out of Memory Error

Unlikely with Titan Xp's 12GB VRAM, but if it occurs:

```bash
# Use smaller model
--awesome-model distilbert-base-multilingual-cased

# Or close other GPU applications
nvidia-smi
kill <pid>  # Kill GPU-using process

# Or check cached models use too much space
du -sh ~/.cache/huggingface/
```

### PyTorch Installation Issues

```bash
# Ensure you use correct CUDA index URL:
pip install torch==2.4.0 --index-url https://download.pytorch.org/whl/cu118

# Verify installation:
python -c "import torch; print(torch.version.cuda)"
```

### Model Download Too Slow

```bash
# Pre-download model to cache:
python << 'EOF'
from transformers import AutoModel
model = AutoModel.from_pretrained('xlm-roberta-base')
print("Model cached successfully")
EOF

# Verify cache location:
ls -lh ~/.cache/huggingface/hub/
```

## Performance Tips

1. **GPU Monitoring**: Watch GPU usage during alignment:
   ```bash
   watch -n 1 nvidia-smi
   ```

2. **Cache Models Locally**: Avoid re-downloading:
   ```bash
   export HF_HOME=~/.cache/huggingface
   ```

3. **Use CPU for Preprocessing**:
   ```bash
   # Tokenization on CPU is faster than loading GPU
   bhaashik-align tokenize --device cpu ...
   ```

4. **Batch Processing**:
   ```bash
   # For large corpora, process in parallel
   bhaashik-align dir --src-dir data/eng --tgt-dir data/fra --device cuda
   ```

## Next Steps

- **Full Documentation**: See `docs/legacy/INSTALL-TITAN-XP.md` for comprehensive guide
- **Usage Examples**: See `docs/legacy/USAGE.md` for command examples
- **Logging Setup**: See `docs/legacy/LOGGING_GUIDE.md` for debugging
- **General Setup**: See `SETUP.md` in repository root for other systems

## Support

For issues or questions:

1. Check `docs/legacy/INSTALL-TITAN-XP.md` for detailed troubleshooting
2. Check `SETUP.md` in repository root for general setup help
3. Run `bhaashik-align --help` for CLI documentation
4. Check `pytest tests/test_cli_help.py -v` to ensure installation is correct
