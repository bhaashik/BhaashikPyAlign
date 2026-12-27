import json
import pytest
from bhaashik.align.direction_review import review


def test_blind_sample(tmp_path):
    row = dict(
        id="a",
        document_id="d",
        source="x",
        target="y",
        source_lang="bho",
        target_lang="hin",
        parallel={"prediction": "secret"},
    )
    answers = iter(["bad", "r", "q"])

    def ask(prompt):
        assert "secret" not in prompt
        return next(answers)

    out = tmp_path / "labels"
    review([row, dict(row, id="b", source_lang="mai")], out, ask=ask)
    result = json.loads(out.read_text())
    assert result["label"] == "reversed" and "parallel" not in result
    with pytest.raises(FileExistsError):
        review([], out)
    with pytest.raises(ValueError):
        review([row, row], out)
