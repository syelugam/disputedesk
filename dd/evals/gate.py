"""CI gate (week 6): fail the build when quality drops below the agreed thresholds.
python -m dd.evals.gate   (exit code 1 on failure)"""
from __future__ import annotations

import json
import sys
from pathlib import Path

from . import agent_eval, classify_eval, rag_eval

from ..config import settings

ALL = json.loads((Path(__file__).parent / "thresholds.json").read_text())
TH = ALL["fake" if settings().provider == "fake" else "real"]


def check(name: str, summary: dict, th: dict) -> list[str]:
    raise NotImplementedError("w06: compare each metric with its threshold")


def main() -> int:
    fails = check("classify_v1", classify_eval.run("v1"), TH["classify_v1"])
    fails += check("rag", rag_eval.run(), TH["rag"])
    try:
        fails += check("agent", agent_eval.run(trials=2, limit=8), TH["agent"])
    except NotImplementedError:
        print("agent gate skipped: the agent is built in week 7")
    print("\n".join(fails) if fails else "All quality gates passed.")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
