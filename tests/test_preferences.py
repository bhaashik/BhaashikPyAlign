from bhaashik.align.preferences import prepare, tally
from bhaashik.align.parallel import write_lines
import pytest, json


def test_pairing(tmp_path):
    a, b, out = [tmp_path / k for k in ("a", "b", "out")]
    r = dict(
        id="x",
        document_id="doc",
        source="a",
        target="b",
        source_lang="mai_Deva",
        target_lang="hin_Deva",
        prediction="first",
    )
    write_lines(a, [r])
    write_lines(b, [dict(r, prediction="second")])
    prepare(a, b, out)
    item = json.loads((out / "review.jsonl").read_text())
    assert "target" not in item and "origin" not in item
    item["choice"] = "A" if item["A"] == "first" else "B"
    votes = tmp_path / "votes"
    write_lines(votes, [item])
    assert tally(out, votes)["counts"] == {"first": 1}
    votes.write_text(json.dumps(dict(item, source="altered")))
    with pytest.raises(ValueError):
        tally(out, votes)
    b.write_text(json.dumps(dict(r, target="changed")))
    with pytest.raises(ValueError):
        prepare(a, b, tmp_path / "other")
