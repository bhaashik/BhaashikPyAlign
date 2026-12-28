# Phase 1 · From raw bilingual files to reviewed MT sentences

Use separate Python environments for PyAlign, EmbedAlign and MTFinetuning.
Exchange files by absolute path if changing directories. Install each checkout
with `python -m pip install .` in its own environment. Node 24 is needed for
the optional offline review commands. Preparation itself uses the Python
standard library and can also run as `python src/bhaashik/align/parallel.py`.

## Try a small batch

Use the [illustrative Bhojpuri–Hindi records](../examples/parallel/pilot.jsonl).
They deliberately contain a questionable translation, a repeated pair and
a missing target. Keep the inputs and use a fresh output path for each run.

1. In PyAlign, import and diagnose the corpus.

   ```sh
   bhaashik-parallel prepare examples/parallel/pilot.jsonl prepared \
     --corpus pilot --source-lang bho_Deva --target-lang hin_Deva --segmentation indic
   ```

   For diagnostic-only use, stop here. Inspect `diagnostics.json`,
   `unmatched.jsonl`, `segments/` and `manifest.json`. The original input
   bytes are preserved under `originals/`. For already aligned data, open
   `prepared/proposals.jsonl` directly in the reviewer.

2. Optionally run [EmbedAlign](https://github.com/bhaashik/BhaashikEmbedAlign/tree/refactor/corpus-alignment)
   on prepared rows that need realignment.

   ```sh
   biembed-sentence-align prepared/proposals.jsonl candidates.jsonl --method dp
   ```

   Use `--method line` on the same input and a different output file to compare.
   Scores are heuristic similarities. Verify them against annotated samples.

3. Run `bhaashik-review` and open the chosen proposals file. The default is
   manual verification. Use the queue to inspect a particular document,
   alignment shape, diagnostic or pending correction. Inspect the original
   score separately from the corrected text. Approve translation and sentence
   alignment independently. Save the project as `review.json`.
   See [review controls](REVIEW.md).

   Alternatively, `bhaashik-parallel start-review candidates.jsonl initial.json`
   initializes a browser project. Only after calibration, adding
   `--accept-min-score N` opts into assisted acceptance on clean one-to-one
   DP proposals scoring at least N (0 to 1). Each automatic decision records
   its threshold and actor. This approves both MT decisions, never word links.
   Leave this option off for evaluation data and for unvalidated scorers.

4. Produce an auditable release and validate it with
   [MTFinetuning](https://github.com/bhaashik/BhaashikMTFinetuning/tree/refactor/parallel-data).

   ```sh
   bhaashik-parallel finalize review.json release
   bhaashik-review-import release --output parallel.jsonl
   ```

   The release keeps the project, original proposals, current rows, revisions,
   separate approved, pending, flagged and rejected files, unmatched rows,
   counts and SHA-256 checksums. Unmatched is an overlapping diagnostic.
   Removed rows remain in the project history. Only approved rows enter the
   MT file. Retain the preparation folder alongside the release. Dataset
   splitting and leakage checks across splits remain separate steps.

## Inputs and representation

Use UTF-8. Choose `--kind paired --target target.txt` for two line files,
`csv` or `tsv` for two headerless columns, `json` for an array or `jsonl`
for objects with source and/or target text. For plain-text extraction from
TMX use `--kind tmx --tmx-languages en hi` with the actual XML language
codes. XLIFF uses `--kind xliff`. Inline XML is flattened. Keep the
originals for markup and translation memory metadata. Use the reviewer's
existing A3 and Pharaoh adapters for word annotations.

The portable `bhaashik.parallel/1` contract is UTF-8 JSONL. Each row keeps
the ordinary MT fields plus a `parallel` object containing the format,
corpus, method, score (nullable), flags and ordered source and target arrays.
Each segment has a stable ID derived from corpus, record, side and start
offset, plus record_id, document_id, paragraph, raw, text, start and end.
Offsets count Unicode code points in the decoded field, end exclusive.
The reviewer uses UTF-16 offsets inside each working segment. IDs connect
the two representations. NFC working text is separate from raw text.
Missing sides have empty arrays. An explicit blank is a segment.
The optional Indic rules split at whitespace after sentence punctuation
and preserve original spans. They do not resolve abbreviations.

Supply persistent record IDs and document IDs for evolving corpora.
Fallback IDs depend on input order. Without document IDs the batch is
treated as a single document. Use one pair of text files per document.
Specify both language tags or neither. Row metadata overrides CLI defaults.
Processing works in memory. Start with document-sized batches.

For the combined regression test, set `EMBEDALIGN_SRC` and `MTFINETUNING_SRC`
to the absolute src directories and run `pytest tests/test_parallel_exchange.py`
with PyAlign, NumPy and Node available.

### Duplicate documents

The manifest lists groups of distinct document IDs in `duplicate_documents`.
Matching uses the complete ordered sequence of language-tagged sentence pairs
after NFC and whitespace normalization. Rows carry a `duplicate-document`
warning. Originals remain available for review. Assign stable document IDs
and keep copies together when splitting train and evaluation data.

### Label direction without seeing detector scores

Run the following in a terminal on a calibration subset of documents.

```sh
python -m bhaashik.align.direction_review proposals.jsonl labels.jsonl --limit 100 --seed 42
```

The sample contains up to 100 nonempty pairs per ordered language pair.
Compare the displayed language tags with the texts. Choose e for expected,
r for reversed, m for mixed, u for uncertain or q to finish early. Each
answer is written immediately to a new file. The labels contain corpus text.
Keep them private and pass them to EmbedAlign's calibration module.
Reserve separate documents for evaluation. These labels do not approve
training examples or change existing proposals.

## Private GPU development bundle (Phase 5.5)

Run `python -m bhaashik.align.dev_bundle queues bmm-dev.zip` against the frozen
Phase 4 queue root. This checks the three original development file hashes
and directions, projects each row to text, language tags, IDs, flags and
direction label where available, and hashes the projected files. The
original plan digest is retained. Use this same ZIP on every host. Its
file hashes differ from those of the original queues. Review projects,
notes, training data and held-out tests stay behind.

The ZIP contains private, pending references. Keep it outside Git and use
only authorized private storage. Verify its SHA-256 separately after transfer.
Pass the ZIP directly to BhaashikMTFinetuning's 05_bmm_gpu notebook. This
export makes no approval decisions and cannot serve as a training release.

## Phase 5.6 R1

Use the [R1 replay protocol](https://github.com/bhaashik/BhaashikMTFinetuning/blob/refactor/parallel-data/docs/phase56-r1.md) for the
reconstructed cohort. Preserve the original archive and manifest separately
if recovered. Historical membership cannot be verified from row counts.

From the parent directory of the three repositories, run

```sh
python BhaashikMTFinetuning/scripts/ui/launch.py prepare --guide
python BhaashikMTFinetuning/scripts/ui/launch.py start-review --guide
python BhaashikMTFinetuning/scripts/ui/launch.py review --port 8765
python BhaashikMTFinetuning/scripts/ui/launch.py verify-r1 /private/bmm-dev-r1.zip
```

The review workflow is for separate preparation work. Verification of an
existing bundle needs no editor or model. Use the matching R1 notebook.
