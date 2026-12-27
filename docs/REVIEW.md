# Review translations, sentence pairs and words

> **Project scope** — [PyAlign](../README.md#project-scope) supports local,
> single-reviewer correction. Keep project JSON for editing. Export MT JSONL
> for [BhaashikMTFinetuning](https://github.com/bhaashik/BhaashikMTFinetuning)
> and explicit-NULL A3 for [BhaashikEmbedAlign](https://github.com/bhaashik/BhaashikEmbedAlign).

Install with `python -m pip install .` and run `bhaashik-review`.
Open http://127.0.0.1:8765/ in a recent browser. The server binds to loopback.
Use `--port` to change ports. From a source checkout on Linux or macOS, run
`PYTHONPATH=src python -m bhaashik.align.review`. The optional Django bridge
serves the same editor under `review/`. Use localhost or HTTPS for browser
UUID support.

## Start a review

1. Try the Bhojpuri–Hindi example or open a UTF-8 file. Enter a reviewer name.
2. Optionally choose **Edit text** before annotation. Open **Edit source and
   translation**, inspect the proposed link changes, then apply or cancel.
3. Choose **Verification**. Review each relevant tab. Approve, reject, flag
   or reopen the selected decision. Search, counts and filters follow the
   current tab. Notes commit when the field loses focus.
4. Save the project to disk. Reopen that JSON file to resume with history
   and undo available. Every reload and file open starts in Verification.

| Mode | What you can change |
| --- | --- |
| Verification (default) | Decisions and notes. Inspect a source word to see linked translations. |
| Edit text | Source and target text, with an explicit preview and commit. |
| Correct links | Select a source word and toggle target words by click or Space. Dashed words have no links. |
| Structural editing | Sentence groups, individual segments and tokens. Use only when boundaries, order or contents need repair. |

These modes guard against accidental edits. They provide no access control.
Decisions are independent. MT export requires **both Translation and Sentence
alignment** approval. Tokenization has its own decision. Word exports require
**Word alignment** approval. A word-only decision cannot certify a translation.
Review a word export independently of MT eligibility. Link edits reopen only
the word decision. Adding a note preserves all four decisions.

## Correct annotated material

For free-text edits, an unchanged, unambiguous prefix or suffix can keep
token IDs and links. Tokens inside the replacement and ambiguous repetitions
get fresh IDs. The preview lists lost links. Applying an edit reopens the
row's decisions. For scattered changes, edit one region at a time to preserve
more links. Delete whole segments in Structural editing.

In **Sentence alignment**, select a segment and place the cursor in the
selection field to split it. To separate a bilingual pair into two rows,
split each side, insert a row below, then move the last source and target
segments down. Check the word links again after moving segments. Links
that would cross rows are removed. Merge with next combines row groups,
whereas the segment merge joins adjacent segments on just one side.
Neighbor actions use physical order even under a filter. Supply document IDs
to prevent accidental cross-document joins. Neighbor operations check language,
document, license, domain and provenance metadata.

In **Tokenization** or **Word alignment**, select the numbered token on either
side. Use the selection field for a replacement, insertion after the token,
or a split position. Splits preserve sentence text and respect grapheme
boundaries. Joining separated words removes their intervening whitespace
after confirmation. Swapping words retains their identities. Remove the
segment to remove its only token. Pure token splits and joins that preserve
text retain translation and sentence decisions. Review tokenization and
word links again.

Use **Undo** or **Redo** in the mode that allowed the original action.
A new change clears redo. Removed objects remain in the revision history.
Undo and redo are themselves logged. Saving a project retains both stacks.

## Files and compatibility

- MT JSONL uses one record per line, for example
  `{"id":"a1","source":"Hello","target":"Bonjour","document_id":"d"}`.
  Missing IDs default to row numbers. Supply both language tags or neither.
  Optional `links` are zero-based source/target pairs such as `[[0,0]]`.
  For JSONL containing predictions on every row, choose predictions or
  references. Prediction review drops reference word links.
- TSV has two columns without headers, or a third column of Pharaoh links.
  Leave one text field blank for an unmatched sentence.
- A3 uses target tokens on line two and NULL followed by source groups on
  line three. Unlinked targets go under NULL. Target positions are one-based.
  Export numbers approved records from 1 with a fixed score of 1.0.
- For a bare Pharaoh file use **Correct links → Import Pharaoh** after loading
  the corresponding text. Each line uses zero-based pairs like `0-1 1-0`.
  Supply one line per project row including blank lines and filtered rows.
  Import replaces all word links in one undoable operation. Row counts,
  duplicates and bounds are checked. Only the reviewer can confirm that the
  text, order and tokenization match. Prefer aligned TSV when sharing.
- MT JSONL joins trimmed segments with spaces, retaining IDs and supported
  metadata. It omits predictions, review notes and word links. A3, Pharaoh
  and aligned TSV use the reviewed tokens. Start a new review when importing
  these interchange files.

Project format `bhaashik.review/2` stores originals, decisions, revision
snapshots, segment and token IDs, UTF-16 character offsets within each segment,
and link endpoints by ID and position. The editor checks consistency before
committing or exporting. Version 1 projects open with their existing history
and pair status applied to translation and sentence decisions. Old word
approvals are retained. Earlier versions coupled these decisions, so recheck
legacy approvals before training. Undo begins at migration. Keep the old
file for use with older software.

## Storage and tests

IndexedDB keeps one unencrypted working project per browser origin. On first
use the editor reads the older localStorage project if present. Imports replace
the checkpoint. Subsequent edits save revisions, position and undo/redo state
together. Wait for “Saved in this browser” before closing. A stale tab cannot
overwrite a newer save. Export its edits separately before reloading. Browser
data can be cleared or evicted. Save to disk before
changing projects, devices, browser profiles or ports. Storage quota failures
leave edits in memory and display a warning. Reviewer names are self-reported.

Run `node --test tests/review*.test.mjs` with Node 24 for model tests.
Using the reviewer requires no Node installation.

For the optional browser smoke test, run `python tests/review_browser.py`
with Python Playwright and Chromium available. It launches a temporary local
review server and uses only the demo project in an isolated browser session.

## Review queues

Open [Phase 1 proposals](PARALLEL.md) directly. Filter by document, current
group size, original diagnostic or reviewer state. Random matching pair draws
one row from the active filters. Proposal scores and warnings describe the
original candidate and are not recomputed after manual edits.

The navigator shows 50 items per page. Use Alt+Left/Right to move and
Alt+A or Alt+F to approve or flag outside text fields and dialogs.
Inspect the original proposal and browse neighbouring source and target
sentences independently within a document. Browsing context does not move
links. Direction votes are advisory. Verify the language on both sides.
Verification remains the default mode.

## Blind direction calibration

Choose **Calibrate direction** before looking at proposal scores. Open a
JSONL file prepared with EmbedAlign's `--method preserve --check-direction`.
The modal reads a separate file. It never modifies the open project. It
expects unique string IDs, document IDs, language tags and markers-v1 votes
for each complete pair. Missing sides are skipped. Only use files whose
votes were computed on the displayed texts. Use separate documents for
calibration and validation.

Set the sample limit before opening the file. Sampling is deterministic
for a given file order and quota. The browser and terminal samplers can
select different rows. Inspect both language tags. Choose **As listed**
if both match, **Reversed** if the sides are exchanged, **Mixed** for
conflicting evidence or **Unsure** for insufficient evidence. A direction
label says nothing about translation quality. The next unlabeled pair
opens automatically. Use Previous and Next to revisit labels.

**Export labels** saves partial or complete judgments, including original
text. They stay in memory when closing the dialog. Before refreshing,
download the file. To resume, reopen the same proposals with the same
quota and choose **Resume labels**. Conflicting labels are refused.

After all judgments, **Fit and export profile** downloads an EmbedAlign
direction/1 profile. The displayed agreement is in-sample. Null thresholds
indicate abstention. For validation, export labels from a separate blind
session and use EmbedAlign's calibration command with `--validation`.

## Independent review and adjudication

Give two reviewers separate copies of the same frozen direction sample.
Use separate browser profiles or separate computers so that neither
reviewer sees the other's saved project. Set the quota high enough to cover
every pair. Export labels from each reviewer.

```sh
python -m bhaashik.align.adjudicate sample.jsonl a.jsonl b.jsonl round1 --reviewers R1 R2
```

Matching IDs, tags, documents and texts are required. A disagreement
writes conflicts.jsonl, withholds labels and returns exit status 2.
A third reviewer fills in label and reason for every conflict, keeping
the original fields, reviewer order and votes intact. Allowed labels
are expected, reversed, mixed and uncertain. Use a fresh destination.

```sh
python -m bhaashik.align.adjudicate sample.jsonl a.jsonl b.jsonl round2 --reviewers R1 R2 --resolutions resolved.jsonl --judge R3
```

Keep report.json and the input files for audit. Use labels.jsonl in
EmbedAlign calibration. Reviewer identities are self-reported. Agreement
on direction alone never grants MT approval.

For sentence and word review, start with two copies of a frozen review
project. From a checkout, compare saved projects with Node 24.

```sh
node src/bhaashik/align/review/compare.mjs first.json second.json issues.json --words
```

Omit --words for translation and sentence review only. The private report
compares both judgments, text, segment origins and grouping. Word mode
includes token spans, decisions and sorted link coordinates. It flags
pending decisions, removed origins and disagreements for inspection.
Open the affected originals in a separate adjudication project, record
reasons in notes and save explicit final decisions. This report cannot
prove reviewer independence and does not replace the final review.

## Graphical adjudication

Open a fresh working copy of the original project, then select **Adjudicate**.
Choose two independently saved version 2 projects. **Compare word links**
also checks token spans, word decisions and links. Select **Compare**.
The two files must have identical originals. If the originals differ, first
check which input revision each reviewer used.

Select a difference type and use Previous or Next. Both panels show the
reviewer, note, decisions and segment texts. Word mode displays one-based
token positions and links. JSON reports retain zero-based coordinates.
**Export report** downloads all issues, including those outside the filter.
Keep reports private. **Locate in working project** opens the first matching
row in verification mode. Inspect the complete span for split or merged
items. Enter the final judgment and reason in the working project, then
save it separately. The comparison remains a snapshot of both input files.

For direction judgments, expand **Resolve direction conflicts**. Open the
conflicts.jsonl produced by the adjudication command. Choose a label and
supply a reason. Save a draft before reloading. Reopen the draft to continue.
Once every conflict has a decision and reason, export resolved.jsonl and
run the command again with the original inputs and a distinct --judge.
The CLI validates the votes, IDs and original text before producing labels.

Recovered proposals carry trace-provisional. Check the suggested original
line, method and alternative documents. Preserve the source evidence,
record the verified mapping and prepare a new revision before strict import.

## Isolate review work by frozen MT split

```sh
python -m bhaashik.align.batches plan/manifest.json batches traceable.jsonl
python -m bhaashik.align.parallel start-review batches/bho_Deva-hin_Deva/train-pending.jsonl train-review.json
```

Supply all original proposal files in plan order. Queues preserve input
order, document IDs and original evidence. The command verifies source
hashes, ID coverage and normalized document and text separation. Excluded
IDs never enter queues. The manifest records proposal warnings and hashes.

Give the training team only the train queues. Keep dev and test review
in separate sessions. Reviewers should be blind to model predictions.
Use the same starting project for each independent judgment. After
adjudication finalize each project separately. The MT frozen release
command checks the plan and original records again before any training.

## Blind comparisons of MT systems

Use predictions on the same development records from two runs. The command
matches IDs and checks source, reference, document and language identity.
It shuffles presentation order and A/B assignment reproducibly.

```sh
python -m bhaashik.align.preferences prepare first.jsonl second.jsonl blind --seed 42
python -m bhaashik.align.preferences tally blind completed.jsonl
```

Give reviewers only review.jsonl. Keep private-key.jsonl and the manifest
with the coordinator. Reviewers fill choice with A, B, tie, neither or skip
and can explain their vote in reason. Identical outputs cannot win over
one another. Keep all rows and leave the prompts unchanged. Tally each
independent review separately. System order is the original command order.
This is a JSONL workflow. Votes have no effect on corpus approvals.
