# Troubleshooting alignment review

Use the [manual testing checklist](manual-testing.md) to reproduce an issue with the public pilot or invented examples. Record the step ID, branch, commit, device and sanitized error. Keep detailed logs private.

Follow the [parallel workflow](PARALLEL.md) from the PyAlign environment.

| Problem | Recovery |
|---|---|
| Review UI cannot find an input | Run from the expected checkout and use absolute paths to the private JSONL and review project. Check the file is UTF-8 with one record per line. |
| Rows no longer match judgments | Restore the exact proposal version that generated the review. Check stable IDs and segment boundaries before carrying decisions forward. Keep structural corrections in a new project. |
| Export size differs from R1 | Check the frozen plan, reservations and exclusions. A new export does not recover historical membership. Verify the authorized R1 ZIP with the MT menu's verify-r1 action. |
| Reviewers disagree | Keep independent exports. Inspect the actual source, target and document context together before recording a separate adjudication. |
| Publication command rejects a file | PyAlign proposals and alignment judgments have different schemas from MT predictions and translation reviews. Use the MT dashboard analysis.json and its own matching agreement.json. |

Keep raw examples and judgments private. For GPU or evaluation problems use
the [MT recovery guide](https://github.com/bhaashik/BhaashikMTFinetuning/blob/refactor/parallel-data/docs/troubleshooting.md).
