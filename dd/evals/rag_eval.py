"""Score policy Q&A: retrieval (hit@k, MRR) and answers (refusal correctness, required facts, citations).
python -m dd.evals.rag_eval [--mode hybrid|dense|lexical] [--judge]"""
from __future__ import annotations

import argparse
import json

from ..config import DATA
from ..llm import get_llm
from ..rag import answer, index
from . import runlog
from .judge import judge_faithfulness


def load() -> list[dict]:
    return [json.loads(l) for l in open(DATA / "golden_policy_qa.jsonl")]


def retrieval_metrics(mode: str = "hybrid", k: int = 4) -> dict:
    raise NotImplementedError("w04: retrieval metrics - hit@k and MRR against the expected source document")


def run(mode: str = "hybrid", use_judge: bool = False) -> dict:
    llm = get_llm("large")
    rows = []
    for item in load():
        a = answer(item["q"], llm, min_score_mode=mode)
        answerable = item["source"] is not None
        row = {"q": item["q"], "answer": a.text, "refused": a.refused, "answerable": answerable,
               "cited": [c.source for c in a.sources]}
        row["refusal_ok"] = a.refused != answerable
        row["facts_ok"] = (not answerable) or (not a.refused and all(f.lower() in a.text.lower()
                                                                     for f in item["must_include"]))
        row["citation_ok"] = (not answerable) or (item["source"] in row["cited"])
        if use_judge and not a.refused:
            row["faithful"] = judge_faithfulness(item["q"], a.text, a.retrieved)
        rows.append(row)
    n = len(rows)
    summary = {**retrieval_metrics(mode), "refusal_accuracy": sum(r["refusal_ok"] for r in rows) / n,
               "fact_recall": sum(r["facts_ok"] for r in rows) / n,
               "citation_accuracy": sum(r["citation_ok"] for r in rows) / n}
    if use_judge:
        judged = [r["faithful"]["score"] for r in rows if "faithful" in r]
        summary["faithfulness"] = sum(judged) / max(1, len(judged))
    summary["saved_to"] = str(runlog.save(f"rag-{mode}", summary, rows))
    return summary


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", default="hybrid", choices=["hybrid", "dense", "lexical"])
    ap.add_argument("--judge", action="store_true")
    a = ap.parse_args()
    print(json.dumps(run(a.mode, a.judge), indent=1))
