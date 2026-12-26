> **Legacy reference** — Import paths in this document reflect the retired
> `bhaashik_py_align` package. The canonical path is `bhaashik.align`. The old
> compatibility shims are no longer shipped; these examples are retained for
> historical context only.

# BERT Model Support

## Overview

BhaashikPyAlign can use **ANY BERT-based model** from HuggingFace Hub for word alignment. However, there are two different backends with different capabilities:

1. **awesome-align** - Optimized but with hardcoded model list (limited support)
2. **TransformersAlignWrapper** - Universal support for ANY BERT model (automatic fallback)

## Automatic Model Selection

The system automatically chooses the best backend:

```python
from bhaashik_py_align import WordAligner

# If model is in awesome-align's supported list → uses AwesomeAlignWrapper
aligner = WordAligner(awesome_model="bert-base-multilingual-cased")

# If model is NOT supported → automatically uses TransformersAlignWrapper
aligner = WordAligner(awesome_model="xlm-roberta-base")  # Automatic fallback!
```

When you specify a model not in awesome-align's list, you'll see:
```
WARNING: Model 'xlm-roberta-base' is not in awesome-align's supported list.
         Using standard HuggingFace Transformers instead.
```

## awesome-align Supported Models

These models use the optimized awesome-align backend:

### English Models
- `bert-base-uncased`
- `bert-large-uncased`
- `bert-base-cased`
- `bert-large-cased`
- `bert-large-uncased-whole-word-masking`
- `bert-large-cased-whole-word-masking`
- `bert-large-uncased-whole-word-masking-finetuned-squad`
- `bert-large-cased-whole-word-masking-finetuned-squad`
- `bert-base-cased-finetuned-mrpc`

### Multilingual Models
- `bert-base-multilingual-uncased`
- `bert-base-multilingual-cased` ⭐ **Default**

### Language-Specific Models
- `bert-base-chinese`
- `bert-base-german-cased`
- `bert-base-german-dbmdz-cased`
- `bert-base-german-dbmdz-uncased`
- `bert-base-finnish-cased-v1`
- `bert-base-finnish-uncased-v1`
- `bert-base-dutch-cased`

## Universal Support (TransformersAlignWrapper)

**ALL OTHER MODELS** automatically use TransformersAlignWrapper, including:

### XLM-RoBERTa (Multilingual, Higher Quality)
```bash
--awesome-model xlm-roberta-base
--awesome-model xlm-roberta-large
```

### Indic Languages
```bash
--awesome-model ai4bharat/indic-bert          # Modern Indic BERT
--awesome-model ai4bharat/indic-bert-v2       # Newer version
--awesome-model bert-base-multilingual-cased  # Also works (awesome-align)
```

### Language-Specific (Not in awesome-align list)
```bash
--awesome-model camembert-base                    # French
--awesome-model flaubert/flaubert_base_cased      # French
--awesome-model ckiplab/bert-base-chinese         # Chinese (traditional)
--awesome-model cl-tohoku/bert-base-japanese      # Japanese
--awesome-model dbmdz/bert-base-turkish-cased     # Turkish
--awesome-model neuralmind/bert-base-portuguese-cased  # Portuguese
```

### Domain-Specific
```bash
--awesome-model allenai/scibert_scivocab_uncased      # Scientific
--awesome-model dmis-lab/biobert-v1.1                 # Biomedical
--awesome-model ProsusAI/finbert                      # Financial
--awesome-model nlpaueb/legal-bert-base-uncased       # Legal
```

### Multilingual Alternatives
```bash
--awesome-model xlm-mlm-100-1280                  # 100 languages
--awesome-model xlm-roberta-large                 # Higher quality
--awesome-model microsoft/mdeberta-v3-base        # DeBERTa multilingual
```

## Usage Examples

### CLI with Any Model

```bash
# Supported by awesome-align (optimized)
python -m bhaashik.align sentence \
  --src "the cat" --tgt "le chat" \
  --awesome-model bert-base-multilingual-cased

# NOT supported by awesome-align (automatic fallback)
python -m bhaashik.align sentence \
  --src "the cat" --tgt "le chat" \
  --awesome-model xlm-roberta-base

# Indic languages with Indic-BERT
python -m bhaashik.align sentence \
  --src "the cat" --tgt "बिल्ली" \
  --awesome-model ai4bharat/indic-bert

# Scientific text with SciBERT
python -m bhaashik.align file \
  --src-file paper.eng.tok --tgt-file paper.fra.tok \
  --output-dir output \
  --awesome-model allenai/scibert_scivocab_uncased
```

### Python API

```python
from bhaashik_py_align import WordAligner, WordAlignmentModel

# XLM-RoBERTa (automatic fallback to TransformersAlignWrapper)
aligner = WordAligner(
    model=WordAlignmentModel.AWESOME_ALIGN,
    awesome_model="xlm-roberta-base",
    device="cuda"
)

# Indic-BERT (automatic fallback)
aligner = WordAligner(
    model=WordAlignmentModel.AWESOME_ALIGN,
    awesome_model="ai4bharat/indic-bert",
    device="cuda"
)

# SciBERT (automatic fallback)
aligner = WordAligner(
    model=WordAlignmentModel.AWESOME_ALIGN,
    awesome_model="allenai/scibert_scivocab_uncased",
    device="cpu"
)

# Align sentences
fwd, bwd, sym = aligner.align_bidirectional("the cat", "le chat")
```

### Direct Use of TransformersAlignWrapper

You can also explicitly use TransformersAlignWrapper:

```python
from bhaashik_py_align import TransformersAlignWrapper

# Direct initialization
aligner = TransformersAlignWrapper(
    model_name="xlm-roberta-base",
    align_layer=8,
    threshold=0.001,
    device="cuda"
)

# Align sentences
pair = aligner.align_sentences("the cat", "le chat")
print(pair)
```

## Performance Considerations

### awesome-align (AwesomeAlignWrapper)
- **Pros**: Optimized for speed, well-tested
- **Cons**: Limited to 18 hardcoded models
- **Use**: When model is in supported list

### TransformersAlignWrapper (Automatic Fallback)
- **Pros**: Works with ANY BERT model from HuggingFace
- **Cons**: Slightly slower (uses standard transformers)
- **Use**: When model is NOT in awesome-align list

### Recommendations

1. **For production**: Use models from awesome-align's supported list when possible
2. **For research/experimentation**: Use ANY model via automatic fallback
3. **For Indic languages**: Use `ai4bharat/indic-bert` (automatic fallback)
4. **For multilingual**: Use `xlm-roberta-base` (automatic fallback) or `bert-base-multilingual-cased` (optimized)
5. **For legacy GPUs**: Use DistilBERT variants for lower memory

## Logging

Enable logging to see which backend is being used:

```bash
python -m bhaashik.align --log-level INFO sentence \
  --src "test" --tgt "test" \
  --awesome-model xlm-roberta-base
```

Output:
```
INFO: Initializing WordAligner with backend: awesome
WARNING: Model 'xlm-roberta-base' is not in awesome-align's supported list.
         Using standard HuggingFace Transformers instead.
INFO: Transformers aligner initialized successfully with model: xlm-roberta-base
```

## Finding More Models

Browse HuggingFace Hub: https://huggingface.co/models

**Search filters**:
- Model type: "Fill-Mask" or "Feature Extraction"
- Architecture: "BERT", "RoBERTa", "DeBERTa"
- Language: Your target languages
- Sort by: Downloads (most popular)

**Popular model collections**:
- `bert-base-*` - Original BERT models
- `xlm-roberta-*` - Multilingual RoBERTa
- `ai4bharat/*` - Indic language models
- `allenai/*` - Scientific/domain models
- `dbmdz/*` - European language models

## Technical Details

### awesome-align Limitation

The awesome-align library has a hardcoded list in its tokenizer:

```python
# From awesome-align source
PRETRAINED_VOCAB_FILES_MAP = {
    "vocab_file": {
        "bert-base-uncased": "...",
        "bert-base-multilingual-cased": "...",
        # ... only 18 models total
    }
}
```

This means it can ONLY load these 18 specific models.

### TransformersAlignWrapper Solution

Our TransformersAlignWrapper uses standard HuggingFace Transformers:

```python
from transformers import AutoTokenizer, AutoModel

# Works with ANY model!
tokenizer = AutoTokenizer.from_pretrained("any-model-name")
model = AutoModel.from_pretrained("any-model-name")
```

This allows using thousands of models from HuggingFace Hub.

### Alignment Algorithm

Both backends use similar alignment approaches:
1. Tokenize sentences into subwords
2. Pass through BERT to get embeddings
3. Compute attention/similarity between words
4. Apply threshold to filter alignments
5. Map subword alignments to word-level

The main difference is in optimization and specific implementation details.

## Migration from awesome-align

If you're migrating from standalone awesome-align and want to use other models:

**Before** (limited to 18 models):
```python
from awesome_align import AwesomeAlignWrapper
aligner = AwesomeAlignWrapper("xlm-roberta-base")  # ERROR!
```

**After** (works with ANY model):
```python
from bhaashik_py_align import WordAligner
aligner = WordAligner(awesome_model="xlm-roberta-base")  # Works!
```

## Summary

✅ **18 models**: Use optimized awesome-align backend (automatic)
✅ **All other models**: Use TransformersAlignWrapper (automatic fallback)
✅ **No configuration needed**: System chooses best backend automatically
✅ **Thousands of models**: Browse HuggingFace Hub and use any BERT model
✅ **Logging**: Use `--log-level INFO` to see which backend is used

**You can now use ANY BERT-based model from HuggingFace Hub!**
