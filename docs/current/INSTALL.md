# Installation Guide

Complete installation instructions for BhaashikPyAlign on all platforms.

## Table of Contents

- [Quick Start](#quick-start)
  - [Modern GPUs](#modern-gpus-rtx-3040-a100-etc)
  - [Legacy GPUs](#legacy-gpus-gtx-1070-1060-980-etc)
  - [CPU Only](#cpu-only-no-gpu)
- [Manual Installation](#manual-installation)
- [Verification](#verification)
- [Optional Dependencies](#optional-dependencies)
- [Docker Installation](#docker-installation)
- [Troubleshooting](#troubleshooting)
- [CLI Guide](CLI.md)

---

## Quick Start

### Modern GPUs (RTX 30/40, A100, etc.)

**Requirements:**
- NVIDIA GPU with CUDA compute capability 7.0+ (Ampere/Turing architecture)
- NVIDIA Driver 515.x or newer
- CUDA 12.x support
- 8GB+ VRAM recommended

**Installation:**
```bash
# Clone repository
git clone --branch refactor/reconcile-pyalign --single-branch https://github.com/bhaashik/BhaashikPyAlign.git
cd BhaashikPyAlign

# Create environment
conda env create -f environment.yml
conda activate BhaashikPyAlign

# Install package
pip install -e .

# Verify GPU support
python -c "import torch; print(f'CUDA: {torch.cuda.is_available()}')"
python -c "import torch; print(f'GPU: {torch.cuda.get_device_name(0)}')"

# Test installation
python -m bhaashik.align sentence --src "the cat" --tgt "le chat"
```

**Environment Specifications:**
- Python: 3.12
- PyTorch: 2.9.0
- CUDA: 12.8
- awesome-align: 0.1.7
- transformers: Latest

---

### Legacy GPUs (GTX 1070, 1060, 980, etc.)

**Requirements:**
- NVIDIA GPU with CUDA compute capability 6.1+ (Pascal/Maxwell architecture)
- NVIDIA Driver 450.x or newer
- 6GB+ VRAM (4GB minimum with DistilBERT)

**Supported GPUs:**
- GTX 1070 / 1070 Ti / 1070 Mobile (6-8GB VRAM) ⭐ **Primary Target**
- GTX 1060 (6GB VRAM)
- GTX 1080 / 1080 Ti (8-11GB VRAM)
- GTX 980 / 980 Ti (4-6GB VRAM)
- GTX TITAN X (12GB VRAM)

**Installation:**
```bash
# Clone repository
git clone --branch refactor/reconcile-pyalign --single-branch https://github.com/bhaashik/BhaashikPyAlign.git
cd BhaashikPyAlign

# Create legacy environment
conda env create -f environment-legacy-gpu.yml
conda activate BhaashikPyAlign-legacy

# Install package
pip install -e .

# Verify GPU support
python -c "import torch; print(f'CUDA: {torch.cuda.is_available()}')"
python -c "import torch; print(f'GPU: {torch.cuda.get_device_name(0)}')"
nvidia-smi  # Check VRAM usage

# Test with recommended model for 6GB VRAM
python -m bhaashik.align sentence \
  --src "the cat" --tgt "le chat" \
  --awesome-model distilbert-base-multilingual-cased \
  --device cuda
```

**Environment Specifications:**
- Python: 3.9
- PyTorch: 1.13.1
- CUDA: 11.7
- awesome-align: 0.1.7
- transformers: 4.28.1

**Model Recommendations by VRAM:**
```bash
# 4GB VRAM (GTX 960, GTX 980)
--awesome-model distilbert-base-multilingual-cased --device cuda

# 6GB VRAM (GTX 1060, GTX 1070)
--awesome-model distilbert-base-multilingual-cased --device cuda  # Recommended
--awesome-model bert-base-multilingual-cased --device cuda         # Also works

# 8GB+ VRAM (GTX 1080, TITAN X)
--awesome-model xlm-roberta-base --device cuda                     # Higher quality
```

See [INSTALL-LEGACY-GPU.md](INSTALL-LEGACY-GPU.md) for complete legacy GPU guide including:
- Memory optimization tips
- Complete CLI reference
- HuggingFace model recommendations
- Troubleshooting for old GPUs

---

### CPU Only (No GPU)

**For systems without NVIDIA GPU or for testing:**

```bash
# Clone repository
git clone --branch refactor/reconcile-pyalign --single-branch https://github.com/bhaashik/BhaashikPyAlign.git
cd BhaashikPyAlign

# Create environment (modern or legacy)
conda env create -f environment.yml
conda activate BhaashikPyAlign

# Install package
pip install -e .

# Test with CPU mode
python -m bhaashik.align sentence \
  --src "the cat" --tgt "le chat" \
  --device cpu
```

**Note:** CPU mode is slower but works on any system. Consider using fast_align for better CPU performance on large corpora.

---

## Manual Installation

### Prerequisites

1. **Conda** (Miniconda or Anaconda)
   ```bash
   # Install Miniconda if needed
   wget https://repo.anaconda.com/miniconda/Miniconda3-latest-Linux-x86_64.sh
   bash Miniconda3-latest-Linux-x86_64.sh
   ```

2. **NVIDIA Driver** (for GPU support)
   ```bash
   # Check driver version
   nvidia-smi

   # Verify CUDA version (shown in top right of nvidia-smi output)
   # Driver 515+ supports CUDA 12.x (modern GPUs)
   # Driver 450+ supports CUDA 11.7 (legacy GPUs)
   ```

### Step-by-Step Installation

```bash
# 1. Clone repository
git clone --branch refactor/reconcile-pyalign --single-branch https://github.com/bhaashik/BhaashikPyAlign.git
cd BhaashikPyAlign

# 2. Create conda environment manually
conda create -n bhaashik-pyalign python=3.12 -y
conda activate bhaashik-pyalign

# 3. Install core dependencies
pip install sortedcontainers>=2.4.0

# 4. Install PyTorch (choose based on your system)

# Modern GPU (CUDA 12.x)
pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu121

# Legacy GPU (CUDA 11.7)
pip install torch==1.13.1 torchvision==0.14.1 torchaudio==0.13.1 --index-url https://download.pytorch.org/whl/cu117

# CPU only
pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cpu

# 5. Install awesome-align (for neural alignment)
pip install awesome-align

# 6. Install package in development mode
pip install -e .

# 7. (Optional) Install testing dependencies
pip install pytest pytest-cov

# 8. (Optional) Install Indic NLP support
pip install indic-nlp-library
```

---

## Verification

### Verify Installation

```bash
# Check CLI is available
python -m bhaashik.align --help

# Check Python API
python -c "from bhaashik.align import WordAligner; print('OK')"

# Check CUDA support (GPU only)
python -c "import torch; print(f'CUDA available: {torch.cuda.is_available()}')"
python -c "import torch; print(f'CUDA version: {torch.version.cuda}')"
python -c "import torch; print(f'GPU: {torch.cuda.get_device_name(0) if torch.cuda.is_available() else \"None\"}')"
```

### Quick Test

```bash
# Test alignment (downloads ~700MB model on first run)
python -m bhaashik.align sentence --src "the cat" --tgt "le chat"

# Test with logging
python -m bhaashik.align --log-level INFO sentence --src "hello" --tgt "bonjour"

# Test GPU usage (if available)
python -m bhaashik.align sentence --src "test" --tgt "test" --device cuda

# Monitor GPU during test
nvidia-smi  # Check VRAM usage
```

### Run Tests

```bash
# Run all tests
pytest tests/

# Run with coverage
pytest --cov=bhaashik.align tests/

# Run specific test
pytest tests/test_basic.py -v
```

---

## Optional Dependencies

### fast_align (Statistical Alignment)

**Installation from source:**
```bash
# Clone and build
git clone https://github.com/clab/fast_align
cd fast_align
mkdir build && cd build
cmake ..
make

# Verify binary
./fast_align --help

# Set environment variable (optional)
export FAST_ALIGN_BIN=/path/to/fast_align/build/fast_align

# Or use full path in commands
python -m bhaashik.align sentence \
  --src "the cat" --tgt "le chat" \
  --aligner fast \
  --fast-align-bin /path/to/fast_align/build/fast_align
```

**Pre-compiled binaries:**
- Ubuntu/Debian: May be available in packages
- Windows: Build from source or use WSL
- macOS: Build from source with Homebrew

### IndicNLP (Indic Language Tokenization)

```bash
# Install IndicNLP library
pip install indic-nlp-library

# Test Indic tokenization
python -m bhaashik.align tokenize \
  --src-file data/corpus.eng --tgt-file data/corpus.hin \
  --src-lang eng --tgt-lang hin \
  --tokenizer indicnlp \
  --verbose
```

---

## Docker Installation

### Minimal Docker Image (Python Base)

```dockerfile
FROM python:3.12-slim

# Install build tools
RUN apt-get update && \
    apt-get install -y build-essential cmake git && \
    rm -rf /var/lib/apt/lists/*

# Set working directory
WORKDIR /app

# Copy project
COPY . .

# Install dependencies
RUN pip install --no-cache-dir -e . && \
    pip install --no-cache-dir sortedcontainers pytest pytest-cov

# Optional: Install awesome-align (CPU version)
RUN pip install --no-cache-dir awesome-align

CMD ["bash"]
```

**Build and run:**
```bash
docker build -t bhaashik-py-align .
docker run -it bhaashik-py-align python -m bhaashik.align --help
```

### Multi-Stage Docker with fast_align

```dockerfile
# Stage 1: Build fast_align
FROM python:3.12-slim AS fastalign-builder

RUN apt-get update && \
    apt-get install -y build-essential cmake git && \
    rm -rf /var/lib/apt/lists/*

WORKDIR /build
RUN git clone https://github.com/clab/fast_align.git && \
    cd fast_align && \
    mkdir build && cd build && \
    cmake .. && make

# Stage 2: Application
FROM python:3.12-slim

RUN apt-get update && \
    apt-get install -y build-essential && \
    rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Copy fast_align binary from builder
COPY --from=fastalign-builder /build/fast_align/build/fast_align /usr/local/bin/fast_align

# Copy project
COPY . .

# Install dependencies
RUN pip install --no-cache-dir -e . && \
    pip install --no-cache-dir sortedcontainers pytest pytest-cov awesome-align

# Set environment variable
ENV FAST_ALIGN_BIN=/usr/local/bin/fast_align

CMD ["bash"]
```

### Docker with GPU Support (NVIDIA Container Toolkit)

**Prerequisites:**
```bash
# Install NVIDIA Container Toolkit
curl -s -L https://nvidia.github.io/nvidia-docker/gpgkey | sudo apt-key add -
distribution=$(. /etc/os-release;echo $ID$VERSION_ID)
curl -s -L https://nvidia.github.io/nvidia-docker/$distribution/nvidia-docker.list | \
  sudo tee /etc/apt/sources.list.d/nvidia-docker.list
sudo apt-get update && sudo apt-get install -y nvidia-container-toolkit
sudo systemctl restart docker
```

**Dockerfile with GPU:**
```dockerfile
FROM nvidia/cuda:12.1.0-base-ubuntu22.04

RUN apt-get update && \
    apt-get install -y python3.12 python3-pip git && \
    rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY . .

RUN pip3 install --no-cache-dir -e . && \
    pip3 install --no-cache-dir torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu121 && \
    pip3 install --no-cache-dir awesome-align sortedcontainers

CMD ["bash"]
```

**Run with GPU:**
```bash
docker build -t bhaashik-gpu .
docker run --gpus all -it bhaashik-gpu

# Inside container
python3 -c "import torch; print(torch.cuda.is_available())"
python -m bhaashik.align sentence --src "test" --tgt "test" --device cuda
```

---

## Troubleshooting

### CUDA Not Available

**Problem:** `torch.cuda.is_available()` returns `False`

**Solutions:**

1. Check NVIDIA driver:
   ```bash
   nvidia-smi
   # If command not found, install NVIDIA driver
   ```

2. Check PyTorch CUDA version matches driver:
   ```bash
   python -c "import torch; print(torch.version.cuda)"
   nvidia-smi  # Check driver CUDA version
   ```

3. Reinstall PyTorch with correct CUDA version:
   ```bash
   # For modern GPUs (CUDA 12.1)
   pip install torch --index-url https://download.pytorch.org/whl/cu121 --force-reinstall

   # For legacy GPUs (CUDA 11.7)
   pip install torch==1.13.1 --index-url https://download.pytorch.org/whl/cu117 --force-reinstall
   ```

### Out of Memory Errors

**Problem:** `RuntimeError: CUDA out of memory`

**Solutions:**

1. Use smaller model:
   ```bash
   --awesome-model distilbert-base-multilingual-cased
   ```

2. Close other GPU processes:
   ```bash
   nvidia-smi  # Find GPU processes
   kill <pid>
   ```

3. Use CPU mode:
   ```bash
   --device cpu
   ```

4. Use fast_align instead:
   ```bash
   --aligner fast --fast-align-bin /path/to/fast_align
   ```

### Import Errors

**Problem:** `ImportError: cannot import name 'WordAligner'`

**Solutions:**

1. Ensure package is installed:
   ```bash
   pip install -e .
   ```

2. Check Python path:
   ```bash
   python -c "import sys; print('\\n'.join(sys.path))"
   ```

3. Reinstall package:
   ```bash
   pip uninstall bhaashik-py-align
   pip install -e .
   ```

### Conda Environment Issues

**Problem:** Environment creation fails

**Solutions:**

1. Update conda:
   ```bash
   conda update -n base conda
   ```

2. Clear conda cache:
   ```bash
   conda clean --all
   ```

3. Create environment manually (see Manual Installation section)

### Model Download Failures

**Problem:** HuggingFace model download fails

**Solutions:**

1. Check internet connection

2. Download manually:
   ```bash
   python -c "from transformers import AutoModel; AutoModel.from_pretrained('bert-base-multilingual-cased', cache_dir='./models')"
   ```

3. Use cache directory:
   ```bash
   --cache-dir ~/.cache/huggingface
   ```

4. Use alternative mirror (if in China):
   ```bash
   export HF_ENDPOINT=https://hf-mirror.com
   ```

---

## Environment Files

The repository includes two conda environment files:

1. **environment.yml** - Modern GPUs
   - Python 3.12, PyTorch 2.9.0, CUDA 12.8
   - For RTX 30/40 series, A100, etc.

2. **environment-legacy-gpu.yml** - Legacy GPUs
   - Python 3.9, PyTorch 1.13.1, CUDA 11.7
   - For GTX 900/1000 series, Pascal/Maxwell architecture
   - **Includes complete CLI documentation in comments**

Choose the appropriate environment for your hardware.

---

## Getting Help

### Documentation
- [README.md](README.md) - Project overview and quick examples
- [CLI.md](CLI.md) - Current CLI quickstart, coverage audits, and collocation extraction
- [USAGE.md](USAGE.md) - **Complete CLI and API reference**
- [INSTALL-LEGACY-GPU.md](INSTALL-LEGACY-GPU.md) - **Legacy GPU guide**
- [LOGGING_GUIDE.md](LOGGING_GUIDE.md) - Logging and debugging

### CLI Help
```bash
python -m bhaashik.align --help
python -m bhaashik.align <command> --help
```

Use `python -m bhaashik.align coverage --help` and `python -m bhaashik.align collocations --help`
for the new audit and collocation workflows.

### Support
- GitHub Issues: https://github.com/bhaashik/BhaashikPyAlign/issues
- Documentation: See docs/ directory
