import pytest

from dd.evals.gate import check
from dd.evals.stats import bootstrap_ci, cohen_kappa, pass_at_k, pass_hat_k, prf

pytestmark = pytest.mark.w06


def test_prf():
    m = prf(["a", "a", "b", "b"], ["a", "b", "b", "b"])
    assert m["a"]["precision"] == 1.0 and m["a"]["recall"] == 0.5
    assert abs(m["b"]["precision"] - 2 / 3) < 1e-9 and m["b"]["recall"] == 1.0


def test_bootstrap_ci_contains_mean():
    vals = [1.0] * 80 + [0.0] * 20
    lo, hi = bootstrap_ci(vals)
    assert lo < 0.8 < hi and hi - lo < 0.2


def test_kappa():
    assert cohen_kappa(["y", "n", "y", "n"], ["y", "n", "y", "n"]) == 1.0
    assert abs(cohen_kappa(["y", "y", "n", "n"], ["y", "n", "y", "n"])) < 1e-9


def test_pass_metrics():
    s = [True, True, False, True]
    assert pass_at_k(s, 2) == 1.0
    assert abs(pass_hat_k(s, 2) - 3 / 6) < 1e-9


def test_gate_check():
    assert check("x", {"accuracy": 0.9, "errors": 0}, {"accuracy": 0.85, "max_errors": 0}) == []
    fails = check("x", {"accuracy": 0.8, "errors": 2}, {"accuracy": 0.85, "max_errors": 0})
    assert len(fails) == 2


def test_judge_parses_and_fails_closed():
    from dd.evals.judge import judge_faithfulness
    from dd.fake import FakeLLM
    from dd.llm import LLMResponse
    from dd.retrieve import Chunk

    ch = [Chunk("a#0", "a.md", "A", "Debit disputes are decided within 10 business days.")]
    ok = judge_faithfulness("q", "10 business days [1]", ch, FakeLLM(script=[LLMResponse('{"score": 1, "reason": "ok"}')]))
    assert ok == {"score": 1, "reason": "ok"}
    bad = judge_faithfulness("q", "x", ch, FakeLLM(script=[LLMResponse("Looks fine to me!")]))
    assert bad["score"] == 0 and "not parseable" in bad["reason"]
