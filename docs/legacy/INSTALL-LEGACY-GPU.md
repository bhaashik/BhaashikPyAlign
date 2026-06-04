# Legacy GPU Installation Guide

Quick setup guide for BhaashikPyAlign on older NVIDIA GPUs (GTX 1070, GTX 1060, etc.)

## Prerequisites

1. **NVIDIA GPU** with CUDA compute capability 6.1+ (Pascal/Maxwell architecture)
   - GTX 1070, GTX 1060, GTX 1080, GTX 980, etc.

2. **NVIDIA Driver** version 450.x or newer
   ```bash
   nvidia-smi  # Check driver version
   ```

3. **Conda** (Miniconda or Anaconda)
   ```bash
   # If you don't have conda, install Miniconda:
   wget https://repo.anaconda.com/miniconda/Miniconda3-latest-Linux-x86_64.sh
   bash Miniconda3-latest-Linux-x86_64.sh
   ```

## Installation Steps

### Step 1: Create Conda Environment

```bash
cd /path/to/BhaashikPyAlign
conda env create -f environment-legacy-gpu.yml
```

This will create an environment called `BhaashikPyAlign-legacy` with:
- Python 3.9
- PyTorch 1.13.1 with CUDA 11.7
- awesome-align and all dependencies

### Step 2: Activate Environment

```bash
conda activate BhaashikPyAlign-legacy
```

### Step 3: Install BhaashikPyAlign

```bash
pip install -e .
```

### Step 4: Verify Installation

```bash
# Check CUDA is available
python -c "import torch; print(f'CUDA available: {torch.cuda.is_available()}')"
python -c "import torch; print(f'GPU: {torch.cuda.get_device_name(0)}')"

# Check BhaashikPyAlign CLI
python -m bhaashik.align --help

# Test alignment (downloads ~700MB model on first run)
python -m bhaashik.align sentence \
  --src "the cat" --tgt "le chat" \
  --device cuda
```

## Quick Start Examples

### Example 1: Single Sentence Alignment

```bash
python -m bhaashik.align sentence \
  --src "the cat sat on the mat" \
  --tgt "le chat était sur le tapis" \
  --device cuda
```

### Example 2: File Alignment with Logging

```bash
# Tokenize files first (if raw text)
python -m bhaashik.align tokenize \
  --src-file data/corpus.eng \
  --tgt-file data/corpus.fra \
  --src-lang eng --tgt-lang fra

# Align with progress logging
python -m bhaashik.align --log-level INFO file \
  --src-file data/corpus.eng.tok \
  --tgt-file data/corpus.fra.tok \
  --output-dir output \
  --device cuda
```

### Example 3: Using Smaller Model (for 6GB VRAM)

```bash
python -m bhaashik.align file \
  --src-file data/corpus.eng.tok \
  --tgt-file data/corpus.fra.tok \
  --output-dir output \
  --awesome-model distilbert-base-multilingual-cased \
  --device cuda
```

### Example 4: Using fast_align (External Tool)

```bash
# First, install fast_align
git clone https://github.com/clab/fast_align
cd fast_align && mkdir build && cd build
cmake .. && make

# Then use it with BhaashikPyAlign
python -m bhaashik.align sentence \
  --src "the cat" --tgt "le chat" \
  --aligner fast \
  --fast-align-bin /path/to/fast_align/build/fast_align
```

## Model Recommendations for GTX 1070 (6-8GB VRAM)

### Recommended: DistilBERT (Best for limited VRAM)
```bash
--awesome-model distilbert-base-multilingual-cased  # ~1.5-2GB VRAM
```

### Default: BERT Base (Good balance)
```bash
--awesome-model bert-base-multilingual-cased  # ~2-3GB VRAM (default)
```

### High Quality: XLM-RoBERTa (If you have 8GB VRAM)
```bash
--awesome-model xlm-roberta-base  # ~3-4GB VRAM
```

### Indic Languages: Indic-BERT
```bash
--awesome-model ai4bharat/indic-bert  # ~2-3GB VRAM
```

See `environment-legacy-gpu.yml` for complete list of available models.

## Monitoring GPU Usage

```bash
# Watch GPU usage in real-time
watch -n 1 nvidia-smi

# Check VRAM usage during alignment
nvidia-smi --query-gpu=memory.used --format=csv
```

## Troubleshooting

### Out of Memory Error

**Solution 1:** Use smaller model
```bash
--awesome-model distilbert-base-multilingual-cased
```

**Solution 2:** Use CPU mode
```bash
--device cpu
```

**Solution 3:** Close other GPU applications
```bash
nvidia-smi  # Find processes using GPU
kill <pid>  # Kill unnecessary processes
```

### Model Download Fails

**Solution:** Download manually
```bash
python -c "from transformers import AutoModel; AutoModel.from_pretrained('bert-base-multilingual-cased', cache_dir='./models')"
```

Then use with:
```bash
--cache-dir ./models
```

### CUDA Version Mismatch

**Check versions:**
```bash
nvidia-smi  # Check driver CUDA version
python -c "import torch; print(torch.version.cuda)"  # Check PyTorch CUDA version
```

**Solution:** Driver CUDA version must be >= PyTorch CUDA version (11.7)

If driver is too old, either:
1. Update NVIDIA driver
2. Use CPU mode: `--device cpu`

## Performance Tips

1. **Use fast_align for large corpora** (faster, less memory)
   ```bash
   --aligner fast --fast-align-bin /path/to/fast_align
   ```

2. **Cache models locally** (avoid re-downloading)
   ```bash
   --cache-dir ~/.cache/huggingface
   ```

3. **Monitor VRAM** during alignment
   ```bash
   watch -n 1 nvidia-smi
   ```

4. **Use appropriate batch size** (automatically 1 for sentence pairs)

## Getting Help

```bash
# CLI help
python -m bhaashik.align --help
python -m bhaashik.align sentence --help
python -m bhaashik.align file --help
python -m bhaashik.align dir --help
python -m bhaashik.align tokenize --help

# Detailed documentation
cat environment-legacy-gpu.yml  # Complete CLI reference
cat LOGGING_GUIDE.md           # Logging examples
cat USAGE.md                   # Usage examples
```

## Complete Workflow Example

```bash
# 1. Activate environment
conda activate BhaashikPyAlign-legacy

# 2. Verify GPU
nvidia-smi
python -c "import torch; print(torch.cuda.is_available())"

# 3. Prepare data (tokenize if needed)
python -m bhaashik.align tokenize \
  --src-file data/corpus.eng \
  --tgt-file data/corpus.fra \
  --src-lang eng --tgt-lang fra \
  --verbose

# 4. Align with logging
python -m bhaashik.align --log-level INFO --log-file alignment.log file \
  --src-file data/corpus.eng.tok \
  --tgt-file data/corpus.fra.tok \
  --output-dir output \
  --awesome-model distilbert-base-multilingual-cased \
  --device cuda

# 5. Monitor progress
tail -f alignment.log | grep "Progress:"

# 6. Check results
ls -lh output/
head -20 output/corpus.sym.A3.final
```

## Environment Files

- `environment-legacy-gpu.yml` - For GTX 1070, GTX 1060 (CUDA 11.7, PyTorch 1.13)
- `environment.yml` - For modern GPUs (CUDA 12.x, PyTorch 2.9+)

Choose the environment that matches your hardware.
