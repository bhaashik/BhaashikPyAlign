> **Legacy reference** — Import paths in this document reflect the retired
> `bhaashik_py_align` package. The canonical path is `bhaashik.align`. The old
> compatibility shims are no longer shipped; these examples are retained for
> historical context only.

# Logging Guide for BhaashikPyAlign

This guide explains how to use the logging features to debug and monitor alignment operations.

## Quick Start

### Basic Usage

```bash
# Default: WARNING level (only errors and warnings to stderr)
python -m bhaashik.align sentence --src "the cat" --tgt "le chat"

# INFO level: Show progress information
python -m bhaashik.align --log-level INFO file \
  --src-file data/corpus.eng.tok \
  --tgt-file data/corpus.fra.tok \
  --output-dir output

# DEBUG level: Show detailed debugging information
python -m bhaashik.align --log-level DEBUG sentence \
  --src "the cat" --tgt "le chat"
```

### Logging to File

```bash
# Log to file (append mode)
python -m bhaashik.align --log-level DEBUG --log-file alignment.log sentence \
  --src "the cat" --tgt "le chat"

# View the log file
tail -f alignment.log  # Follow in real-time
cat alignment.log      # View entire log
```

## Log Levels

### DEBUG
**Most Verbose** - Shows everything including internal operations

What you'll see:
- Initialization details (model loading, configuration)
- Each sentence pair being aligned
- Token-level alignment operations
- GDFA symmetrization steps
- File I/O operations
- Progress updates every 100 pairs

Use when:
- Troubleshooting alignment issues
- Understanding what the aligner is doing
- Debugging errors

Example:
```bash
python -m bhaashik.align --log-level DEBUG --log-file debug.log file \
  --src-file data/test.eng.tok \
  --tgt-file data/test.fra.tok \
  --output-dir output
```

Example output:
```
2026-01-10 20:31:05 - bhaashik_py_align.align.word.word_aligner - INFO - Initializing WordAligner with backend: awesome
2026-01-10 20:31:05 - bhaashik_py_align.align.word.word_aligner - DEBUG - awesome-align config: model=bert-base-multilingual-cased, layer=8, extraction=softmax, threshold=0.001, device=None
2026-01-10 20:31:11 - bhaashik_py_align.align.word.word_aligner - INFO - awesome-align initialized successfully
2026-01-10 20:31:11 - bhaashik_py_align.align.word.file_word_aligner - INFO - Aligning file pair: test.eng.tok + test.fra.tok
2026-01-10 20:31:11 - bhaashik_py_align.align.word.file_word_aligner - DEBUG - Source file: data/test.eng.tok
2026-01-10 20:31:11 - bhaashik_py_align.align.word.file_word_aligner - DEBUG - Target file: data/test.fra.tok
2026-01-10 20:31:11 - bhaashik_py_align.align.word.file_word_aligner - INFO - Read 150 source lines and 150 target lines
```

### INFO
**Recommended for Production** - Shows progress and important events

What you'll see:
- Initialization status
- File pair being processed
- Line counts
- Progress updates (every 100 pairs)
- Completion status
- Error summary

Use when:
- Running batch alignments
- Monitoring progress
- Verifying operations completed successfully

Example:
```bash
python -m bhaashik.align --log-level INFO --log-file progress.log dir \
  --src-dir data/eng \
  --tgt-dir data/fra \
  --output-root output \
  --src-lang eng \
  --tgt-lang fra
```

Example output:
```
INFO: BhaashikPyAlign CLI started: command=file
INFO: Initializing WordAligner with backend: awesome
INFO: awesome-align initialized successfully
INFO: Aligning file pair: corpus.eng.tok + corpus.fra.tok
INFO: Read 1000 source lines and 1000 target lines
INFO: Aligning 1000 sentence pairs
INFO: Progress: 100/1000 pairs aligned
INFO: Progress: 200/1000 pairs aligned
...
INFO: All 1000 sentence pairs aligned successfully
INFO: Alignment files written successfully
```

### WARNING
**Default Level** - Shows only warnings and errors

What you'll see:
- Line count mismatches
- Missing files
- Configuration issues

Use when:
- Normal operations
- You only want to see problems

### ERROR
**Errors Only** - Shows only errors

What you'll see:
- File not found errors
- Alignment failures
- Configuration errors
- Model loading failures

Use when:
- You only want to see actual failures

### CRITICAL
**Critical Failures Only** - Shows only critical errors that prevent execution

## Common Scenarios

### Scenario 1: Directory Alignment Not Finding Files

```bash
# Use DEBUG to see what files are being searched
python -m bhaashik.align --log-level DEBUG --log-file search.log dir \
  --src-dir data/eng \
  --tgt-dir data/fra \
  --output-root output \
  --src-lang eng \
  --tgt-lang fra \
  --verbose

# Check log for:
# - What pattern is being searched
# - Which files are found
# - Why files might be skipped
grep "Searching for parallel files" search.log
grep "Found .* parallel file pairs" search.log
```

### Scenario 2: Alignment Failing on Specific Sentences

```bash
# Use DEBUG to see which sentence pair fails
python -m bhaashik.align --log-level DEBUG --log-file failure.log file \
  --src-file data/corpus.eng.tok \
  --tgt-file data/corpus.fra.tok \
  --output-dir output

# Check log for error
grep "ERROR" failure.log
grep "Failed to align" failure.log
```

### Scenario 3: Slow Performance Investigation

```bash
# Use INFO to see progress
python -m bhaashik.align --log-level INFO --log-file perf.log file \
  --src-file data/large.eng.tok \
  --tgt-file data/large.fra.tok \
  --output-dir output

# Monitor progress in real-time
tail -f perf.log | grep "Progress:"
```

### Scenario 4: Model Loading Issues

```bash
# Use DEBUG to see model initialization
python -m bhaashik.align --log-level DEBUG --log-file model.log sentence \
  --src "test" --tgt "test" \
  --aligner awesome \
  --device cuda

# Check for model loading details
grep "awesome-align config" model.log
grep "initialized successfully" model.log
```

### Scenario 5: fast_align Debugging

```bash
# Use DEBUG to see fast_align command and I/O
python -m bhaashik.align --log-level DEBUG --log-file fast_align.log sentence \
  --src "the cat" --tgt "le chat" \
  --aligner fast \
  --fast-align-bin /path/to/fast_align

# Check what command was executed
grep "Running fast_align command" fast_align.log
grep "Input:" fast_align.log
grep "fast_align output:" fast_align.log
```

Example output:
```
DEBUG: fast_align config: binary=/usr/local/bin/fast_align, args=None
DEBUG: Using default fast_align flags: -v -d -o
DEBUG: Running fast_align command: /usr/local/bin/fast_align -i /tmp/tmp3y24gy7i.txt -v -d -o
DEBUG: Input: the cat ||| le chat
DEBUG: fast_align output: 0-0 1-1
```

## Log File Best Practices

### 1. Use Separate Log Files for Different Runs

```bash
# Include date/time in filename
DATE=$(date +%Y%m%d_%H%M%S)
python -m bhaashik.align --log-level INFO --log-file "alignment_${DATE}.log" ...
```

### 2. Rotate Large Log Files

```bash
# Check log file size
ls -lh alignment.log

# Start fresh if too large
rm alignment.log
python -m bhaashik.align --log-level INFO --log-file alignment.log ...
```

### 3. Filter Logs for Specific Information

```bash
# Show only errors
grep "ERROR" alignment.log

# Show progress updates
grep "Progress:" alignment.log

# Show file operations
grep "file_word_aligner" alignment.log
```

### 4. Combined Console and File Logging

```bash
# Logs go to file (DEBUG level)
# Warnings/errors also go to stderr
python -m bhaashik.align --log-level DEBUG --log-file debug.log file \
  --src-file data/corpus.eng.tok \
  --tgt-file data/corpus.fra.tok \
  --output-dir output \
  --verbose 2>&1 | tee console.log
```

## Troubleshooting with Logs

### Error: "Source file not found"

Log will show:
```
ERROR: Source file not found: data/corpus.eng.tok
```

Solution: Check file path and spelling

### Error: "Line count mismatch"

Log will show:
```
WARNING: Line count mismatch: corpus.eng.tok has 100 lines, corpus.fra.tok has 95 lines
```

Solution: Check parallel corpus integrity, or use `--allow-length-mismatch`

### Error: "Failed to initialize awesome-align"

Log will show:
```
ERROR: Failed to initialize awesome-align: [model loading error]
```

Solution: Check internet connection, disk space, PyTorch installation

### Error: "No parallel files found"

Log will show:
```
WARNING: No parallel files found in data/eng and data/fra
```

Solution: Check:
- File naming (correct language codes?)
- Extensions (use --src-extension if needed)
- Directory structure (mirrored?)

## Log Output Examples

### Successful File Alignment (INFO level)

```
INFO: BhaashikPyAlign CLI started: command=file
INFO: Initializing WordAligner with backend: awesome
INFO: awesome-align initialized successfully
INFO: Aligning file pair: corpus.eng.tok + corpus.fra.tok
INFO: Read 500 source lines and 500 target lines
INFO: Aligning 500 sentence pairs
INFO: Progress: 100/500 pairs aligned
INFO: Progress: 200/500 pairs aligned
INFO: Progress: 300/500 pairs aligned
INFO: Progress: 400/500 pairs aligned
INFO: Progress: 500/500 pairs aligned
INFO: All 500 sentence pairs aligned successfully
INFO: Alignment files written successfully
```

### Successful Directory Alignment (INFO level)

```
INFO: BhaashikPyAlign CLI started: command=dir
INFO: Initializing WordAligner with backend: fast
INFO: fast_align initialized successfully (binary: /usr/local/bin/fast_align)
INFO: Aligning directories: data/eng + data/fra -> output
INFO: Searching for parallel files
INFO: Found 15 parallel file pairs
INFO: Aligning file pair: chapter1.eng + chapter1.fra
INFO: Read 50 source lines and 50 target lines
INFO: Aligning 50 sentence pairs
INFO: All 50 sentence pairs aligned successfully
INFO: Alignment files written successfully
[... repeated for each file pair ...]
```

## Integration with Python API

```python
import logging
from pathlib import Path
from bhaashik_py_align import WordAligner, FileWordAligner

# Configure logging programmatically
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('my_alignment.log'),
        logging.StreamHandler()  # Also print to console
    ]
)

# Now all operations will be logged
aligner = WordAligner()
file_aligner = FileWordAligner(aligner)

fwd, bwd, sym = file_aligner.align_file_pair(
    Path("corpus.eng.tok"),
    Path("corpus.fra.tok"),
    Path("output")
)
```

## Summary

- Use `--log-level` to control verbosity
- Use `--log-file` to save logs for later analysis
- DEBUG: Detailed troubleshooting
- INFO: Progress monitoring (recommended)
- WARNING: Default, problems only
- Always check logs when something goes wrong!
