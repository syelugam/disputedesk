from pathlib import Path
import json

import pytest

pytestmark = pytest.mark.w13


def test_baseline_beats_chance():
    pytest.importorskip("sklearn")
    import ml.baseline as b

    out = b.main()
    assert out["macro_f1"] > 0.6


def test_sft_data(tmp_path, monkeypatch):
    import ml.make_sft_data as m

    monkeypatch.setattr(m, "OUT", tmp_path)
    m.main()
    row = json.loads((tmp_path / "train.jsonl").read_text().splitlines()[0])
    assert [x["role"] for x in row["messages"]] == ["system", "user", "assistant"]
    golden = {json.loads(l)["text"] for l in open(Path(__file__).resolve().parent.parent / "data" / "golden_disputes.jsonl")}
    trained = {json.loads(l)["messages"][1]["content"] for l in (tmp_path / "train.jsonl").read_text().splitlines()}
    assert not golden & trained, "golden set must never be used for training"
