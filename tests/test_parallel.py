import json
import shutil
import subprocess
from pathlib import Path
import pytest

from bhaashik.align.parallel import ingest, prepare, read_records, finalize


def test_lossless_unequal_lines_and_unicode(tmp_path):
    a = tmp_path / "a"
    b = tmp_path / "b"
    a.write_bytes("e\u0301\r\n\r\nend\r\n".encode())
    b.write_text("é\n\n", encoding="utf8")
    out = tmp_path / "out"
    ingest(a, out, kind="paired", target=b, corpus="example")
    assert (out / "originals/source").read_bytes() == a.read_bytes()
    rows = [
        json.loads(line) for line in (out / "proposals.jsonl").read_text().splitlines()
    ]
    assert len(rows) == 3
    assert rows[0]["source"] == "é"
    assert "unicode" in rows[0]["parallel"]["flags"]
    assert rows[1]["parallel"]["source"][0]["raw"] == ""
    assert rows[2]["parallel"]["target"] == []
    assert rows[2]["parallel"]["source"][0]["paragraph"] == 2
    with pytest.raises(FileExistsError):
        ingest(a, out, kind="paired", target=b, corpus="example")


def test_segment_identity_diagnostics_and_spans():
    records = [
        {
            "source": "घर। फिर?",
            "target": "a 2",
            "source_lang": "bho_Deva",
            "target_lang": "hin_Deva",
        }
    ] * 2
    a = prepare(records, "sample", "indic", language_detector=lambda text: "bho_Deva")
    info = a[0]["parallel"]
    assert {
        "segmentation",
        "duplicate",
        "numbers",
        "target-language",
        "target-script",
    } <= set(info["flags"])
    assert len(info["source"]) == 2
    for seg in info["source"]:
        assert records[0]["source"][seg["start"] : seg["end"]] == seg["raw"]
    assert info["source"][0]["id"] != a[1]["parallel"]["source"][0]["id"]
    assert (
        prepare(records, "sample", "indic")[0]["parallel"]["source"] == info["source"]
    )
    assert "id" not in records[0]


@pytest.mark.parametrize(
    "kind,text",
    [
        ("csv", '"a,b",c'),
        ("tsv", "a,b\tc"),
        ("json", '[{"source":"a,b","target":"c"}]'),
        ("jsonl", '{"source":"a,b","target":"c"}'),
        (
            "tmx",
            '<tmx><tu><tuv xml:lang="en"><seg>a,b</seg></tuv><tuv xml:lang="hi"><seg>c</seg></tuv></tu></tmx>',
        ),
        (
            "xliff",
            "<xliff><trans-unit><source>a,b</source><target>c</target></trans-unit></xliff>",
        ),
    ],
)
def test_readers(kind, text):
    assert list(read_records(text, kind, languages=["en", "hi"])) == [
        dict(source="a,b", target="c")
    ]


def test_reject_bad_data():
    for items in [
        [],
        [{}],
        [{"id": "a", "source": "x"}] * 2,
        [dict(source=3)],
        [dict(source="a", target_lang="en")],
    ]:
        with pytest.raises(ValueError):
            prepare(items, "c")


@pytest.mark.skipif(not shutil.which("node"), reason="Node needed for offline exports")
def test_headless_review_and_policy(tmp_path):
    rows = prepare(
        [
            dict(source="go", target="जा"),
            dict(source="no", target=""),
            dict(source="A", target="B"),
        ],
        "pilot",
    )
    for r in rows:
        r["parallel"].update(method="dp", score=0.8)
    rows[2]["parallel"]["flags"].append("low-score")
    src = tmp_path / "proposals.jsonl"
    src.write_text("".join(json.dumps(r) + "\n" for r in rows))
    start = Path(__file__).parents[1] / "src/bhaashik/align/review/start-review.mjs"
    for name, extra, count in [("manual", [], 0), ("assisted", ["0.75"], 1)]:
        project = tmp_path / (name + ".json")
        subprocess.run(["node", str(start), str(src), str(project), *extra], check=True)
        finalize(project, tmp_path / name)
        report = json.loads((tmp_path / name / "counts.json").read_text())
        assert (
            report["approved"] == count
            and report["unmatched"] == 1
            and report["pending"] == 3 - count
        )


def test_repeated_ordered_documents_are_flagged_without_deletion():
    from bhaashik.align.parallel import duplicate_documents

    rows = prepare(
        [
            dict(document_id=d, source=x, target=y)
            for d, x, y in [("d1", "e\u0301", "x"), ("d2", "é", "x"), ("d3", "é", "y")]
        ],
        "test",
    )
    assert duplicate_documents(rows) == [["d1", "d2"]]
    assert ["duplicate-document" in r["parallel"]["flags"] for r in rows] == [
        True,
        True,
        False,
    ]


def test_recovery_is_provisional():
    row = dict(source="a", target="b", recovery={"documents": ["doc"]})
    assert "trace-provisional" in prepare([row], "pilot")[0]["parallel"]["flags"]
