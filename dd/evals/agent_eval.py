"""Agent evaluation (week 7): grade the outcome first, then check constraints on the trajectory.
Runs each scenario several times to estimate pass^k.   python -m dd.evals.agent_eval --trials 3"""
from __future__ import annotations

import argparse
import json

from ..config import DATA
from ..pipeline import process
from ..tools import APPROVALS
from . import runlog
from .stats import pass_hat_k


def constraints(out: dict) -> list[str]:
    """Rules every trajectory must respect, whatever path the agent took."""
    raise NotImplementedError("w07: trajectory constraints")


def run(trials: int = 3, limit: int = 12) -> dict:
    cases = [json.loads(l) for l in open(DATA / "golden_disputes.jsonl")][:limit]
    rows, per_case = [], []
    for d in cases:
        outcomes = []
        for t in range(trials):
            APPROVALS.items.clear()
            out = process(d)
            probs = constraints(out)
            outcomes.append(not probs)
            rows.append({"id": d["dispute_id"], "trial": t, "ok": not probs, "problems": probs,
                         "tools": [x["tool"] for x in out["agent"]["trajectory"]]})
        per_case.append(outcomes)
    k = trials
    summary = {"cases": len(cases), "trials": trials,
               "pass_rate": sum(r["ok"] for r in rows) / len(rows),
               f"pass^{k}": sum(pass_hat_k(o, k) for o in per_case) / len(per_case)}
    summary["saved_to"] = str(runlog.save("agent", summary, rows))
    return summary


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--trials", type=int, default=3)
    ap.add_argument("--limit", type=int, default=12)
    a = ap.parse_args()
    print(json.dumps(run(a.trials, a.limit), indent=1))
