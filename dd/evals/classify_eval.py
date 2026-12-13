"""Score the classifier on the golden set.   python -m dd.evals.classify_eval --version v1"""
from __future__ import annotations

import argparse
import json
import time

from ..classify import classify_v0, triage, triage_prompt_name
from ..config import DATA, settings
from ..llm import get_llm
from . import runlog
from .stats import bootstrap_ci, confusion, prf


def _try(fn, *args, default=None):
    """Statistics are built in Week 6; before that, report what we can."""
    try:
        return fn(*args)
    except NotImplementedError:
        return default


def load_golden() -> list[dict]:
    return [json.loads(l) for l in open(DATA / "golden_disputes.jsonl")]


def run(version: str = "v1", limit: int | None = None) -> dict:
    llm, s = get_llm("small"), settings()
    rows, gold, pred = [], [], []
    tokens_in = tokens_out = 0
    for d in load_golden()[:limit]:
        t0 = time.perf_counter()
        try:
            if version == "v0":
                cat, r = classify_v0(d["text"], llm)
                p, code, rs, conf = cat, None, [r], None
            else:
                t, rs = triage(d["text"], llm)
                p, code, conf = t.category.value, t.reason_code, t.confidence
            err = None
        except Exception as e:  # noqa: BLE001 - a failure is a data point, not a crash
            p, code, rs, conf, err = "error", None, [], None, str(e)[:200]
        tokens_in += sum(r.usage.input_tokens for r in rs)
        tokens_out += sum(r.usage.output_tokens for r in rs)
        g = d["label"]["category"]
        gold.append(g); pred.append(p)
        rows.append({"id": d["dispute_id"], "gold": g, "pred": p, "gold_code": d["label"]["reason_code"],
                     "pred_code": code, "confidence": conf, "ok": g == p, "code_ok": code == d["label"]["reason_code"] if code else None,
                     "tags": d["tags"], "latency_s": round(time.perf_counter() - t0, 3), "error": err})
    acc = [1.0 if r["ok"] else 0.0 for r in rows]
    ci = _try(bootstrap_ci, acc)
    codes = [r["code_ok"] for r in rows if r["code_ok"] is not None]
    lat = sorted(r["latency_s"] for r in rows)
    per_class = _try(prf, gold, pred, default={})
    summary = {"version": version, "prompt": "classify_v0" if version == "v0" else triage_prompt_name(), "n": len(rows), "accuracy": sum(acc) / len(acc),
               "accuracy_ci95": list(ci) if ci else "implement bootstrap_ci in week 6",
               "reason_code_accuracy": (sum(codes) / len(codes)) if codes else None,
               "macro_f1": per_class["macro"]["f1"] if per_class else "implement prf in week 6",
               "per_class": per_class,
               "confusion": {k: dict(v) for k, v in confusion(gold, pred).items()},
               "errors": sum(r["error"] is not None for r in rows),
               "p50_latency_s": lat[len(lat) // 2], "p95_latency_s": lat[int(0.95 * (len(lat) - 1))],
               "tokens_in": tokens_in, "tokens_out": tokens_out,
               "cost_usd": (tokens_in * s.price_in_per_mtok + tokens_out * s.price_out_per_mtok) / 1e6}
    summary["saved_to"] = str(runlog.save(f"classify-{version}", summary, rows))
    return summary


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--version", default="v1", choices=["v0", "v1"])
    ap.add_argument("--limit", type=int)
    a = ap.parse_args()
    s = run(a.version, a.limit)
    print(json.dumps({k: v for k, v in s.items() if k not in ("per_class", "confusion")}, indent=1))
    print("confusion (gold -> predicted):")
    for g, row in s["confusion"].items():
        print(f"  {g:18s} {row}")
