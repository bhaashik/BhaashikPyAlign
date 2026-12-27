from bhaashik.align.batches import batches
from bhaashik.align.parallel import prepare, write_lines, digest
import pytest, json


def test_queues(tmp_path):
    path = tmp_path / "data"
    plan = tmp_path / "plan"
    rows = prepare(
        [
            dict(
                id=str(i),
                source=f"a{i}",
                target=f"b{i}",
                document_id=str(i),
                source_lang="mai_Deva",
                target_lang="hin_Deva",
            )
            for i in range(4)
        ],
        "test",
    )
    write_lines(path, rows)
    data = dict(
        format="bhaashik.release/1",
        mode="plan",
        sources=[digest(path.read_bytes())],
        assignments=dict(train=["0"], dev=["1"], test=["2"]),
        excluded_ids=["3"],
    )
    plan.write_text(json.dumps(data))
    assert len(batches(plan, [path], tmp_path / "ok")) == 3
    data["assignments"]["dev"].append("0")
    plan.write_text(json.dumps(data))
    with pytest.raises(ValueError):
        batches(plan, [path], tmp_path / "blocked")
    data["assignments"]["dev"].pop()
    plan.write_text(json.dumps(data))
    path.write_text("changed")
    with pytest.raises(ValueError):
        batches(plan, [path], tmp_path / "blocked")
