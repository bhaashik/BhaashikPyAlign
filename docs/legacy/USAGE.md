> **Legacy reference** — Import paths in this document reflect the retired
> `bhaashik_py_align` package. The canonical path is `bhaashik.align`. The old
> compatibility shims are no longer shipped; these examples are retained for
> historical context only.

# BhaashikPyAlign Usage Guide

Complete reference for using BhaashikPyAlign CLI and Python API.

## Table of Contents

- [Quick Start](#quick-start)
- [CLI Commands](#cli-commands)
  - [Global Options](#global-options)
  - [tokenize - Preprocessing](#tokenize---preprocessing)
  - [sentence - Single Pair Alignment](#sentence---single-pair-alignment)
  - [file - File Pair Alignment](#file---file-pair-alignment)
  - [dir - Directory Alignment](#dir---directory-alignment)
- [BERT Models](#bert-models-from-huggingface)
- [External Aligners](#external-aligners-fast_align-and-custom-tools)
- [GPU Configuration](#gpu-configuration)
- [Python API](#python-api)
- [Complete Workflows](#complete-workflows)
- [Troubleshooting](#troubleshooting)

---

## Quick Start

### Installation

**Modern GPUs (RTX 30/40, A100, etc.):**
```bash
conda env create -f environment.yml
conda activate BhaashikPyAlign
pip install -e .
```

**Legacy GPUs (GTX 1070, 1060, 980, etc.):**
```bash
conda env create -f environment-legacy-gpu.yml
conda activate BhaashikPyAlign-legacy
pip install -e .
```

See [INSTALL.md](INSTALL.md) and [INSTALL-LEGACY-GPU.md](INSTALL-LEGACY-GPU.md) for detailed setup.

### First Test

```bash
# Verify installation
python -m bhaashik.align --help

# Verify GPU (if using CUDA)
python -c "import torch; print(f'CUDA: {torch.cuda.is_available()}')"
nvidia-smi  # Check VRAM

# Quick alignment test
python -m bhaashik.align sentence \
  --src "the cat" --tgt "le chat"
```

---

## CLI Commands

The `python -m bhaashik.align` command provides four main operations:

1. **tokenize** - Preprocess raw text files
2. **sentence** - Align a single sentence pair
3. **file** - Align parallel file pairs
4. **dir** - Align nested directory structures

### Global Options

These options apply to all commands and should come **before** the command name:

```bash
python -m bhaashik.align [GLOBAL_OPTIONS] <command> [COMMAND_OPTIONS]
```

| Option | Values | Default | Description |
|--------|--------|---------|-------------|
| `--log-level` | DEBUG, INFO, WARNING, ERROR, CRITICAL | WARNING | Logging verbosity |
| `--log-file` | path | None | Write logs to file |

**Examples:**
```bash
# Show all operations (DEBUG)
python -m bhaashik.align --log-level DEBUG sentence --src "test" --tgt "test"

# Show progress (INFO)
python -m bhaashik.align --log-level INFO file --src-file a.txt --tgt-file b.txt --output-dir out

# Log to file
python -m bhaashik.align --log-level DEBUG --log-file debug.log file ...
```

See [LOGGING_GUIDE.md](LOGGING_GUIDE.md) for logging examples and troubleshooting.

---

### tokenize - Preprocessing

Tokenizes raw text files, creating `.tok` files alongside originals.

**File Mode:**
```bash
python -m bhaashik.align tokenize \
  --src-file data/corpus.eng \
  --tgt-file data/corpus.fra \
  --src-lang eng \
  --tgt-lang fra \
  [--tokenizer {whitespace,indicnlp}] \
  [--verbose] [--dry-run]
```

**Directory Mode:**
```bash
python -m bhaashik.align tokenize \
  --src-dir data/eng \
  --tgt-dir data/fra \
  --src-lang eng \
  --tgt-lang fra \
  [--src-extension .txt] \
  [--tgt-extension .txt] \
  [--verbose] [--dry-run]
```

**Options:**

| Option | Required | Description |
|--------|----------|-------------|
| `--src-file` | * | Source file to tokenize (file mode) |
| `--tgt-file` | * | Target file to tokenize (file mode) |
| `--src-dir` | * | Source directory root (dir mode) |
| `--tgt-dir` | * | Target directory root (dir mode) |
| `--src-lang` | Yes | Source language code (e.g., eng, fra, hin) |
| `--tgt-lang` | Yes | Target language code |
| `--tokenizer` | No | Tokenization strategy (default: whitespace) |
| `--src-extension` | No | Additional source file extension (e.g., .txt) |
| `--tgt-extension` | No | Additional target file extension |
| `--verbose` | No | Print progress messages |
| `--dry-run` | No | Show what would be done without writing |

**Output:**
- Creates `.tok` files: `corpus.eng` → `corpus.eng.tok`
- Or with extension: `corpus.eng.txt` → `corpus.eng.tok.txt`

**Examples:**
```bash
# Tokenize English-French files
python -m bhaashik.align tokenize \
  --src-file data/bible.eng --tgt-file data/bible.fra \
  --src-lang eng --tgt-lang fra \
  --verbose

# Tokenize directory with Indic tokenizer
python -m bhaashik.align tokenize \
  --src-dir data/eng --tgt-dir data/hin \
  --src-lang eng --tgt-lang hin \
  --tokenizer indicnlp \
  --verbose
```

---

### sentence - Single Pair Alignment

Aligns one source-target sentence pair and prints results.

```bash
python -m bhaashik.align sentence \
  --src "the cat sat on the mat" \
  --tgt "le chat était sur le tapis" \
  [--aligner {awesome,fast}] \
  [--awesome-model MODEL_NAME] \
  [--device {cuda,cpu}] \
  [--align-layer N] \
  [--extraction {softmax,entmax15}] \
  [--softmax-threshold FLOAT] \
  [--cache-dir PATH] \
  [--fast-align-bin PATH] \
  [--fast-align-args "ARGS"]
```

**Alignment Backend Options:**

| Option | Default | Description |
|--------|---------|-------------|
| `--aligner` | awesome | Alignment backend: awesome (neural) or fast (statistical) |

**awesome-align Options (Neural, Default):**

| Option | Default | Description |
|--------|---------|-------------|
| `--awesome-model` | bert-base-multilingual-cased | HuggingFace BERT model name |
| `--device` | cuda | Device: cuda (GPU) or cpu (CPU) |
| `--align-layer` | 8 | BERT layer to extract alignments from |
| `--extraction` | softmax | Extraction method: softmax or entmax15 |
| `--softmax-threshold` | 0.001 | Alignment confidence threshold |
| `--cache-dir` | None | Directory for downloaded models |

**Alignment Scoring Options:**

| Option | Default | Description |
|--------|---------|-------------|
| `--compute-scores` | enabled | Compute sentence-level alignment scores (GIZA++ style) |
| `--no-compute-scores` | - | Disable alignment score computation |
| `--scoring-method` | normalized_product | Scoring method: normalized_product, geometric_mean, average, log_prob |

See [ALIGNMENT_SCORING.md](ALIGNMENT_SCORING.md) for details on alignment scoring methods.

**fast_align Options (Statistical):**

| Option | Default | Description |
|--------|---------|-------------|
| `--fast-align-bin` | fast_align | Path to fast_align executable |
| `--fast-align-args` | "-v -d -o" | Additional fast_align flags (recommended) |

**Examples:**
```bash
# Default (awesome-align with mBERT)
python -m bhaashik.align sentence \
  --src "the cat" --tgt "le chat"

# Use XLM-RoBERTa (higher quality)
python -m bhaashik.align sentence \
  --src "the cat" --tgt "le chat" \
  --awesome-model xlm-roberta-base

# Use DistilBERT (lower memory for old GPUs)
python -m bhaashik.align sentence \
  --src "the cat" --tgt "le chat" \
  --awesome-model distilbert-base-multilingual-cased

# Use fast_align (statistical)
python -m bhaashik.align sentence \
  --src "the cat" --tgt "le chat" \
  --aligner fast \
  --fast-align-bin /path/to/fast_align

# CPU mode (no GPU)
python -m bhaashik.align sentence \
  --src "the cat" --tgt "le chat" \
  --device cpu

# Debug with logging
python -m bhaashik.align --log-level DEBUG sentence \
  --src "the cat" --tgt "le chat"

# Use geometric mean scoring
python -m bhaashik.align --log-level INFO sentence \
  --src "the cat sat" --tgt "le chat assis" \
  --scoring-method geometric_mean

# Disable alignment scoring (for speed)
python -m bhaashik.align sentence \
  --src "the cat" --tgt "le chat" \
  --no-compute-scores
```

**Output:**
Prints three alignments:
- Forward (source → target)
- Backward (target → source)
- Symmetrized (GDFA combination)

---

### file - File Pair Alignment

Aligns two parallel files (one sentence per line, parallel by line number).

```bash
python -m bhaashik.align file \
  --src-file corpus.eng.tok \
  --tgt-file corpus.fra.tok \
  --output-dir output \
  [--basename corpus] \
  [--strict] [--verbose] \
  [ALIGNER_OPTIONS...]
```

**Options:**

| Option | Required | Description |
|--------|----------|-------------|
| `--src-file` | Yes | Source file path (tokenized) |
| `--tgt-file` | Yes | Target file path (tokenized) |
| `--output-dir` | Yes | Output directory for alignment files |
| `--basename` | No | Base name for output files (default: source file stem) |
| `--strict` | No | Raise error on line count mismatch (default: True) |
| `--verbose` | No | Print progress messages |

Plus all aligner options from `sentence` command.

**Output Files:**
Creates three GIZA++ A3.final files in output directory:
- `basename.src-tgt.A3.final` - Forward alignments (source → target)
- `basename.tgt-src.A3.final` - Backward alignments (target → source)
- `basename.sym.A3.final` - Symmetrized alignments (GDFA)

**Examples:**
```bash
# Basic file alignment with progress logging
python -m bhaashik.align --log-level INFO file \
  --src-file data/bible.eng.tok \
  --tgt-file data/bible.fra.tok \
  --output-dir output

# Use DistilBERT for old GPU (GTX 1070)
python -m bhaashik.align --log-level INFO --log-file align.log file \
  --src-file data/corpus.eng.tok \
  --tgt-file data/corpus.fra.tok \
  --output-dir output \
  --awesome-model distilbert-base-multilingual-cased \
  --device cuda

# Use fast_align (faster for large corpora)
python -m bhaashik.align file \
  --src-file data/corpus.eng.tok \
  --tgt-file data/corpus.fra.tok \
  --output-dir output \
  --aligner fast \
  --fast-align-bin /path/to/fast_align

# Monitor progress
tail -f align.log | grep "Progress:"
```

---

### dir - Directory Alignment

Traverses parallel directory structures, aligning all matching file pairs.

```bash
python -m bhaashik.align dir \
  --src-dir data/eng \
  --tgt-dir data/fra \
  --output-root output \
  --src-lang eng \
  --tgt-lang fra \
  [--src-extension .txt] \
  [--tgt-extension .txt] \
  [--strict] [--verbose] [--dry-run] \
  [ALIGNER_OPTIONS...]
```

**Options:**

| Option | Required | Description |
|--------|----------|-------------|
| `--src-dir` | Yes | Source directory root |
| `--tgt-dir` | Yes | Target directory root |
| `--output-root` | Yes | Output directory root (mirrored structure) |
| `--src-lang` | Yes | Source language code (for file matching) |
| `--tgt-lang` | Yes | Target language code |
| `--src-extension` | No | Additional source file extension (e.g., .txt) |
| `--tgt-extension` | No | Additional target file extension |
| `--strict` | No | Raise error on line count mismatch (default: True) |
| `--verbose` | No | Print progress messages |
| `--dry-run` | No | Show what would be done without writing |

**File Matching:**
Finds parallel files by matching basenames and language codes:
- `data/eng/chapter1.eng` + `data/fra/chapter1.fra`
- `data/eng/chapter1.eng.txt` + `data/fra/chapter1.fra.txt` (with `--src-extension .txt`)

**Output Structure:**
Mirrors input directory structure:
```
output/
  chapter1.eng-fra.A3.final  (forward)
  chapter1.fra-eng.A3.final  (backward)
  chapter1.sym.A3.final      (symmetrized)
  subdir/
    chapter2.eng-fra.A3.final
    ...
```

**Examples:**
```bash
# Basic directory alignment
python -m bhaashik.align dir \
  --src-dir data/eng --tgt-dir data/fra \
  --output-root output \
  --src-lang eng --tgt-lang fra \
  --verbose

# With file extensions
python -m bhaashik.align dir \
  --src-dir data/eng --tgt-dir data/fra \
  --output-root output \
  --src-lang eng --tgt-lang fra \
  --src-extension .txt --tgt-extension .txt \
  --verbose

# Preview without writing
python -m bhaashik.align dir \
  --src-dir data/eng --tgt-dir data/fra \
  --output-root output \
  --src-lang eng --tgt-lang fra \
  --dry-run --verbose
```

---

## BERT Models from HuggingFace

BhaashikPyAlign can use **ANY BERT-based model** from HuggingFace Hub with the `--awesome-model` flag.

### Recommended Models

#### 1. Multilingual (100+ languages)

**Default: mBERT**
```bash
--awesome-model bert-base-multilingual-cased  # 700MB, 2-3GB VRAM
```
- Languages: 104 languages including Indic
- Best for: General multilingual alignment

**Higher Quality: XLM-RoBERTa**
```bash
--awesome-model xlm-roberta-base  # 900MB, 3-4GB VRAM
```
- Languages: 100 languages
- Best for: Better quality than mBERT

**Lower Memory: DistilBERT** ⭐ **Recommended for GTX 1070**
```bash
--awesome-model distilbert-base-multilingual-cased  # 540MB, 1.5-2GB VRAM
```
- Languages: 104 languages
- Best for: Limited VRAM (6GB or less)

#### 2. English Only

```bash
--awesome-model bert-base-uncased              # 440MB, 2GB VRAM
--awesome-model bert-large-uncased             # 1.3GB, 5-6GB VRAM
--awesome-model distilbert-base-uncased        # 270MB, 1GB VRAM
```

#### 3. Language-Specific

```bash
--awesome-model camembert-base                 # French
--awesome-model dbmdz/bert-base-german-cased   # German
--awesome-model ckiplab/bert-base-chinese      # Chinese
--awesome-model ai4bharat/indic-bert           # Indic languages
```

#### 4. Domain-Specific

```bash
--awesome-model allenai/scibert_scivocab_uncased  # Scientific
--awesome-model dmis-lab/biobert-v1.1             # Biomedical
--awesome-model ProsusAI/finbert                  # Financial
```

### Model Selection Guide

**GPU VRAM Available:**
- **< 4GB**: Use `distilbert-base-multilingual-cased` or CPU mode
- **4-6GB**: Use `bert-base-multilingual-cased` (default)
- **6-8GB**: Use `xlm-roberta-base` for better quality
- **8GB+**: Use `bert-large-*` models

**By Language:**
- **Multilingual**: `bert-base-multilingual-cased`, `xlm-roberta-base`
- **English**: `bert-base-uncased`, `distilbert-base-uncased`
- **Indic**: `ai4bharat/indic-bert`
- **French**: `camembert-base`
- **German**: `dbmdz/bert-base-german-cased`
- **Chinese**: `ckiplab/bert-base-chinese`

**Finding More Models:**
Browse HuggingFace Hub: https://huggingface.co/models
- Filter by: "bert", "roberta", "xlm", "distilbert"
- Check model card for languages, size, downloads

### Examples

```bash
# Using XLM-RoBERTa (higher quality)
python -m bhaashik.align sentence \
  --src "the cat" --tgt "le chat" \
  --awesome-model xlm-roberta-base \
  --device cuda

# Using DistilBERT (lower memory)
python -m bhaashik.align file \
  --src-file corpus.eng.tok --tgt-file corpus.hin.tok \
  --output-dir output \
  --awesome-model distilbert-base-multilingual-cased \
  --device cuda

# Using Indic-BERT for Hindi-English
python -m bhaashik.align file \
  --src-file corpus.eng.tok --tgt-file corpus.hin.tok \
  --output-dir output \
  --awesome-model ai4bharat/indic-bert \
  --device cuda

# Cache models locally
python -m bhaashik.align sentence \
  --src "test" --tgt "test" \
  --awesome-model bert-base-multilingual-cased \
  --cache-dir ./models
```

---

## External Aligners (fast_align and Custom Tools)

BhaashikPyAlign supports external alignment tools via `--aligner fast`. This works with **ANY command-line tool** that follows the interface.

### Interface Requirements

1. Accepts input file via `-i` flag: `aligner -i input.txt`
2. Input format: `source ||| target` (one pair per line)
3. Output format: space-separated alignment pairs (e.g., `0-0 1-1 2-3`)

### fast_align (C++, Statistical)

**Installation:**
```bash
git clone https://github.com/clab/fast_align
cd fast_align
mkdir build && cd build
cmake .. && make
# Binary is at: build/fast_align
```

**Usage:**
```bash
# Single sentence
python -m bhaashik.align sentence \
  --src "the cat" --tgt "le chat" \
  --aligner fast \
  --fast-align-bin /path/to/fast_align/build/fast_align

# File alignment
python -m bhaashik.align file \
  --src-file corpus.eng.tok --tgt-file corpus.fra.tok \
  --output-dir output \
  --aligner fast \
  --fast-align-bin /path/to/fast_align/build/fast_align \
  --fast-align-args "-v -d -o"  # Recommended flags (default)

# Debug fast_align execution
python -m bhaashik.align --log-level DEBUG --log-file fast.log sentence \
  --src "the cat" --tgt "le chat" \
  --aligner fast
```

### Custom Alignment Tools

Create a wrapper script that follows the interface:

```python
#!/usr/bin/env python3
# my_aligner.py
import sys, argparse

parser = argparse.ArgumentParser()
parser.add_argument('-i', required=True, help='Input file')
args = parser.parse_args()

with open(args.i, 'r', encoding='utf-8') as f:
    for line in f:
        src, tgt = line.split('|||')
        src, tgt = src.strip(), tgt.strip()

        # Your alignment logic here
        alignments = your_aligner_function(src, tgt)

        # Output: "0-0 1-2 2-3" format
        print(' '.join(f"{s}-{t}" for s, t in alignments))
```

Make it executable and use it:
```bash
chmod +x my_aligner.py

python -m bhaashik.align sentence \
  --src "the cat" --tgt "le chat" \
  --aligner fast \
  --fast-align-bin ./my_aligner.py
```

This allows integration with aligners in **any programming language**:
- **eflomal** (Python/C++)
- **SimAlign** (Python)
- **Giza++** (C++)
- Your custom alignment tool

---

## GPU Configuration

### Modern GPUs (RTX 30/40, A100, etc.)

```bash
# Install with modern environment
conda env create -f environment.yml
conda activate BhaashikPyAlign
pip install -e .

# Verify CUDA
python -c "import torch; print(f'CUDA: {torch.cuda.is_available()}')"

# Use default settings
python -m bhaashik.align sentence --src "test" --tgt "test" --device cuda
```

### Legacy GPUs (GTX 1070, 1060, 980, etc.)

```bash
# Install with legacy environment
conda env create -f environment-legacy-gpu.yml
conda activate BhaashikPyAlign-legacy
pip install -e .

# Verify CUDA
python -c "import torch; print(f'CUDA: {torch.cuda.is_available()}')"
nvidia-smi  # Check VRAM usage

# Use smaller model for limited VRAM
python -m bhaashik.align sentence \
  --src "test" --tgt "test" \
  --awesome-model distilbert-base-multilingual-cased \
  --device cuda
```

See [INSTALL-LEGACY-GPU.md](INSTALL-LEGACY-GPU.md) for complete legacy GPU guide.

### Memory Optimization

**VRAM Usage by Model (on GTX 1070):**
- `distilbert-base-multilingual-cased`: ~1.5-2GB ⭐ **Recommended**
- `bert-base-multilingual-cased`: ~2-3GB (default)
- `xlm-roberta-base`: ~3-4GB
- `bert-large-*`: ~5-6GB (tight fit)

**If you get Out of Memory errors:**

1. Use smaller model:
   ```bash
   --awesome-model distilbert-base-multilingual-cased
   ```

2. Use CPU mode:
   ```bash
   --device cpu
   ```

3. Close other GPU applications:
   ```bash
   nvidia-smi  # Find GPU processes
   kill <pid>  # Kill unnecessary processes
   ```

4. Use fast_align for large corpora:
   ```bash
   --aligner fast --fast-align-bin /path/to/fast_align
   ```

5. Monitor VRAM during alignment:
   ```bash
   watch -n 1 nvidia-smi
   ```

---

## Python API

### Basic Alignment

```python
from bhaashik_py_align import WordAligner, WordAlignmentModel

# Initialize aligner (default: awesome-align with mBERT)
aligner = WordAligner(model=WordAlignmentModel.AWESOME_ALIGN)

# Align sentence pair (returns forward, backward, symmetrized)
fwd, bwd, sym = aligner.align_bidirectional("the cat", "le chat")

print("=== Symmetrized (GDFA) ===")
print(sym)
```

### Using Different Models

```python
from bhaashik_py_align import WordAligner, WordAlignmentModel

# Use XLM-RoBERTa
aligner = WordAligner(
    model=WordAlignmentModel.AWESOME_ALIGN,
    awesome_model="xlm-roberta-base",
    device="cuda"
)

# Use DistilBERT (lower memory)
aligner = WordAligner(
    model=WordAlignmentModel.AWESOME_ALIGN,
    awesome_model="distilbert-base-multilingual-cased",
    device="cuda"
)

# Use CPU mode
aligner = WordAligner(
    model=WordAlignmentModel.AWESOME_ALIGN,
    device="cpu"
)
```

### Using fast_align

```python
from bhaashik_py_align import WordAligner, WordAlignmentModel

aligner = WordAligner(
    model=WordAlignmentModel.FAST_ALIGN,
    fast_align_bin="/path/to/fast_align/build/fast_align"
)

fwd, bwd, sym = aligner.align_bidirectional("the cat", "le chat")
print(sym)
```

### File Alignment

```python
from pathlib import Path
from bhaashik_py_align import WordAligner, FileWordAligner

# Initialize aligner
aligner = WordAligner()
file_aligner = FileWordAligner(aligner)

# Align file pair
fwd_file, bwd_file, sym_file = file_aligner.align_file_pair(
    src_file=Path("data/corpus.eng.tok"),
    tgt_file=Path("data/corpus.fra.tok"),
    output_dir=Path("output"),
    verbose=True
)

print(f"Created: {fwd_file}, {bwd_file}, {sym_file}")
```

### Directory Alignment

```python
from pathlib import Path
from bhaashik_py_align import WordAligner, DirectoryWordAligner

aligner = WordAligner()
dir_aligner = DirectoryWordAligner(aligner)

processed, skipped = dir_aligner.align_directories(
    src_dir=Path("data/eng"),
    tgt_dir=Path("data/fra"),
    output_root=Path("output"),
    src_lang="eng",
    tgt_lang="fra",
    verbose=True
)

print(f"Processed {processed} file pairs, skipped {skipped}")
```

### Custom Tokenizer

```python
from bhaashik_py_align import WordAligner, Tokenizer, TokenizerChoice

# Use custom tokenizer
def my_tokenizer(text, lang_code=None):
    # Your tokenization logic
    return text.split("_")

tokenizer = Tokenizer(custom_tokenizer=my_tokenizer)
aligner = WordAligner(tokenizer=tokenizer)

pair = aligner.align_sentences("a_b_c", "x_y_z")
```

---

## Complete Workflows

### Workflow 1: English-French File Alignment

```bash
# Step 1: Activate environment
conda activate BhaashikPyAlign

# Step 2: Tokenize raw files
python -m bhaashik.align tokenize \
  --src-file data/bible.eng --tgt-file data/bible.fra \
  --src-lang eng --tgt-lang fra \
  --verbose

# Step 3: Align with logging
python -m bhaashik.align --log-level INFO --log-file align.log file \
  --src-file data/bible.eng.tok \
  --tgt-file data/bible.fra.tok \
  --output-dir output

# Step 4: Monitor progress
tail -f align.log | grep "Progress:"

# Step 5: Check output
ls -lh output/
head -20 output/bible.sym.A3.final
```

### Workflow 2: Legacy GPU with DistilBERT

```bash
# Step 1: Activate legacy environment
conda activate BhaashikPyAlign-legacy

# Step 2: Verify GPU
nvidia-smi
python -c "import torch; print(torch.cuda.is_available())"

# Step 3: Align with smaller model
python -m bhaashik.align --log-level INFO --log-file align.log file \
  --src-file data/corpus.eng.tok \
  --tgt-file data/corpus.fra.tok \
  --output-dir output \
  --awesome-model distilbert-base-multilingual-cased \
  --device cuda

# Step 4: Monitor VRAM
watch -n 1 nvidia-smi
```

### Workflow 3: Indic Languages with Indic-BERT

```bash
# Step 1: Tokenize with IndicNLP
python -m bhaashik.align tokenize \
  --src-file data/corpus.eng --tgt-file data/corpus.hin \
  --src-lang eng --tgt-lang hin \
  --tokenizer indicnlp \
  --verbose

# Step 2: Align with Indic-BERT
python -m bhaashik.align --log-level INFO file \
  --src-file data/corpus.eng.tok \
  --tgt-file data/corpus.hin.tok \
  --output-dir output \
  --awesome-model ai4bharat/indic-bert \
  --device cuda
```

### Workflow 4: Large Corpus with fast_align

```bash
# Step 1: Tokenize
python -m bhaashik.align tokenize \
  --src-file data/large.eng --tgt-file data/large.fra \
  --src-lang eng --tgt-lang fra

# Step 2: Align with fast_align (faster, less memory)
python -m bhaashik.align --log-level INFO file \
  --src-file data/large.eng.tok \
  --tgt-file data/large.fra.tok \
  --output-dir output \
  --aligner fast \
  --fast-align-bin /path/to/fast_align
```

### Workflow 5: Directory Structure Alignment

```bash
# Directory structure:
# data/eng/bible/genesis.eng.txt
# data/eng/bible/exodus.eng.txt
# data/fra/bible/genesis.fra.txt
# data/fra/bible/exodus.fra.txt

python -m bhaashik.align dir \
  --src-dir data/eng --tgt-dir data/fra \
  --output-root output \
  --src-lang eng --tgt-lang fra \
  --src-extension .txt --tgt-extension .txt \
  --verbose

# Output:
# output/bible/genesis.eng-fra.A3.final
# output/bible/genesis.fra-eng.A3.final
# output/bible/genesis.sym.A3.final
# output/bible/exodus.eng-fra.A3.final
# ...
```

---

## Troubleshooting

### CUDA Out of Memory

**Error:** `RuntimeError: CUDA out of memory`

**Solutions:**
1. Use smaller model:
   ```bash
   --awesome-model distilbert-base-multilingual-cased
   ```

2. Use CPU mode:
   ```bash
   --device cpu
   ```

3. Close other GPU processes:
   ```bash
   nvidia-smi  # Find GPU processes
   kill <pid>
   ```

### fast_align Binary Not Found

**Error:** `RuntimeError: fast_align binary not found`

**Solutions:**
1. Provide full path:
   ```bash
   --fast-align-bin /full/path/to/fast_align/build/fast_align
   ```

2. Install fast_align:
   ```bash
   git clone https://github.com/clab/fast_align
   cd fast_align && mkdir build && cd build
   cmake .. && make
   ```

### Model Download Fails

**Error:** Connection errors when downloading models

**Solutions:**
1. Check internet connection

2. Download manually:
   ```bash
   python -c "from transformers import AutoModel; AutoModel.from_pretrained('bert-base-multilingual-cased', cache_dir='./models')"
   ```

3. Use cache directory:
   ```bash
   --cache-dir ./models
   ```

### Line Count Mismatch

**Error:** `ValueError: Line count mismatch`

**Solutions:**
1. Check files have same number of lines:
   ```bash
   wc -l corpus.eng.tok corpus.fra.tok
   ```

2. Fix parallel corpus

3. Use `--strict False` (not recommended)

### Slow Performance

**Solutions:**
1. Use fast_align for large corpora:
   ```bash
   --aligner fast
   ```

2. Use smaller model:
   ```bash
   --awesome-model distilbert-base-multilingual-cased
   ```

3. Check GPU utilization:
   ```bash
   nvidia-smi
   ```

4. Use progress logging:
   ```bash
   --log-level INFO
   ```

---

## Getting More Help

### Documentation
- [LOGGING_GUIDE.md](LOGGING_GUIDE.md) - Logging examples and debugging
- [INSTALL-LEGACY-GPU.md](INSTALL-LEGACY-GPU.md) - Legacy GPU setup guide
- [environment-legacy-gpu.yml](environment-legacy-gpu.yml) - Complete CLI reference embedded in comments

### CLI Help
```bash
python -m bhaashik.align --help
python -m bhaashik.align tokenize --help
python -m bhaashik.align sentence --help
python -m bhaashik.align file --help
python -m bhaashik.align dir --help
```

### Examples
- [examples/](examples/) - Python example scripts
- [notebooks/](notebooks/) - Jupyter tutorial notebooks
