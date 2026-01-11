## Install and Recreate

```bash
git clone https://github.com/YOUR_USERNAME/BhaashikPyAlign.git
cd BhaashikPyAlign

# Environment
conda create -n bhaashik_py_align python=3.12 -y
conda activate bhaashik_py_align
pip install -e .
pip install sortedcontainers pytest pytest-cov

# Optional neural aligner
pip install awesome-align  # pulls PyTorch; first run downloads ~700MB model

# Optional fast_align (statistical)
# Build from https://github.com/clab/fast_align and set FAST_ALIGN_BIN or put binary on PATH

# Optional Indic tokenization
pip install indic-nlp-library  # enables --tokenizer indicnlp with lang codes

# Tests (set TMPDIR to a writable dir if needed)
TMPDIR=./tmp pytest -q

### Using conda env YAML
```bash
conda env create -f environment.yml
conda activate bhaashik_py_align
# Optional neural: pip install awesome-align  # will pull PyTorch
# Optional fast_align: build and set FAST_ALIGN_BIN or put on PATH
```

### Running the CLI
```bash
# Console script (installed): bhaashik-align
bhaashik-align --help

# Module entry point also works
python -m bhaashik_py_align.align.word.align_pipeline --help

# Example: directory alignment (console script)
bhaashik-align dir   --src-dir data/src --tgt-dir data/tgt --output-root out --src-lang eng --tgt-lang fra

# Tokenizer controls (whitespace default; IndicNLP requires indic-nlp-library)
bhaashik-align sentence --src "मैं घर जाता हूं" --tgt "हम घर जाईं" --tokenizer indicnlp --src-lang-code hi --tgt-lang-code bho
```


### Using conda env YAML
```bash
conda env create -f environment.yml
conda activate bhaashik_py_align
# Optional neural: pip install awesome-align  # will pull PyTorch
# Optional fast_align: build and set FAST_ALIGN_BIN or put on PATH
```

# Optional: minimal Dockerfile (Python slim base)
# FROM python:3.12-slim
# RUN apt-get update && apt-get install -y build-essential cmake git && rm -rf /var/lib/apt/lists/*
# WORKDIR /app
# COPY . .
# RUN pip install --no-cache-dir -e . && pip install --no-cache-dir sortedcontainers pytest pytest-cov
# # Optional: pip install awesome-align (will pull PyTorch CPU)
# # Optional: build fast_align inside the image if needed
# CMD ["bash"]

# Optional: multi-stage Dockerfile with fast_align build
# ---
# FROM python:3.12-slim AS base
# RUN apt-get update && apt-get install -y build-essential cmake git && rm -rf /var/lib/apt/lists/*
#
# FROM base AS fastalign-builder
# WORKDIR /build
# RUN git clone https://github.com/clab/fast_align.git
# WORKDIR /build/fast_align
# RUN mkdir -p build && cd build && cmake .. && make
#
# FROM base AS app
# WORKDIR /app
# COPY . .
# # Copy fast_align binary from builder (adjust path if the binary differs)
# COPY --from=fastalign-builder /build/fast_align/build/fast_align /usr/local/bin/fast_align
# RUN pip install --no-cache-dir -e . && pip install --no-cache-dir sortedcontainers pytest pytest-cov
# # Optional neural: pip install awesome-align  (CPU by default)
# ENV FAST_ALIGN_BIN=/usr/local/bin/fast_align
# CMD ["bash"]
```
