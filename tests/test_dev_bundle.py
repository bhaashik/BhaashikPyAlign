import hashlib, json, zipfile
import pytest
from bhaashik.align.dev_bundle import export


def test_export(tmp_path):
    hashes = {}
    for src in ("bho_Deva", "mai_Deva", "mag_Deva"):
        name = src + "-hin_Deva/dev-pending.jsonl"
        path = tmp_path / name
        path.parent.mkdir()
        path.write_text(
            json.dumps(
                dict(
                    id=src,
                    source="x",
                    target="y",
                    document_id="d",
                    source_lang=src,
                    target_lang="hin_Deva",
                    provenance="PRIVATE",
                    parallel=dict(flags=[], direction=dict(label="ok", note="PRIVATE")),
                )
            )
        )
        hashes[name] = hashlib.sha256(path.read_bytes()).hexdigest()
    (tmp_path / "test.jsonl").write_text("PRIVATE")
    (tmp_path / "manifest.json").write_text(
        json.dumps(
            dict(format="bhaashik.review-batches/1", plan_sha256="abc", sha256=hashes)
        )
    )
    a, b = tmp_path / "a.zip", tmp_path / "b.zip"
    export(tmp_path, a)
    export(tmp_path, b)
    assert a.read_bytes() == b.read_bytes()
    with zipfile.ZipFile(a) as z:
        assert set(z.namelist()) == set(hashes) | {"manifest.json"}
        assert all(b"PRIVATE" not in z.read(n) for n in z.namelist())
    with pytest.raises(FileExistsError):
        export(tmp_path, a)
    path.write_text("changed")
    with pytest.raises(ValueError):
        export(tmp_path, tmp_path / "c.zip")
