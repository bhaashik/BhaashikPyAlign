import pytest
from bhaashik.align.adjudicate import reconcile


def test_reconcile():
    row = dict(
        id="x", document_id="d", source="a", target="b", source_lang="bho", target_lang="hin"
    )
    sample = {"x": row}
    a = {"x": dict(row, label="expected")}
    b = {"x": dict(row, label="reversed")}
    names = ["A", "B"]
    assert reconcile(sample, a, a, names)[1][0]["label"] == "expected"
    conflicts, final, _ = reconcile(sample, a, b, names)
    assert not final
    decision = {"x": dict(conflicts[0], label="uncertain", reason="Insufficient context")}
    assert reconcile(sample, a, b, names, decision, "C")[1][0]["adjudicator"] == "C"
    for args in [
        (a, b, names, decision, "A"),
        (a, a, names, decision, "C"),
        (a, {}, names),
        (a, b, ["A", " a "]),
        (a, {"x": dict(b["x"], source="changed")}, names),
    ]:
        with pytest.raises(ValueError):
            reconcile(sample, *args)
