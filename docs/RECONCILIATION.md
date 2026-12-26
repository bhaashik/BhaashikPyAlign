# PyAlign integration candidate

The two parents are main at 09daab2 and codex/cleanup-cli-surface at 1364f13.
The working target for interoperability is BhaashikEmbedAlign fbba3d0.
Version 1.1.0rc1 designates this candidate only. No release is implied.

## Manual review UI decision

The existing Django plugin exposes a dashboard, overview, sample alignment
and corpus previews. These are read-only. Preview data may be a packaged
example when Git LFS data is unavailable. There is no durable edit workflow.

| Location | Benefit | Cost |
| --- | --- | --- |
| Separate application | Independent release and access control for multi-project teams | Another deployment, data adapter and compatibility matrix |
| BhaashikKit | Central project and dataset selection | Standalone reviewers would depend on the host, and its release cycle would govern alignment changes |
| Optional PyAlign module (recommended) | Reuses the existing web mount, alignment types, validation and file adapters | PyAlign must maintain a small review API and optional web tests |

Keep edits independent of Django. A future review module should read stable
pair and segment IDs, store corrections separately from original text and
proposed links, and record reviewer, version and decision. Editing tokens
must invalidate or explicitly remap affected links. Require a saved, reopened
and re-exported example with unequal lengths, repeated words, NULL links and
a rejected pair before trusting bulk export. Keep the reviewer optional for CLI
and model users. The Kit registry can launch the same module through its
existing align project. Revisit a separate application if shared queues,
permissions and adjudication across tools become operational requirements.

## Compatibility boundaries

* Use `bhaashik.align` in new code. The old word, dto, utils and preprocessing
  paths forward to the canonical classes. Package-root imports are a transition
  aid when PyAlign supplies the root initializer. Another installed distribution
  may supply it first. Prefer isolated environments until the shared root has
  a single ownership policy.
* The installed commands `bhaashik-align`, `bhaashik-pyalign` and
  `bhaashik-py-align` share the module CLI. Kit owns `bk-align`.
* The tokenizing pipeline and API share a word alignment engine. The legacy
  pipeline retains its separate file naming, directory traversal and CLI.
  Positional callers retain the original constructor order.
* Native fast_align, awesome-align and HF wrappers retain their historical
  zero-based source and one-based target representation. The transformer
  checkpoint backend uses EmbedAlign A3, where line 2 holds target tokens,
  and line 3 holds NULL followed by source tokens. Use
  `bhaashik.align.formats.links.from_pharaoh` and `to_pharaoh` for this
  explicit-NULL format. Never infer orientation from an .A3.final suffix.
  Raw links use zero-based source and target positions. The symmetrizer
  reverses backward coordinates internally. The existing final union policy
  is unchanged.
* Supply a trusted NMT checkpoint and alignment layer for the transformer
  backend. The default layer path is alignment_layer.pt in the checkpoint.
  No checkpoint is required to inspect alignment files.
* Historical setup instructions in HANDOFF.md predate this layout. Use the
  root pyproject.toml. The two existing Pages workflows are preserved.
  Review overlapping deployment triggers and the static workflow's repository
  upload scope before merging. Resolve the MIT metadata versus Apache-2.0
  LICENSE discrepancy with the maintainer before distribution.

## Reproduction

Use Python 3.12. Compare the two original revisions in isolated checkouts.
In the integration checkout run the following with test dependencies installed.

```sh
python -m pip install -e '.[dev,web,scripts]'
python -m pytest -q tests
python -m build
```

For integration tests, install EmbedAlign's alignment dependencies including
Torch and Transformers. Put the integration source first for root-level
compatibility tests. Set EMBED to the EmbedAlign checkout.

```sh
export PYTHONPATH="$PWD/src:$EMBED/src"
HF_HUB_OFFLINE=1 OMP_NUM_THREADS=1 python -m pytest -q tests
python -m pytest -o addopts= -q "$EMBED/tests/test_null_alignment.py" \
    "$EMBED/tests/test_alignment.py" "$EMBED/tests/test_training_workflow.py"
```

The two EmbedAlign-specific tests in test_reconciled.py skip in the minimal
environment. In a combined environment ensure both execute. The CPU test
creates a tiny random encoder-decoder and alignment layer on disk and reloads
them through the real backend. This exercises serialization and inference,
without assessing linguistic accuracy. The original main suite can be run
separately by pointing pytest at its tests directory with the integrated
source on PYTHONPATH.

At the reviewed EmbedAlign revision, core/pipeline.py imports
bilingual_embeddings.data.loaders, which is absent from that checkout.
The core_pipeline_importable test fails even with PyAlign excluded.
Do not mask that failure with a stub. Restore the missing dependency in
EmbedAlign separately. Production models, GPU profiles, fully materialized
LFS corpora and external SSF installations still require acceptance testing.
