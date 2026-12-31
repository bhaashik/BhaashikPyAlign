# RTX 1070 (Laptop) Environment Setup Guide

Quick reference guide for installing and using BhaashikPyAlign on NVIDIA RTX 1070 mobile GPU in laptop systems.

## Quick Reference

| File | Purpose | Includes Neural? | Use When |
|------|---------|-----------------|----------|
| `environment-rtx-1070-laptop.yml` | **Recommended** - Full setup | ✅ Yes | You want neural alignment on RTX 1070 |
| `environment-rtx-1070-laptop-minimal.yml` | Minimal setup | ❌ No | You only need core, add neural later |
| `requirements-rtx-1070-laptop.txt` | Core pip deps | ❌ No | Using pip instead of Conda |
| `requirements-rtx-1070-laptop-neural.txt` | Neural pip deps | ✅ Yes | Adding neural to existing pip env |

## RTX 1070 (Mobile) Specifications

| Spec | Value |
|---|---|
| **GPU Memory** | 8 GB GDDR5 (limited!) |
| **CUDA Compute** | 6.1 (Pascal) |
| **Power TDP** | 120-150W (battery draining) |
| **Thermal Max** | 85°C (throttles at this temp) |
| **Architecture** | Mobile GPU (thermal constraints) |
| **Supported PyTorch** | 2.4.0 with CUDA 11.8 |

## ⚠️ CRITICAL: RTX 1070 is Memory-Constrained

With only 8GB VRAM, model selection is **critical**:

- ✅ **DistilBERT** (1.5-2 GB): **RECOMMENDED** - Safe, good speed
- ⚠️ **BERT Base** (2-3 GB): Works but tight, monitor memory
- ❌ **xlm-roberta-base** (3-4 GB): Too risky, likely OOM
- ❌ **Large models** (6GB+): Don't use

**Wrong choice = crash with out-of-memory error**

## Quick Start (Choose One)

### Option 1: Full Setup ⭐ **RECOMMENDED**

```bash
git clone --branch refactor/reconcile-pyalign --single-branch https://github.com/bhaashik/BhaashikPyAlign.git
cd BhaashikPyAlign

# Create environment (includes DistilBERT recommendation)
conda env create -f config/legacy/environment-rtx-1070-laptop.yml
conda activate bhaashik-pyalign-rtx-1070-laptop

# Install package
pip install -e ".[dev]"

# Verify GPU
python -c "import torch; print(f'GPU: {torch.cuda.get_device_name(0)}')"

# Test with safe model (DistilBERT)
bhaashik-align sentence \
  --src "the cat" --tgt "le chat" \
  --awesome-model distilbert-base-multilingual-cased \
  --device cuda
```

### Option 2: Minimal Setup

```bash
# For laptops with limited storage
conda env create -f config/legacy/environment-rtx-1070-laptop-minimal.yml
conda activate bhaashik-pyalign-rtx-1070-laptop-minimal

# Install package
pip install -e .

# Add neural later (if needed and good ventilation):
pip install torch==2.4.0 --index-url https://download.pytorch.org/whl/cu118
pip install -r config/legacy/requirements-rtx-1070-laptop-neural.txt
```

### Option 3: Pure pip

```bash
python3.12 -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# Install core
pip install -r config/legacy/requirements-rtx-1070-laptop.txt

# Install PyTorch (CUDA 11.8)
pip install torch==2.4.0 --index-url https://download.pytorch.org/whl/cu118

# Install neural
pip install -r config/legacy/requirements-rtx-1070-laptop-neural.txt

# Install package
pip install -e ".[dev]"
```

## Model Selection Table

| Model | VRAM | Speed | Quality | Recommendation |
|-------|------|-------|---------|---|
| **distilbert-base-multilingual-cased** | 1.5-2 GB | 4-5 sent/s | Good | ⭐ DEFAULT |
| **bert-base-multilingual-cased** | 2-3 GB | 2-3 sent/s | Excellent | ⚠️ Monitor |
| **xlm-roberta-base** | 3-4 GB | 2-3 sent/s | Excellent | ❌ Too risky |
| **xlm-roberta-large** | 6-7 GB | 1-2 sent/s | Excellent+ | ❌ WAY too large |
| **ai4bharat/indic-bert** | 2-3 GB | 2-3 sent/s | Excellent | ⚠️ For Indic |

## Thermal & Power Considerations

### Temperature Monitoring

```bash
# Real-time temperature (should stay < 80°C)
watch -n 1 nvidia-smi --query-gpu=temperature.gpu --format=csv,noheader

# If > 75°C: Improve ventilation or reduce model size
# If > 85°C: Stop immediately, let cool, use CPU mode instead
```

### Power Management

```bash
# GPU alignment drains battery fast (40-60W)
# Always PLUG IN for long alignment runs

# Alternative: Use CPU-based fast_align for battery operation
bhaashik-align sentence \
  --src "..." --tgt "..." \
  --aligner fast  # CPU-based, no battery drain
```

## Verification Steps

```bash
# 1. Check GPU detection
nvidia-smi

# 2. Check PyTorch CUDA support
python << 'EOF'
import torch
print(f"GPU: {torch.cuda.get_device_name(0)}")
print(f"Memory: {torch.cuda.get_device_properties(0).total_memory / 1e9:.1f} GB")
print(f"CUDA: {torch.cuda.is_available()}")
EOF

# 3. Check temperature (should be < 50°C idle)
nvidia-smi --query-gpu=temperature.gpu --format=csv,noheader

# 4. Test CLI
bhaashik-align --help

# 5. Quick test with safe model
bhaashik-align sentence \
  --src "the cat sat on the mat" \
  --tgt "le chat était assis sur le tapis" \
  --awesome-model distilbert-base-multilingual-cased \
  --device cuda
```

## Complete Workflow Example

```bash
# 1. Setup
conda env create -f config/legacy/environment-rtx-1070-laptop.yml
conda activate bhaashik-pyalign-rtx-1070-laptop
pip install -e ".[dev]"

# 2. Check temperature & ventilation
nvidia-smi --query-gpu=temperature.gpu --format=csv,noheader
# Should be 30-50°C. If > 60°C at idle, improve ventilation!

# 3. Plug in laptop (important!)
echo "Make sure laptop is plugged in before starting alignment"

# 4. Tokenize (CPU, doesn't need GPU)
bhaashik-align tokenize \
  --src-file data/corpus.eng \
  --tgt-file data/corpus.fra \
  --src-lang eng --tgt-lang fra

# 5. Align with safe model (DistilBERT)
bhaashik-align --log-level INFO file \
  --src-file data/corpus.eng.tok \
  --tgt-file data/corpus.fra.tok \
  --output-dir output \
  --awesome-model distilbert-base-multilingual-cased \
  --device cuda

# 6. Monitor (in another terminal)
watch -n 1 nvidia-smi

# 7. Check results
head -20 output/corpus.sym.A3.final
```

## Common Issues & Quick Fixes

| Issue | Cause | Solution |
|-------|-------|----------|
| **"CUDA out of memory"** | Model too large | Use `--awesome-model distilbert-base-multilingual-cased` |
| **GPU throttles (slow)** | Temperature > 80°C | Improve ventilation, use CPU mode |
| **Alignment very slow** | Wrong model or CPU mode | Check you're using `--device cuda` |
| **Laptop shuts down** | Overheating | Use smaller model, external cooling pad |
| **Model won't download** | Network/storage | Pre-download: `python -c "from transformers import AutoModel; AutoModel.from_pretrained('distilbert-base-multilingual-cased')"` |
| **GPU not detected** | Old driver | Update NVIDIA driver to 450+ |

## Performance Expectations

With DistilBERT on RTX 1070:

```
Single sentence:  Instant
100 sentences:    ~20-30 seconds
1000 sentences:   ~4-5 minutes
10K sentences:    ~40-50 minutes
100K sentences:   ~7-10 hours (overnight)
```

## PyTorch Installation Details

RTX 1070 is compatible with PyTorch 2.4.0 with CUDA 11.8:

```bash
# Correct installation (with CUDA index URL)
pip install torch==2.4.0 torchvision==0.19.0 torchaudio==2.4.0 \
  --index-url https://download.pytorch.org/whl/cu118

# Verify
python -c "import torch; print(torch.version.cuda)"  # Should show 11.8
```

**Important**: Must use `--index-url` or you get CPU-only PyTorch!

## Model Compatibility Matrix

| Model | 8GB VRAM | 6GB VRAM | 4GB VRAM | Notes |
|-------|----------|----------|----------|-------|
| distilbert-base-multilingual-cased | ✅ Safe | ✅ Safe | ⚠️ Tight | RECOMMENDED |
| bert-base-multilingual-cased | ⚠️ Tight | ⚠️ Risky | ❌ OOM | Monitor memory |
| xlm-roberta-base | ⚠️ Risky | ❌ OOM | ❌ OOM | Avoid |
| xlm-roberta-large | ❌ OOM | ❌ OOM | ❌ OOM | Don't use |
| mBERT-large | ❌ OOM | ❌ OOM | ❌ OOM | Don't use |

## File Descriptions

### `environment-rtx-1070-laptop.yml`

Full Conda environment with:
- Python 3.12
- PyTorch 2.4.0 (CUDA 11.8)
- awesome-align (neural)
- Development tools (black, ruff, pylint, mypy)
- Documentation tools (sphinx)

**Use this** for complete setup.

### `environment-rtx-1070-laptop-minimal.yml`

Minimal Conda environment with:
- Python 3.12
- pytest, pytest-cov
- sortedcontainers

No PyTorch or neural alignment.

**Use this** for storage-constrained laptops, add neural later.

### `requirements-rtx-1070-laptop.txt` & `requirements-rtx-1070-laptop-neural.txt`

pip equivalents of the Conda files.

**Use these** if you prefer pip over Conda.

## Alternative: Statistical Alignment (fast_align)

For better battery life and no thermal issues:

```bash
# Build fast_align (one-time setup)
git clone https://github.com/clab/fast_align.git
cd fast_align && mkdir build && cd build
cmake .. && make
export FAST_ALIGN_BIN=$(pwd)/fast_align

# Use with BhaashikPyAlign
bhaashik-align sentence \
  --src "the cat" --tgt "le chat" \
  --aligner fast
```

**Advantages**:
- No GPU needed (uses CPU)
- 10-15 sentences/sec (very fast)
- Very low power (saves battery)
- No thermal issues

**Disadvantages**:
- Lower quality than neural models
- Language-pair specific (not multilingual)

## Thermal Management Tips

1. **Ensure good ventilation** (not on blankets, soft surfaces)
2. **Use laptop cooling pad** (optional, helps a lot)
3. **Elevate laptop** for better airflow
4. **Close unnecessary applications** (reduces background load)
5. **Monitor temperature** during alignment
6. **Always plug in** for long runs (saves battery)
7. **Use CPU mode** if thermal throttling (safer, slower)

## Storage Considerations

RTX 1070 laptops typically have limited storage:

```bash
# Check cache size
du -sh ~/.cache/huggingface/

# Models cached:
# - DistilBERT: ~400 MB
# - BERT Base: ~350 MB
# - xlm-roberta-base: ~750 MB

# Total for all models: ~1.5 GB
```

## Comparison with Other Systems

| System | GPU Memory | Model | Speed | Battery | Thermal |
|--------|-----------|-------|-------|---------|---------|
| **RTX 1070 Laptop** | 8 GB | DistilBERT | 4-5 s/s | ⚠️ Drains fast | ⚠️ Monitor |
| RTX 1070 Desktop | 8 GB | BERT Base | 5-6 s/s | N/A | ✅ OK |
| Titan Xp Desktop | 12 GB | xlm-roberta | 2-3 s/s | N/A | ✅ OK |
| Modern RTX 3080 | 10 GB | xlm-roberta | 3-4 s/s | N/A | ✅ OK |

## Getting Help

1. **Quick ref**: This file (you're reading it!)
2. **Detailed guide**: `docs/legacy/INSTALL-RTX-1070-LAPTOP.md`
3. **General setup**: `SETUP.md` in repository root
4. **CLI help**: `bhaashik-align --help`
5. **Troubleshooting**: See "Common Issues" section above

## Key Takeaways

✅ **DO**:
- Use **DistilBERT** model (safe, good speed)
- Monitor **temperature** (keep < 80°C)
- **Plug in** laptop for alignment
- Use **fast_align** for battery operation
- Monitor **GPU memory** with nvidia-smi

❌ **DON'T**:
- Use xlm-roberta-base (too large)
- Run alignment on battery
- Ignore thermal throttling
- Skip driver updates
- Forget to monitor memory usage

## Quick Start Command (Copy-Paste Ready)

```bash
# One command to get started
git clone --branch refactor/reconcile-pyalign --single-branch https://github.com/bhaashik/BhaashikPyAlign.git && \
cd BhaashikPyAlign && \
conda env create -f config/legacy/environment-rtx-1070-laptop.yml && \
conda activate bhaashik-pyalign-rtx-1070-laptop && \
pip install -e ".[dev]" && \
bhaashik-align sentence --src "the cat" --tgt "le chat" --awesome-model distilbert-base-multilingual-cased --device cuda
```

That's it! You're ready to go.
