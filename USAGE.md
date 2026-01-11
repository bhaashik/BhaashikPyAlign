# BhaashikPyAlign Usage

Quick reference for running alignments via CLI and Python API.

## CLI (`bhaashik-align`)

Sentence mode:
```bash
bhaashik-align sentence \
  --src "the cat sat" \
  --tgt "le chat assis"
```

File mode (one sentence per line):
```bash
bhaashik-align file \
  --src-file data/src.txt \
  --tgt-file data/tgt.txt \
  --output-dir out/alignments \
  --aligner fast \
  --fast-align-bin /path/to/fast_align
```

Directory mode (mirrors structure, writes forward/backward/sym):
```bash
bhaashik-align dir \
  --src-dir data/eng \
  --tgt-dir data/fra \
  --output-root out \
  --src-lang eng \
  --tgt-lang fra \
  --allow-length-mismatch \
  --verbose
```

Tokenizer controls (whitespace default; IndicNLP needs `pip install indic-nlp-library`):
```bash
bhaashik-align sentence \
  --src "मैं घर जाता हूं" \
  --tgt "हम घर जाईं" \
  --tokenizer indicnlp \
  --src-lang-code hi \
  --tgt-lang-code bho
```

Common flags:
- `--aligner awesome|fast` (default awesome)
- `--awesome-model` (HF model name/path), `--device`, `--align-layer`, `--extraction`, `--softmax-threshold`
- `--fast-align-bin`, `--fast-align-args`
- `--tokenizer whitespace|indicnlp`, `--src-lang-code`, `--tgt-lang-code`

## Python API

Align a single pair:
```python
from bhaashik_py_align import WordAligner, WordAlignmentModel

aligner = WordAligner(model=WordAlignmentModel.AWESOME)
fwd, bwd, sym = aligner.align_bidirectional("the cat", "le chat")
print(sym)
```

Use fast_align with a custom tokenizer:
```python
from bhaashik_py_align import WordAligner, WordAlignmentModel, WordTokenizer

custom_tok = WordTokenizer(custom_tokenizer=lambda text, lang: text.split("_"))
aligner = WordAligner(
    model=WordAlignmentModel.FAST_ALIGN,
    fast_align_bin="/path/to/fast_align",
    tokenizer=custom_tok,
)
pair = aligner.align_sentences("a_b", "x_y")
print(pair.get_aligned_targets(0))
```

File alignment:
```python
from pathlib import Path
from bhaashik_py_align import WordAligner, FileWordAligner

aligner = WordAligner()
FileWordAligner(aligner).align_file(
    Path("data/src.txt"),
    Path("data/tgt.txt"),
    Path("out/alignments"),
    verbose=True,
)
```

Environment helpers:
- `FAST_ALIGN_BIN` can point to your compiled fast_align binary.
- Awesome-align downloads models to the Hugging Face cache; set `--cache-dir` to override.
