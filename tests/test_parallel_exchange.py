"""Set both checkout paths to exercise all three repositories through files."""

import os
from pathlib import Path
import shutil
import subprocess
import sys

import pytest

from bhaashik.align.parallel import finalize, ingest


def test_parallel_exchange(tmp_path):
    embed = os.getenv("EMBEDALIGN_SRC")
    mt = os.getenv("MTFINETUNING_SRC")
    if not (embed and mt and shutil.which("node")):
        pytest.skip("Set EMBEDALIGN_SRC and MTFINETUNING_SRC and install Node")
    root = Path(__file__).resolve().parents[1]
    ingest(
        root / "examples/parallel/pilot.jsonl",
        tmp_path / "input",
        corpus="pilot",
        segmentation="indic",
        defaults=dict(source_lang="bho_Deva", target_lang="hin_Deva"),
    )
    subprocess.run(
        [
            sys.executable,
            "-m",
            "bilingual_embeddings.corpus_repair.proposals",
            "input/proposals.jsonl",
            "dp.jsonl",
            "--method",
            "dp",
        ],
        env={**os.environ, "PYTHONPATH": embed},
        cwd=tmp_path,
        check=True,
    )
    subprocess.run(
        ["node", "--input-type=module", "-", str(root)],
        input="""
      import {readFileSync,writeFileSync} from 'node:fs'
      import assert from 'node:assert/strict'
      const {parse,change}=await import(process.argv[2]+'/src/bhaashik/align/review/model.mjs')
      const p=parse(readFileSync("dp.jsonl","utf8"))
      assert.equal(p.rows.length,5)
      assert.equal(p.rows[1].target.length,2)
      assert.equal(p.rows[4].target.length,0)
      assert.equal(p.rows[1].target[1].id,p.originals[1].parallel.target[1].id)
      assert.ok(p.originals[2].parallel.flags.includes("duplicate"))
      for(const [i,status] of ["Approved","Rejected","Flagged","Approved"].entries()){
        for(const level of ["translation","sentence"])
          change(p,i,"Decide","test",{level,status},"verify")
      }
      writeFileSync("review.json",JSON.stringify(p))
    """,
        text=True,
        cwd=tmp_path,
        check=True,
    )
    finalize(tmp_path / "review.json", tmp_path / "release")
    subprocess.run(
        [sys.executable, "-m", "bhaashik.review_import", "release", "--output", "train.jsonl"],
        cwd=tmp_path,
        env={**os.environ, "PYTHONPATH": mt},
        check=True,
    )
    assert len((tmp_path / "train.jsonl").read_text(encoding="utf8").splitlines()) == 2
