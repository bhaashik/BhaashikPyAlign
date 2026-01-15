# SyntheticWrdAlignedUDTB Integration Plan

## Overview

This document outlines the plan to integrate functionality from the SyntheticWrdAlignedUDTB project into BhaashikPyAlign. The integration focuses on adding **UD annotation transfer** capabilities, which complement BhaashikPyAlign's existing word alignment features.

### Key Insight

**BhaashikPyAlign**: Creates and refines word alignments
**SyntheticWrdAlignedUDTB**: Uses word alignments to transfer UD annotations

These are **complementary workflows** that belong together in a unified alignment library.

---

## Functionality Analysis

### New Functionality from SyntheticWrdAlignedUDTB

#### 1. CoNLLU Format Support ✨

**What it provides:**
- Complete CoNLLU parser and writer
- `CoNLLUToken` dataclass (10 fields: ID, FORM, LEMMA, UPOS, XPOS, FEATS, HEAD, DEPREL, DEPS, MISC)
- `CoNLLUSentence` container with metadata support
- Handles multiword tokens, enhanced dependencies

**Why we need it:**
- Universal Dependencies (UD) standard format
- Required for treebank-based features
- Enables interoperability with UD ecosystem

**BhaashikPyAlign currently has:**
- SSF format support (via BhaashikSSFPyAPI)
- GIZA++ A3.final format (our own implementation)
- No CoNLLU support ❌

#### 2. Annotation Transfer Engine ✨

**What it provides:**
- `HeuristicTransfer` class for transferring UD annotations via word alignments
- `TransferConfig` for granular control (what to transfer, strategies)
- Four alignment strategies:
  - **Direct** (1-to-1): Straightforward transfer
  - **One-to-many** (1 source → N targets): Distribute or use first/last strategy
  - **Many-to-one** (N sources → 1 target): Select primary source (content word priority)
  - **Unaligned**: Apply defaults
- Dependency head transfer with reattachment logic
- Statistics tracking (direct transfers, one-to-many, many-to-one, unaligned)

**Why we need it:**
- Core use case: Create synthetic treebanks for low-resource languages
- Leverages high-resource language annotations (e.g., Hindi UD → Bhojpuri UD)
- Complements our alignment refinement (refine first, then transfer)

**BhaashikPyAlign currently has:**
- Alignment refinement (adds missing alignments using treebank heuristics)
- No annotation transfer ❌

#### 3. SSF to CoNLLU Conversion ✨

**What it provides:**
- `SSFToCoNLLUConverter` using BhaashikSSFPyAPI
- CPG (Computational Paninian Grammar) to UD mappings:
  - POS tag mapping (CPG → UPOS/XPOS)
  - Dependency relation mapping (CPG → UD deprel)
  - Feature mapping (CPG features → UD features)
- Chunk-aware conversion
- Automatic root detection and single-root enforcement

**Why we need it:**
- Bridges SSF (our existing format) and CoNLLU (UD standard)
- Enables using SSF treebanks as source for annotation transfer
- Useful for creating UD treebanks from CPG-annotated data

**BhaashikPyAlign currently has:**
- SSF reading via TreebankLoader
- No CoNLLU conversion ❌

#### 4. Pipeline Architecture ✨

**What it provides:**
- `AnnotationTransferPipeline` orchestrating end-to-end workflow:
  1. Load GIZA++ alignments
  2. Load source CoNLLU (high-resource language with UD annotations)
  3. Load target CoNLLU (low-resource language, plain text or partial annotations)
  4. Transfer annotations using heuristics
  5. Write output CoNLLU
  6. Report statistics
- Validation (file existence, sentence count matching)
- Progress logging and error handling
- CLI with extensive options

**Why we need it:**
- Production-ready end-to-end workflow
- Proper error handling and validation
- User-friendly CLI

**BhaashikPyAlign currently has:**
- Word alignment CLI (tokenize, sentence, file, dir)
- Alignment refinement CLI (refine)
- No annotation transfer pipeline ❌

#### 5. Parallel Corpus Processor

**What it provides:**
- `ParallelCorpusProcessor` for domain/filename-marked corpora
- Metadata extraction (domain, filename, line numbers)
- Plain parallel file generation

**Why we need it:**
- Specialized for Hindi-Bhojpuri corpus format
- Could be useful for other corpus processing tasks

**BhaashikPyAlign currently has:**
- Generic file/directory alignment
- No domain-aware corpus processing ❌

---

## Integration Architecture

### Proposed Module Structure

```
bhaashik_py_align/
├── dto/
│   └── datastr/
│       ├── alignment_*.py         # Existing alignment structures
│       └── conllu/                # NEW: CoNLLU support
│           ├── __init__.py
│           ├── conllu_token.py    # CoNLLUToken dataclass
│           ├── conllu_sentence.py # CoNLLUSentence container
│           ├── conllu_parser.py   # CoNLLU file parser
│           └── conllu_writer.py   # CoNLLU file writer
│
├── transfer/                      # NEW: Annotation transfer
│   ├── __init__.py
│   ├── transfer_config.py         # TransferConfig dataclass
│   ├── alignment_strategy.py      # AlignmentStrategy enum
│   ├── heuristic_transfer.py      # HeuristicTransfer engine
│   └── pipeline.py                # AnnotationTransferPipeline
│
├── converters/                    # NEW: Format conversion
│   ├── __init__.py
│   ├── ssf_to_conllu.py          # SSF → CoNLLU converter
│   ├── mappings/
│   │   ├── __init__.py
│   │   ├── pos_mapping.py        # CPG → UD POS mapping
│   │   ├── deprel_mapping.py     # CPG → UD deprel mapping
│   │   └── feature_mapping.py    # CPG → UD features mapping
│
├── utils/
│   ├── alignment_refiner.py      # Existing refinement
│   ├── gizapp_utils.py            # Existing GDFA
│   └── parallel_corpus_processor.py  # NEW: Domain-aware corpus processing
│
└── align/word/
    └── cli.py                     # Extended CLI with 'transfer' command
```

### API Design Philosophy

1. **Compatibility**: Reuse existing BhaashikPyAlign patterns
2. **Modularity**: Each component usable independently
3. **Extensibility**: Easy to add new strategies and mappings
4. **Thread-safety**: Match existing AlignmentDataStructure patterns where applicable

---

## Detailed Integration Steps

### Phase 1: CoNLLU Foundation (Week 1)

**Goal**: Add CoNLLU format support to BhaashikPyAlign

**Tasks**:

1. **Create CoNLLU data structures** (`bhaashik_py_align/dto/datastr/conllu/`)
   - Port `CoNLLUToken` dataclass
   - Port `CoNLLUSentence` container
   - Add metadata handling
   - Add multiword token support

2. **Create CoNLLU parser** (`conllu_parser.py`)
   - Parse 10-field CoNLLU format
   - Handle metadata comments
   - Handle empty nodes (ID like 2.1)
   - Handle multiword tokens (ID like 1-2)

3. **Create CoNLLU writer** (`conllu_writer.py`)
   - Write sentences to CoNLLU format
   - Preserve metadata and comments
   - Proper formatting (tabs, double newlines)

4. **Update exports** (`__init__.py`)
   - Export CoNLLUToken, CoNLLUSentence, CoNLLUParser, CoNLLUWriter

5. **Write tests** (`tests/test_conllu.py`)
   - Parse valid CoNLLU
   - Handle invalid input
   - Round-trip (parse → write → parse)
   - Multiword tokens, enhanced dependencies

**Files to create**:
- `bhaashik_py_align/dto/datastr/conllu/__init__.py` (~50 lines)
- `bhaashik_py_align/dto/datastr/conllu/conllu_token.py` (~100 lines)
- `bhaashik_py_align/dto/datastr/conllu/conllu_sentence.py` (~150 lines)
- `bhaashik_py_align/dto/datastr/conllu/conllu_parser.py` (~200 lines)
- `bhaashik_py_align/dto/datastr/conllu/conllu_writer.py` (~100 lines)
- `tests/test_conllu.py` (~300 lines)

**Verification**:
```python
from bhaashik_py_align import CoNLLUParser, CoNLLUWriter

parser = CoNLLUParser()
sentences = parser.parse_file("test.conllu")
CoNLLUWriter.write_file(sentences, "output.conllu")
```

---

### Phase 2: Annotation Transfer Engine (Week 2)

**Goal**: Implement core annotation transfer functionality

**Tasks**:

1. **Create transfer configuration** (`bhaashik_py_align/transfer/transfer_config.py`)
   - `TransferConfig` dataclass
   - Granular control: transfer_lemma, transfer_upos, transfer_xpos, transfer_feats, transfer_deprel
   - Strategy options: one_to_many_head_strategy, many_to_one_priority
   - Defaults: default_upos, default_deprel, default_lemma_strategy

2. **Create alignment strategy enum** (`alignment_strategy.py`)
   - `AlignmentStrategy` enum: DIRECT, ONE_TO_MANY, MANY_TO_ONE, UNALIGNED

3. **Implement transfer engine** (`heuristic_transfer.py`)
   - `HeuristicTransfer` class
   - `transfer_sentence()` method
   - Alignment strategy detection
   - Token annotation transfer with configurable rules
   - Dependency head transfer and reattachment
   - Statistics tracking
   - Support for WordAlignedSentenceStringPair (existing) and WordAlignment (SyntheticWrdAlignedUDTB)

4. **Bridge with existing alignment structures**
   - Create adapter to convert WordAlignedSentenceStringPair → WordAlignment
   - Or extend HeuristicTransfer to accept both formats

5. **Write tests** (`tests/test_annotation_transfer.py`)
   - Test each alignment strategy independently
   - Test configuration options
   - Test with actual Hindi-Bhojpuri data
   - Compare with SyntheticWrdAlignedUDTB baseline

**Files to create**:
- `bhaashik_py_align/transfer/__init__.py` (~50 lines)
- `bhaashik_py_align/transfer/transfer_config.py` (~100 lines)
- `bhaashik_py_align/transfer/alignment_strategy.py` (~30 lines)
- `bhaashik_py_align/transfer/heuristic_transfer.py` (~450 lines)
- `tests/test_annotation_transfer.py` (~400 lines)

**Verification**:
```python
from bhaashik_py_align import (
    HeuristicTransfer, TransferConfig,
    CoNLLUParser, WordAlignedSentenceStringPair
)

# Load data
source_conllu = CoNLLUParser().parse_file("hindi.conllu")
target_conllu = CoNLLUParser().parse_file("bhojpuri.conllu")
alignment = WordAlignedSentenceStringPair(...)  # From GIZA++

# Configure transfer
config = TransferConfig(
    transfer_lemma=True,
    transfer_upos=True,
    many_to_one_priority="content"
)

# Transfer annotations
transfer_engine = HeuristicTransfer(config)
transferred = transfer_engine.transfer_sentence(
    source_conllu[0],
    target_conllu[0],
    alignment
)
```

---

### Phase 3: SSF to CoNLLU Conversion (Week 3)

**Goal**: Enable conversion from SSF (CPG annotations) to CoNLLU (UD annotations)

**Tasks**:

1. **Create CPG to UD mappings** (`bhaashik_py_align/converters/mappings/`)
   - `CPGPOSMapping`: CPG POS tags → UPOS/XPOS
   - `CPGDeprelMapping`: CPG dependency relations → UD deprel
   - `CPGFeatureMapping`: CPG features → UD morphological features
   - Based on established CPG-UD conversion guidelines

2. **Implement SSF to CoNLLU converter** (`converters/ssf_to_conllu.py`)
   - `SSFToCoNLLUConverter` class
   - Use BhaashikSSFPyAPI for SSF parsing
   - Apply CPG to UD mappings
   - Handle chunk-level and token-level annotations
   - Resolve dependency heads (drel format: "relation:head_chunk_name")
   - Ensure single root
   - Track unknown tags/relations for reporting

3. **Write tests** (`tests/test_ssf_to_conllu.py`)
   - Convert sample SSF files
   - Verify POS mapping correctness
   - Verify dependency structure
   - Handle edge cases (multiple roots, missing features)

**Files to create**:
- `bhaashik_py_align/converters/__init__.py` (~30 lines)
- `bhaashik_py_align/converters/mappings/__init__.py` (~30 lines)
- `bhaashik_py_align/converters/mappings/pos_mapping.py` (~200 lines)
- `bhaashik_py_align/converters/mappings/deprel_mapping.py` (~150 lines)
- `bhaashik_py_align/converters/mappings/feature_mapping.py` (~200 lines)
- `bhaashik_py_align/converters/ssf_to_conllu.py` (~400 lines)
- `tests/test_ssf_to_conllu.py` (~300 lines)

**Verification**:
```python
from bhaashik_py_align import SSFToCoNLLUConverter

converter = SSFToCoNLLUConverter()
conllu_sentences = converter.convert_file(
    "hindi.ssf",
    "hindi.conllu"
)

# Check statistics
stats = converter.get_statistics()
print(f"Converted: {stats['sentences_converted']} sentences")
print(f"Unknown POS tags: {stats['unknown_pos_tags']}")
```

---

### Phase 4: Pipeline and CLI Integration (Week 4)

**Goal**: Create end-to-end annotation transfer pipeline with CLI

**Tasks**:

1. **Create annotation transfer pipeline** (`transfer/pipeline.py`)
   - `AnnotationTransferPipeline` class
   - Load alignments (GIZA++ A3.final)
   - Load source and target CoNLLU
   - Validate inputs (file existence, sentence count)
   - Transfer annotations for all sentences
   - Write output CoNLLU
   - Report statistics
   - Progress logging

2. **Extend CLI** (`align/word/cli.py`)
   - Add `transfer` subcommand
   - Arguments:
     - `--alignment-file` (GIZA++ A3.final, required)
     - `--source-conllu` (high-resource language, required)
     - `--target-conllu` (low-resource language, required)
     - `--output-file` (output CoNLLU, required)
     - `--no-transfer-lemma`, `--no-transfer-upos`, etc. (config flags)
     - `--one-to-many-strategy` (first, last, distribute)
     - `--many-to-one-priority` (content, first, last)
     - `--default-upos`, `--default-deprel`
     - `--verbose`

3. **Add convert subcommand** (bonus)
   - `convert` subcommand for SSF → CoNLLU conversion
   - Arguments:
     - `--ssf-file` (input SSF)
     - `--output-file` (output CoNLLU)
     - `--encoding` (default: utf-8)
     - `--verbose`

4. **Create example script** (`examples/annotation_transfer_example.py`)
   - Demonstrate full workflow:
     1. Align parallel corpus
     2. Refine alignments with treebank
     3. Transfer annotations
   - Show API and CLI usage

5. **Update documentation**
   - Update `CLAUDE.md` with new functionality
   - Update `README.md` with annotation transfer examples
   - Update `USAGE.md` with CLI commands
   - Create `ANNOTATION_TRANSFER.md` guide

**Files to create/modify**:
- `bhaashik_py_align/transfer/pipeline.py` (~350 lines)
- `bhaashik_py_align/align/word/cli.py` (+150 lines for transfer command)
- `examples/annotation_transfer_example.py` (~200 lines)
- Update `CLAUDE.md`, `README.md`, `USAGE.md`
- Create `ANNOTATION_TRANSFER.md` (~300 lines)

**CLI Usage**:
```bash
# Step 1: Align parallel corpus
bhaashik-align file \
  --src-file hindi.tok \
  --tgt-file bhojpuri.tok \
  --output-dir alignments

# Step 2: Refine alignments (optional but recommended)
bhaashik-align refine \
  --alignment-file alignments/hindi-bhojpuri.sym.A3.final \
  --output-file alignments/hindi-bhojpuri.sym.refined.A3.final \
  --src-treebank hindi_ud.ssf \
  --heuristics chunk_boundary,head_dependent,postposition \
  --verbose

# Step 3: Convert SSF to CoNLLU (if needed)
bhaashik-align convert \
  --ssf-file hindi_ud.ssf \
  --output-file hindi_ud.conllu

# Step 4: Transfer UD annotations
bhaashik-align transfer \
  --alignment-file alignments/hindi-bhojpuri.sym.refined.A3.final \
  --source-conllu hindi_ud.conllu \
  --target-conllu bhojpuri_plain.conllu \
  --output-file bhojpuri_synthetic_ud.conllu \
  --many-to-one-priority content \
  --verbose
```

**API Usage**:
```python
from bhaashik_py_align import (
    WordAligner, WordAlignmentModel,
    AlignmentRefiner,
    CoNLLUParser, CoNLLUWriter,
    HeuristicTransfer, TransferConfig,
    AnnotationTransferPipeline
)

# Complete workflow
# 1. Align
aligner = WordAligner(model=WordAlignmentModel.AWESOME_ALIGN)
fwd, bwd, sym = aligner.align_bidirectional(
    "राम ने खाना खाया",
    "राम खाना खाइस"
)

# 2. Refine (optional)
refiner = AlignmentRefiner(src_treebank_path="hindi_ud.ssf")
refined = refiner.refine_alignment(sym, sentence_index=0)

# 3. Transfer annotations
source_sent = CoNLLUParser().parse_file("hindi.conllu")[0]
target_sent = CoNLLUParser().parse_file("bhojpuri.conllu")[0]

transfer = HeuristicTransfer(TransferConfig())
transferred = transfer.transfer_sentence(source_sent, target_sent, refined)

# Or use pipeline for batch processing
pipeline = AnnotationTransferPipeline(
    alignment_file="alignments.A3.final",
    source_conllu="hindi_ud.conllu",
    target_conllu="bhojpuri_plain.conllu",
    output_file="bhojpuri_synthetic_ud.conllu",
    config=TransferConfig(many_to_one_priority="content")
)
pipeline.run()
```

---

### Phase 5: Additional Features (Week 5, Optional)

**Goal**: Add nice-to-have features from SyntheticWrdAlignedUDTB

**Tasks**:

1. **Parallel corpus processor** (`utils/parallel_corpus_processor.py`)
   - Port `ParallelCorpusProcessor`
   - Domain/filename marker support
   - Metadata extraction and writing

2. **Simplified GIZA++ parser** (evaluate need)
   - SyntheticWrdAlignedUDTB has simpler `WordAlignment` dataclass
   - Consider adding as lightweight alternative to full `WordAlignedSentenceStringPair`
   - Or create adapter/converter between the two

3. **Integration with alignment scoring**
   - Combine annotation transfer with alignment scoring
   - Evaluate transfer quality based on alignment confidence
   - Report statistics per alignment type

**Files to create**:
- `bhaashik_py_align/utils/parallel_corpus_processor.py` (~160 lines)
- Tests and examples

---

## API Compatibility Matrix

### Alignment Format Support

| Format | Current BhaashikPyAlign | After Integration |
|--------|------------------------|-------------------|
| GIZA++ A3.final | ✅ WordAlignedSentenceStringPair | ✅ Same |
| SSF | ✅ Via TreebankLoader | ✅ Same |
| CoNLLU | ❌ | ✅ CoNLLUParser/Writer |

### Alignment Operations

| Operation | Current | After Integration |
|-----------|---------|-------------------|
| Word alignment | ✅ WordAligner | ✅ Same |
| GDFA symmetrization | ✅ GIZAPPUtils | ✅ Same |
| Alignment refinement | ✅ AlignmentRefiner | ✅ Same |
| Annotation transfer | ❌ | ✅ HeuristicTransfer |
| Format conversion | ❌ | ✅ SSFToCoNLLUConverter |

### CLI Commands

| Command | Current | After Integration |
|---------|---------|-------------------|
| `tokenize` | ✅ | ✅ |
| `sentence` | ✅ | ✅ |
| `file` | ✅ | ✅ |
| `dir` | ✅ | ✅ |
| `refine` | ✅ | ✅ |
| `transfer` | ❌ | ✅ NEW |
| `convert` | ❌ | ✅ NEW (optional) |

---

## Testing Strategy

### Unit Tests

1. **CoNLLU parsing/writing**
   - Valid CoNLLU files
   - Invalid input handling
   - Round-trip consistency
   - Multiword tokens, enhanced dependencies

2. **Annotation transfer**
   - Each alignment strategy independently
   - Configuration options
   - Edge cases (empty alignments, all unaligned)
   - Dependency head reattachment

3. **SSF to CoNLLU conversion**
   - POS mapping correctness
   - Dependency structure preservation
   - Root detection
   - Unknown tag handling

### Integration Tests

1. **Complete workflow**
   - Align → Refine → Transfer
   - Multiple sentences
   - Error handling

2. **CLI tests**
   - All commands with various options
   - Invalid input handling
   - Output validation

### Test Data

- Use existing Hindi-Bhojpuri parallel corpus
- Use Hindi UD treebank (UD_Hindi-HDTB)
- Create small synthetic test cases for edge cases
- Port relevant tests from SyntheticWrdAlignedUDTB

---

## Migration Path

### For Existing BhaashikPyAlign Users

**No breaking changes!** All existing functionality remains:

```python
# Existing code continues to work
from bhaashik_py_align import WordAligner, AlignmentRefiner

aligner = WordAligner()
fwd, bwd, sym = aligner.align_bidirectional("source", "target")
```

**New features are additive:**

```python
# New annotation transfer features
from bhaashik_py_align import (
    CoNLLUParser,
    HeuristicTransfer,
    TransferConfig,
)

# CoNLLU support
parser = CoNLLUParser()
sentences = parser.parse_file("corpus.conllu")

# Annotation transfer
transfer = HeuristicTransfer(TransferConfig())
transferred = transfer.transfer_sentence(source, target, alignment)
```

### For SyntheticWrdAlignedUDTB Users

**Migration is straightforward:**

Old SyntheticWrdAlignedUDTB:
```python
from src.parsers.conllu_parser import CoNLLUParser, CoNLLUWriter
from src.parsers.giza_parser import GizaParser
from src.transfer.heuristic_transfer import HeuristicTransfer, TransferConfig
from src.pipeline import AnnotationTransferPipeline

giza = GizaParser()
alignments = giza.parse_file("align.A3.final")

conllu = CoNLLUParser()
source = conllu.parse_file("source.conllu")
target = conllu.parse_file("target.conllu")

transfer = HeuristicTransfer(TransferConfig())
result = transfer.transfer_sentence(source[0], target[0], alignments[0])
```

New BhaashikPyAlign:
```python
from bhaashik_py_align import (
    CoNLLUParser, CoNLLUWriter,
    GIZAPPA3FinalFile,  # Or keep using GizaParser if ported
    HeuristicTransfer, TransferConfig,
    AnnotationTransferPipeline
)

# Same API, different import path
gizapp = GIZAPPA3FinalFile("align.A3.final", "utf-8")
gizapp.read_file()
alignments = gizapp.get_sentence_pairs()

conllu = CoNLLUParser()
source = conllu.parse_file("source.conllu")
target = conllu.parse_file("target.conllu")

transfer = HeuristicTransfer(TransferConfig())
result = transfer.transfer_sentence(source[0], target[0], alignments[0])
```

**Key difference**: Need to adapt between `WordAlignedSentenceStringPair` and `WordAlignment` formats. We'll provide adapter/converter.

---

## Documentation Updates

### New Documentation Files

1. **ANNOTATION_TRANSFER.md**
   - Complete guide to annotation transfer
   - Use cases and workflows
   - Configuration options
   - Best practices
   - Troubleshooting

2. **FORMAT_CONVERSION.md**
   - SSF to CoNLLU conversion
   - CPG to UD mapping guidelines
   - Customizing mappings

### Updated Documentation

1. **README.md**
   - Add annotation transfer to feature list
   - Add quick start example for transfer
   - Update installation instructions if needed

2. **USAGE.md**
   - Add `transfer` command documentation
   - Add `convert` command documentation
   - Update API reference

3. **CLAUDE.md**
   - Add annotation transfer architecture
   - Add CoNLLU support details
   - Update development commands
   - Update testing guidelines

---

## Timeline and Milestones

| Phase | Duration | Deliverables | Verification |
|-------|----------|--------------|--------------|
| **Phase 1: CoNLLU** | Week 1 | CoNLLU parser/writer, tests | Parse/write UD treebanks |
| **Phase 2: Transfer** | Week 2 | HeuristicTransfer, tests | Transfer Hindi→Bhojpuri |
| **Phase 3: Conversion** | Week 3 | SSF→CoNLLU converter, tests | Convert CPG to UD |
| **Phase 4: Pipeline** | Week 4 | CLI, pipeline, docs | Full workflow E2E |
| **Phase 5: Extras** | Week 5 | Corpus processor, integration | Optional enhancements |

**Total**: ~5 weeks for complete integration

---

## Success Criteria

### Functional

- ✅ CoNLLU files can be parsed and written
- ✅ Annotations can be transferred from Hindi to Bhojpuri
- ✅ SSF treebanks can be converted to CoNLLU
- ✅ CLI `transfer` command works end-to-end
- ✅ All tests pass with >80% coverage
- ✅ Existing BhaashikPyAlign functionality unaffected

### Quality

- ✅ Documentation complete and clear
- ✅ Code follows existing BhaashikPyAlign patterns
- ✅ Error handling and logging comprehensive
- ✅ Performance acceptable for large corpora (10K+ sentences)

### Compatibility

- ✅ No breaking changes to existing API
- ✅ Easy migration for SyntheticWrdAlignedUDTB users
- ✅ Interoperable with UD ecosystem

---

## Risk Mitigation

### Risk: Format Incompatibilities

**Risk**: `WordAlignedSentenceStringPair` vs. `WordAlignment` format differences

**Mitigation**:
- Create adapter/converter between formats
- Consider supporting both in HeuristicTransfer
- Provide clear documentation on format differences

### Risk: Performance with Large Treebanks

**Risk**: Loading large CoNLLU files into memory

**Mitigation**:
- Add streaming/chunked processing option
- Add progress reporting for large files
- Benchmark with 100K+ sentence treebanks

### Risk: CPG to UD Mapping Accuracy

**Risk**: Incorrect or incomplete POS/deprel mappings

**Mitigation**:
- Review mappings against established CPG-UD guidelines
- Track unknown tags/relations for manual review
- Allow custom mapping overrides

---

## Open Questions

1. **GIZA++ Format**: Should we port SyntheticWrdAlignedUDTB's simpler `WordAlignment` class, or create adapters to our existing `WordAlignedSentenceStringPair`?
   - **Recommendation**: Create adapter, keep existing structure as primary

2. **Alignment Refinement + Transfer**: Should refinement be automatic before transfer, or explicit step?
   - **Recommendation**: Keep separate, allow users to chain workflows

3. **CoNLLU Extensions**: Should we support enhanced dependencies and empty nodes fully?
   - **Recommendation**: Phase 1 basic support, Phase 5 full support

4. **Parallel Corpus Processor**: Generic or Hindi-Bhojpuri specific?
   - **Recommendation**: Make generic with configurable markers

---

## Next Steps

1. **Review this plan** with stakeholders
2. **Set up development branch** for integration
3. **Begin Phase 1** (CoNLLU support)
4. **Iterate based on feedback**

---

## References

- **SyntheticWrdAlignedUDTB**: `/mnt/d/.../Bhaashik/SyntheticWrdAlignedUDTB/`
- **BhaashikPyAlign**: `/mnt/d/.../Bhaashik/BhaashikPyAlign/`
- **Universal Dependencies**: https://universaldependencies.org/
- **CPG Framework**: Computational Paninian Grammar guidelines
- **GIZA++**: Statistical word alignment toolkit

---

**Document Version**: 1.0
**Date**: 2026-01-14
**Author**: Integration Plan (Claude Code)
