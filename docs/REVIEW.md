# Translation and sentence review

> **Project scope** — [PyAlign](../README.md#project-scope) provides local human review of parallel text and word links.
> Save project JSON to resume editing, export approved A3 for word alignment tools,
> or send approved sentence pairs as JSONL to [BhaashikMTFinetuning](https://github.com/bhaashik/BhaashikMTFinetuning).

Install the base package with `python -m pip install .`, run
`bhaashik-review` and open http://127.0.0.1:8765/. Use `--port` to change
the port. From a source checkout on Linux or macOS you can also run
`PYTHONPATH=src python -m bhaashik.align.review`. The optional Django
bridge links to the same editor at `review/` under its mount point.

## Review a batch

1. Try the illustrative Bhojpuri–Hindi sample or open a UTF-8 file. TSV
   expects two columns without headers. Leave one field blank for an
   unmatched sentence. MT JSONL takes one record per line, for example
   `{"id":"a1","source":"Hello","target":"Bonjour","document_id":"d"}`.
   Without IDs, row numbers become IDs. If every JSONL row contains a
   string prediction, choose predictions or reference targets on import.
2. Enter your reviewer name. Edit either text and add a note. Changes
   commit when you leave the field. Approve, reject or flag to advance
   to a pending row within the current filter. Reopen resets a decision.
3. In **Sentence alignment**, split a sentence at the text cursor.
   To make two pairs from one, split each side, insert a row below and
   move the last source and target segments down. Merge joins consecutive
   rows. Swap exchanges target groups. Clear a single segment field to
   leave its side unmatched. Review all affected rows again after edits.
   Neighbor operations use physical order even when the list is filtered.
   They require matching document, language, domain, license and provenance
   metadata. Supply document IDs to protect document boundaries.
4. **Save project** downloads versioned JSON containing original records,
   working groups with origin IDs and a timestamped change history. Open
   that file to resume. **Export approved** writes only complete approved
   pairs as MT JSONL. Each group keeps the first row ID and joins segments
   with spaces. Language tags, document ID, domain, license and provenance
   are retained. Predictions, word links and other fields stay in the
   project. Regenerate word alignments on corrected text.

## Storage and scope

This is a single-reviewer editor for small batches. Use one tab at a time.
No corpus is uploaded. Browser local storage keeps one unencrypted working
copy per origin, shared by pages on that origin. Use a private local profile
for sensitive material. Save to disk before changing files, clearing site
data or changing ports. If the quota is exhausted, the editor warns you
and keeps edits in memory. Reviewer names are self-reported.

Run `node --test tests/review.test.mjs` with Node 24 to exercise the
framework-independent model. Node is unnecessary for using the editor.

## Word alignment

Open an explicit-NULL A3 file from PyAlign or EmbedAlign, or choose **Word
alignment** in a translation project. The first demo pair has sample links.
JSONL may include `"links":[[0,2],[1,0]]` in zero-based source, target order.
Reference links are ignored when choosing model predictions. Use whitespace-
tokenized input matching the aligner's token boundaries. Punctuation stays
with its word unless separated by whitespace.

Select a numbered source word. Checked target words are its translations.
Click or press Space on target words to add or remove links. Select another
source to link the same translation again. Dashed words have no links.
Repeated words have distinct positions. Editing text or changing sentence
groups clears affected links, even if token counts stay the same. Prior
links remain in project history. Save the project to keep IDs and decisions.

**Approve words & next** approves the pair for both MT and word export.
Approving in Translation alone only approves MT. Word edits reopen the pair.
**Export approved A3** includes only word-approved rows, in project order,
renumbered from 1 with a fixed score of 1.0. It writes target tokens on line
two and NULL followed by source groups on line three. Target positions are
one-based. All unlinked targets appear under NULL. A3 carries no reviewer
metadata. Reopening A3 starts a fresh review.
