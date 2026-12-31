# BhaashikPyAlign Installation Guide for NVIDIA RTX 1070 (Laptop)

Complete setup guide for running BhaashikPyAlign on NVIDIA RTX 1070 mobile GPU in laptop systems with careful VRAM management and thermal considerations.

## RTX 1070 (Laptop) Specifications

| Spec | Value |
|------|-------|
| **GPU Memory** | 8 GB GDDR5 (critically constrained) |
| **CUDA Compute Capability** | 6.1 (Pascal architecture) |
| **Memory Bandwidth** | 320 GB/s |
| **TDP (Power)** | 120-150W (battery draining) |
| **Architecture** | Pascal mobile variant |
| **Release Year** | 2016-2017 |
| **Compatible CUDA Versions** | 11.x, 12.x |
| **Recommended PyTorch** | 2.4.0 with CUDA 11.8 |
| **Thermal Threshold** | 85°C (max safe), 80°C (recommended) |

## ⚠️ Important: RTX 1070 Laptop Constraints

Unlike desktop GPUs, mobile RTX 1070 has unique challenges:

### 1. **VRAM is Critically Limited (8GB)**
- Must use smaller models than desktop variants
- Monitor memory usage continuously
- Risk of out-of-memory (OOM) errors
- Recommend: distilbert-base-multilingual-cased (~1.5-2GB)

### 2. **Thermal Management**
- Mobile GPUs thermal-throttle at 85°C
- Ensure good laptop ventilation
- Monitor temperature during alignment
- Consider using CPU for preprocessing (cooler, faster)

### 3. **Power Consumption**
- GPU alignment draws 30-50W
- Drains laptop battery quickly
- Always plug in for long alignment runs
- Consider CPU-based statistical alignment to save power

### 4. **Driver Compatibility**
- Older laptops may have outdated NVIDIA drivers
- Minimum required: 450.x
- Check driver version: `nvidia-smi`

## Prerequisites

### Hardware & Drivers

```bash
# Verify RTX 1070 is detected
lspci | grep NVIDIA

# Check NVIDIA driver (must be 450.x or newer)
nvidia-smi

# Check GPU memory (should show ~8GB)
nvidia-smi --query-gpu=memory.total --format=csv,noheader

# Check GPU temperature (should be < 80°C at idle)
nvidia-smi --query-gpu=temperature.gpu --format=csv,noheader
```

**Expected output**:
```
GPU: NVIDIA GeForce RTX 1070 (Laptop)
Memory: 8192 MiB
Temp: 30-50°C (at idle)
```

### Software Requirements

- **Linux/Windows/macOS** (Windows 10+ recommended for driver support)
- **NVIDIA Driver**: 450.x or newer (for RTX 1070 support)
- **CUDA Toolkit**: 11.8 or 12.x (optional, PyTorch bundles runtime)
- **cuDNN**: 8.x (optional, PyTorch handles this)
- **Python**: 3.12+ (via Conda)
- **Conda**: Miniconda or Anaconda

### Install Conda (if needed)

```bash
# Windows: Download from https://docs.conda.io/projects/conda/en/latest/user-guide/install/windows.html
# Linux
wget https://repo.anaconda.com/miniconda/Miniconda3-latest-Linux-x86_64.sh
bash Miniconda3-latest-Linux-x86_64.sh

# After installation, verify
conda --version
```

## Installation Methods

### Method 1: Recommended Setup for RTX 1070 Laptop

```bash
# Clone repository
git clone --branch refactor/reconcile-pyalign --single-branch https://github.com/bhaashik/BhaashikPyAlign.git
cd BhaashikPyAlign

# Create RTX 1070 laptop environment
conda env create -f config/legacy/environment-rtx-1070-laptop.yml

# Activate
conda activate bhaashik-pyalign-rtx-1070-laptop

# Install package
pip install -e ".[dev]"

# Verify GPU
python << 'EOF'
import torch
print(f"GPU: {torch.cuda.get_device_name(0)}")
print(f"Memory: {torch.cuda.get_device_properties(0).total_memory / 1e9:.1f} GB")
print(f"CUDA available: {torch.cuda.is_available()}")
EOF
```

### Method 2: Minimal Setup (Core Only)

For laptops with storage constraints or older drivers:

```bash
# Create minimal environment (no PyTorch)
conda env create -f config/legacy/environment-rtx-1070-laptop-minimal.yml
conda activate bhaashik-pyalign-rtx-1070-laptop-minimal

# Install package core only
pip install -e .

# Add neural alignment later (if you have good ventilation + good power):
pip install torch==2.4.0 --index-url https://download.pytorch.org/whl/cu118
pip install -r config/legacy/requirements-rtx-1070-laptop-neural.txt
```

### Method 3: Pure pip Installation

```bash
# Create virtual environment
python3.12 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r config/legacy/requirements-rtx-1070-laptop.txt

# Install PyTorch with correct CUDA index
pip install torch==2.4.0 --index-url https://download.pytorch.org/whl/cu118

# Install neural alignment
pip install -r config/legacy/requirements-rtx-1070-laptop-neural.txt

# Install package
pip install -e ".[dev]"
```

## Critical: Model Selection for RTX 1070

With only 8GB VRAM, model choice is **crucial**. Choose wrong = out-of-memory crash.

### ✅ RECOMMENDED: DistilBERT (1.5-2 GB VRAM)

```bash
bhaashik-align file \
  --src-file data/corpus.eng.tok \
  --tgt-file data/corpus.fra.tok \
  --output-dir output \
  --awesome-model distilbert-base-multilingual-cased \
  --device cuda
```

| Metric | Value |
|--------|-------|
| VRAM Usage | 1.5-2 GB (safe) |
| Speed | 4-5 sentences/sec |
| Quality | Good (not the best) |
| Languages | 104+ multilingual |
| Recommendation | ⭐ Use this |

### ⚠️ OK but Risky: BERT Base (2-3 GB VRAM)

```bash
bhaashik-align file \
  --src-file data/corpus.eng.tok \
  --tgt-file data/corpus.fra.tok \
  --output-dir output \
  --awesome-model bert-base-multilingual-cased \
  --device cuda
```

| Metric | Value |
|--------|-------|
| VRAM Usage | 2-3 GB (tight) |
| Speed | 2-3 sentences/sec |
| Quality | Excellent |
| Languages | 104+ multilingual |
| Recommendation | ⚠️ Use with caution, monitor memory |

### ❌ TOO LARGE: XLM-RoBERTa Base (3-4 GB VRAM)

```bash
# NOT RECOMMENDED for RTX 1070 laptop
bhaashik-align sentence \
  --src "..." --tgt "..." \
  --awesome-model xlm-roberta-base \
  --device cuda
```

| Metric | Value |
|--------|-------|
| VRAM Usage | 3-4 GB (dangerous) |
| Speed | 2-3 sentences/sec |
| Quality | Excellent |
| Languages | 104+ multilingual |
| Recommendation | ❌ Risky, likely OOM |

### ❌ VERY LARGE: mBERT Large, XLM-R Large

Don't use these. They need 6GB+ VRAM.

## Verification Steps

### Step 1: Verify GPU Detection

```bash
nvidia-smi

# Expected:
# NVIDIA RTX 1070 (Laptop) with ~8GB memory
```

### Step 2: Verify CUDA & PyTorch

```bash
python << 'EOF'
import torch
print(f"PyTorch: {torch.__version__}")
print(f"CUDA available: {torch.cuda.is_available()}")
print(f"GPU: {torch.cuda.get_device_name(0)}")
print(f"Memory: {torch.cuda.get_device_properties(0).total_memory / 1e9:.1f} GB")
print(f"CUDA version: {torch.version.cuda}")
EOF

# Expected output:
# PyTorch: 2.4.0
# CUDA available: True
# GPU: NVIDIA GeForce RTX 1070 (Laptop)
# Memory: 8.0 GB
```

### Step 3: Check Temperature & Power

```bash
# Monitor GPU temperature (should be < 50°C at idle)
nvidia-smi --query-gpu=temperature.gpu --format=csv,noheader

# Check power draw
nvidia-smi --query-gpu=power.draw --format=csv,noheader
```

### Step 4: Verify BhaashikPyAlign

```bash
bhaashik-align --help

# Or via module
python -m bhaashik.align --help
```

### Step 5: Test with Recommended Model

```bash
# Quick GPU test (DistilBERT, ~1.5-2GB VRAM)
bhaashik-align sentence \
  --src "the cat sat on the mat" \
  --tgt "le chat était assis sur le tapis" \
  --awesome-model distilbert-base-multilingual-cased \
  --device cuda \
  --log-level INFO

# Monitor in another terminal
nvidia-smi -lms 1000  # Updates every second
```

The first run downloads the model (~400MB for DistilBERT). Be patient.

## Complete Workflow Example

```bash
# 1. Create and activate environment
conda env create -f config/legacy/environment-rtx-1070-laptop.yml
conda activate bhaashik-pyalign-rtx-1070-laptop

# 2. Verify GPU and temperature
nvidia-smi
nvidia-smi --query-gpu=temperature.gpu --format=csv,noheader

# 3. Install package
pip install -e ".[dev]"

# 4. Prepare corpus (if needed)
python -m bhaashik.align tokenize \
  --src-file data/corpus.eng \
  --tgt-file data/corpus.fra \
  --src-lang eng --tgt-lang fra \
  --verbose

# 5. Align with DistilBERT (safe for RTX 1070)
python -m bhaashik.align --log-level INFO --log-file align.log file \
  --src-file data/corpus.eng.tok \
  --tgt-file data/corpus.fra.tok \
  --output-dir output \
  --awesome-model distilbert-base-multilingual-cased \
  --device cuda

# 6. Monitor in another terminal
watch -n 1 'nvidia-smi | grep -A 1 "Memory-Usage"; nvidia-smi --query-gpu=temperature.gpu --format=csv,noheader'

# 7. Check results
head -20 output/corpus.sym.A3.final
```

## Performance Expectations

Performance on RTX 1070 laptop with DistilBERT:

| Workload | Throughput | GPU Memory | Time | Notes |
|----------|-----------|-----------|------|-------|
| Sentence pair | 4-5 sent/sec | 1.5-2 GB | Instant | Responsive |
| 100 sentence file | ~20-25 sec | 1.5-2 GB | ~30 sec | Good |
| 1000 sentence file | ~200-250 sec | 1.5-2 GB | ~4-5 min | Acceptable |
| 10K sentence file | ~2000-2500 sec | 1.5-2 GB | ~40-50 min | Plan for it |
| 100K sentence file | N/A | N/A | ~7-10 hours | Overnight |

**Notes**:
- Timings include first-run model download (~30 sec)
- DistilBERT is fast but lower quality than BERT Base
- For better quality, use BERT Base (slower: 2-3 sent/sec)
- For large corpora, consider fast_align (statistical, 10-15 sent/sec, CPU)

## Thermal Management

### Monitoring Temperature

```bash
# Real-time temperature monitoring
watch -n 1 nvidia-smi --query-gpu=temperature.gpu --format=csv,noheader

# Or continuous log
nvidia-smi --query-gpu=timestamp,temperature.gpu --format=csv,noheader > temp.log &
tail -f temp.log
```

### If Temperature Gets High (>75°C)

1. **Stop alignment** - Let GPU cool
2. **Improve ventilation**:
   - Move laptop to well-ventilated area
   - Use laptop stand to improve airflow
   - Use external cooling pad
3. **Switch to CPU**:
   ```bash
   # Use statistical alignment instead (fast_align)
   bhaashik-align sentence \
     --src "..." --tgt "..." \
     --aligner fast \
     --fast-align-bin /path/to/fast_align
   ```
4. **Use smaller model**:
   ```bash
   # Already using DistilBERT, can't go smaller
   # Consider CPU mode instead
   ```

## Battery Management

### Power Consumption

- **Idle**: 5-10W
- **CPU alignment**: 20-30W
- **GPU alignment**: 40-60W (depends on model size)

### Tips to Save Battery

1. **Use CPU mode for preprocessing**:
   ```bash
   # Tokenization doesn't need GPU (actually faster on CPU)
   bhaashik-align tokenize \
     --src-file data/corpus.eng \
     --tgt-file data/corpus.fra \
     --device cpu
   ```

2. **Use fast_align (statistical)**:
   ```bash
   # Faster, lower power, no GPU needed
   bhaashik-align sentence \
     --src "..." --tgt "..." \
     --aligner fast
   ```

3. **Always plug in for long runs**:
   ```bash
   # GPU alignment for 10K sentences = ~1 hour
   # That's 40-60W × 1 hour = too much battery drain
   # Always plug in first
   ```

## External Tool Setup: fast_align

For CPU-based statistical alignment (faster, no battery drain):

```bash
# Build fast_align
git clone https://github.com/clab/fast_align.git
cd fast_align
mkdir build && cd build
cmake ..
make

# Set environment variable
export FAST_ALIGN_BIN=/path/to/fast_align/build/fast_align

# Verify
$FAST_ALIGN_BIN --help

# Test with BhaashikPyAlign
bhaashik-align sentence \
  --src "the cat" --tgt "le chat" \
  --aligner fast
```

**Advantages**:
- No GPU needed (uses CPU)
- Faster alignment (10-15 sent/sec)
- Very low power (10-20W)
- Good for battery operation

**Disadvantages**:
- Lower quality than neural models
- No multilingual support (language-pair specific)

## Troubleshooting

### Out of Memory (OOM) Error

```
RuntimeError: CUDA out of memory. Tried to allocate X.XX GiB
```

**Solution**: Use smaller model or reduce corpus size

```bash
# Switch to DistilBERT (if using BERT Base)
--awesome-model distilbert-base-multilingual-cased

# Or use CPU mode
--device cpu

# Or use fast_align
--aligner fast
```

### GPU Throttling (Performance Degrades)

```
GPU temperature: 85°C+
Performance drops suddenly
```

**Solution**: Cool down the laptop

```bash
# Check temperature
nvidia-smi --query-gpu=temperature.gpu --format=csv,noheader

# Stop alignment and let cool
# Improve ventilation
# Use external cooling pad if needed
# Restart with smaller model

# Alternative: Use CPU mode
--device cpu
```

### CUDA Version Mismatch

```bash
# Check driver CUDA version
nvidia-smi

# Check PyTorch CUDA version
python -c "import torch; print(torch.version.cuda)"

# Reinstall PyTorch if mismatch
pip install torch==2.4.0 --index-url https://download.pytorch.org/whl/cu118 --force-reinstall
```

### Model Download Fails

```bash
# Pre-download model manually
python << 'EOF'
from transformers import AutoModel
model = AutoModel.from_pretrained('distilbert-base-multilingual-cased')
print("Model downloaded successfully!")
EOF

# Verify cache location
ls -lh ~/.cache/huggingface/hub/
```

### Older NVIDIA Driver Issues

```bash
# Check driver version (should be 450+)
nvidia-smi

# Update driver (varies by OS):
# Ubuntu: sudo apt install nvidia-driver-550
# Windows: Download from https://www.nvidia.com/Download/driverDetails.aspx
# macOS: Drivers bundled with system
```

## Performance Tuning

### Parallel Processing

For multiple small files:

```bash
# Process multiple language pairs in parallel
# (each uses separate GPU/CPU, safe on RTX 1070)

for lang_pair in en-fr en-de en-es; do
  bhaashik-align file \
    --src-file data/$lang_pair.src \
    --tgt-file data/$lang_pair.tgt \
    --output-dir output/$lang_pair \
    --awesome-model distilbert-base-multilingual-cased \
    --device cuda &
done

wait  # Wait for all to finish
```

### Model Caching

```bash
# Pre-download model to avoid re-downloads
export HF_HOME=~/.cache/huggingface
python -c "from transformers import AutoModel; AutoModel.from_pretrained('distilbert-base-multilingual-cased')"

# Then use normally (will read from cache)
bhaashik-align sentence --src "..." --tgt "..." --device cuda
```

### Storage Considerations

RTX 1070 laptops often have limited storage (256GB-512GB):

```bash
# Check cache size
du -sh ~/.cache/huggingface/

# Clear old models if needed
rm -rf ~/.cache/huggingface/hub/models--*  # Be careful!
```

## Environment Files Reference

| File | Purpose | VRAM | Use Case |
|------|---------|------|----------|
| `environment-rtx-1070-laptop.yml` | Full setup (RECOMMENDED) | ~6 GB (minimal) | Default choice |
| `environment-rtx-1070-laptop-minimal.yml` | Core only, no neural | <1 GB | Core/statistical alignment |
| `config/legacy/environment-titan-xp.yml` | High-end desktop (12GB VRAM) | ~6 GB | Desktop systems |
| `config/legacy/environment-legacy-gpu.yml` | GTX 1070 desktop (8GB) | ~6 GB | Desktop GTX 1070 |

## Comparison: RTX 1070 Laptop vs. Desktop

| Feature | RTX 1070 Laptop | RTX 1070 Desktop | Titan Xp Desktop |
|---------|---|---|---|
| VRAM | 8 GB | 8 GB | 12 GB |
| CUDA Compute | 6.1 | 6.1 | 6.1 |
| Power | 120-150W | 180W | 250W |
| Thermal Throttle | 85°C | 85°C | 90°C |
| Model Recommendation | DistilBERT | BERT Base | xlm-roberta-base |
| Speed (DistilBERT) | 4-5 sent/sec | 5-6 sent/sec | 6-7 sent/sec |
| Battery Friendly | No | N/A | N/A |

## Next Steps

1. **Complete installation** using Method 1 above
2. **Run verification tests** to ensure GPU works
3. **Monitor temperature** during first alignment
4. **Start with DistilBERT** model (safe choice)
5. **Scale up** if needed (larger corpora, better models)
6. **Consider fast_align** for production (faster, no GPU)

## Complete Verification Script

```bash
#!/bin/bash
# save as verify-rtx-1070.sh

echo "=== RTX 1070 Laptop Verification ==="

echo -e "\n1. GPU Detection:"
nvidia-smi | grep -A 2 "NVIDIA"

echo -e "\n2. GPU Memory:"
nvidia-smi --query-gpu=memory.total --format=csv,noheader

echo -e "\n3. GPU Temperature (should be < 50C idle):"
nvidia-smi --query-gpu=temperature.gpu --format=csv,noheader

echo -e "\n4. NVIDIA Driver Version:"
nvidia-smi | grep "Driver"

echo -e "\n5. PyTorch Installation:"
python -c "import torch; print(f'PyTorch: {torch.__version__}'); print(f'CUDA: {torch.cuda.is_available()}'); print(f'Device: {torch.cuda.get_device_name(0) if torch.cuda.is_available() else \"None\"}')"

echo -e "\n6. BhaashikPyAlign CLI:"
bhaashik-align --help | head -5

echo -e "\n7. Test Alignment (DistilBERT):"
bhaashik-align sentence \
  --src "the cat sat on the mat" \
  --tgt "le chat était assis sur le tapis" \
  --awesome-model distilbert-base-multilingual-cased \
  --device cuda

echo -e "\n=== Verification Complete ==="
```

Run with:
```bash
bash verify-rtx-1070.sh
```

## Support & Documentation

For more information:
- **General Setup**: See `SETUP.md` in repository root
- **RTX 1070 Quick Ref**: See `config/legacy/RTX-1070-LAPTOP-README.md`
- **Titan Xp Desktop**: See `docs/legacy/INSTALL-TITAN-XP.md`
- **Legacy GTX GPUs**: See `docs/legacy/INSTALL-LEGACY-GPU.md`
- **Usage Examples**: See `docs/legacy/USAGE.md`
- **CLI Help**: Run `bhaashik-align --help`
