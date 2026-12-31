# BhaashikPyAlign CLI

> **Project scope** — Use the [PyAlign CLI](../../README.md#project-scope) for repeatable alignment processing and diagnostics.
> For interactive translation, sentence and word corrections, launch [the reviewer](../REVIEW.md).

`python -m bhaashik.align` is the canonical command-line entry point for
tokenization, word alignment, alignment refinement, output coverage checks,
and frequent collocation extraction.

Run command-specific help for the full option list:

```bash
python -m bhaashik.align --help
python -m bhaashik.align coverage --help
python -m bhaashik.align collocations --help
```

## Quickstart

Install the project in editable mode from the repository root:

```bash
pip install -e .
```

Align one tokenized sentence pair:

```bash
python -m bhaashik.align sentence \
  --src "राम आया" \
  --tgt "রাম এসেছে" \
  --device cpu
```

Align one tokenized file pair:

```bash
python -m bhaashik.align --log-level INFO file \
  --src-file data/hin.tok \
  --tgt-file data/ben.tok \
  --output-dir aligned \
  --basename hin-ben
```

### Validate reconstructed output coverage

Use authorized input and alignment directories. The Bash examples create
a private temporary directory for each run. Copy reports to approved
persistent storage before shutdown if needed. Keep all four files outside
Git because paths and issue details can identify documents. Review any
aggregate counts before sharing them.

The JSON contains per-file results. The JSONL lists issues. The CSV files
summarize language pairs and missing outputs. An empty issues file can be
valid. Check that the expected pair and file counts are nonzero.

```bash
REPORT_DIR=$(mktemp -d /tmp/pyalign-coverage.XXXXXXXX) || exit 1
echo "$REPORT_DIR"
python -m bhaashik.align coverage \
  --data-root data \
  --output-root aligned \
  --pairs hin-ben \
  --expect-sym \
  --report-json "$REPORT_DIR/coverage-report.json" \
  --report-jsonl "$REPORT_DIR/coverage-issues.jsonl" \
  --pair-csv "$REPORT_DIR/coverage-pairs.csv" \
  --missing-csv "$REPORT_DIR/coverage-missing.csv"
```

Extract frequent aligned words and word groups:

```bash
python -m bhaashik.align collocations \
  --alignment-root aligned \
  --output-root collocations \
  --pairs hin-ben \
  --threshold 5 \
  --direction both
```

## Command Map

| Command | Purpose |
|---|---|
| `tokenize` | Tokenize parallel files or mirrored source/target directories. |
| `sentence` | Align one tokenized sentence pair and print forward, backward, and GDFA outputs. |
| `file` | Align one source/target file pair, one sentence per line. |
| `dir` | Align mirrored source/target directory trees. |
| `refine` | Refine existing GIZA++ A3.final output with local group or SSF treebank heuristics. |
| `coverage` | Compare expected input sentence pairs with reconstructed A3.final outputs. |
| `collocations` | Count frequent aligned one-to-one, one-to-many, many-to-one, and many-to-many components. |

## Common Scenario: Audit And Mine A Batch Run

Use this workflow after a batch alignment process has produced reconstructed
per-file `.A3.final` trees.

Expected input layout:

```text
data/
  hin-ben/
    hin/
      AGRICULTURE/sample.conllu
    ben/
      AGRICULTURE/sample.txt
```

Expected reconstructed output layout:

```text
aligned/
  hin-ben/
    hin-ben/
      AGRICULTURE/sample.conllu.hin-ben.tok.A3.final
    ben-hin/
      AGRICULTURE/sample.conllu.ben-hin.tok.A3.final
    hin-ben.sym/
      AGRICULTURE/sample.conllu.hin-ben.sym.tok.A3.final
```

First, run coverage:

```bash
REPORT_DIR=$(mktemp -d /tmp/pyalign-coverage.XXXXXXXX) || exit 1
echo "$REPORT_DIR"
python -m bhaashik.align coverage \
  --data-root data \
  --output-root aligned \
  --concat-root concat \
  --pairs hin-ben \
  --expect-sym \
  --report-json "$REPORT_DIR/hin-ben-coverage.json" \
  --report-jsonl "$REPORT_DIR/hin-ben-issues.jsonl" \
  --pair-csv "$REPORT_DIR/hin-ben-pairs.csv" \
  --missing-csv "$REPORT_DIR/hin-ben-missing.csv"
```

Exit code `0` means all selected pairs are complete. Exit code `1` means at
least one pair has missing, incomplete, malformed, or mismatched output.

Then extract collocations:

```bash
python -m bhaashik.align collocations \
  --alignment-root aligned \
  --output-root collocations \
  --pairs hin-ben \
  --threshold 5
```

For each pair, the extractor writes:

- `frequent_collocations.csv`
- `bidirectional_collocations.csv`
- `direction_specific_collocations.csv`
- `report.md`

## Pair Selection

Both `coverage` and `collocations` accept explicit pairs and presets.

```bash
# One or more explicit pairs
python -m bhaashik.align coverage --data-root data --output-root aligned --pairs hin-ben bho-hin

# Hindi to low-resource languages
python -m bhaashik.align collocations --alignment-root aligned --output-root collocations \
  --preset hindi-low-resource

# Low-resource languages to Hindi
python -m bhaashik.align collocations --alignment-root aligned --output-root collocations \
  --preset low-resource-to-hindi

# All ordered scheduled-language pairs
python -m bhaashik.align coverage --data-root data --output-root aligned --preset scheduled-all
```

The default preset is `requested`, which expands to Hindi-to-low-resource,
low-resource-to-Hindi, and all ordered scheduled-language pairs.

## Coverage Reports

`coverage` can write four report formats:

| Option | Output |
|---|---|
| `--report-json` | Full structured report with pair and file coverage. |
| `--report-jsonl` | One issue per line, useful for filtering and pipelines. |
| `--pair-csv` | Pair-level status summary. |
| `--missing-csv` | Missing or incomplete file/direction details. |

Useful options:

- `--expect-sym` also requires symmetrized per-file and concatenated output.
- `--concat-root` checks concatenated forward/backward/sym `.A3.final` files.
- `--encoding` controls input text decoding, defaulting to `utf-8`.
- `--quiet` suppresses progress and summary output.

## Collocation Extraction

`collocations` treats each connected alignment component as one candidate
translation unit. It counts one-to-one, one-to-many, many-to-one, and
many-to-many alignments across forward and backward files.

Useful options:

- `--threshold` controls the minimum total count in output CSVs.
- `--direction forward` parses only source-to-target files.
- `--direction backward` parses reverse files and normalizes them back to the
  requested source-target order.
- `--direction both` combines both directions and marks bidirectional evidence.

## Backend Options

Alignment commands share backend options:

```bash
# Neural awesome-align backend
python -m bhaashik.align sentence --src "the cat" --tgt "le chat" \
  --aligner awesome --awesome-model bert-base-multilingual-cased --device cuda

# Statistical fast_align backend
python -m bhaashik.align sentence --src "the cat" --tgt "le chat" \
  --aligner fast --fast-align-bin /path/to/fast_align
```

Use `--device cpu` for systems without a usable CUDA GPU.
