"""Run the whole pipeline on a few golden disputes and print what happened.   python scripts/demo.py"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from dd.pipeline import process  # noqa: E402
from dd.tools import APPROVALS  # noqa: E402

for line in list(open(Path(__file__).resolve().parent.parent / "data" / "golden_disputes.jsonl"))[:5]:
    d = json.loads(line)
    out = process(d)
    b = out["brief"]
    print(f"{d['dispute_id']}  gold {d['label']['reason_code']}  predicted {b['reason_code']} "
          f"(conf {b['confidence']:.2f})  human={b['needs_human']}  pii={out['pii_removed']}  "
          f"injection={len(out['injection_signals'])}")
    print("    tools:", " -> ".join(t["tool"] for t in out["agent"]["trajectory"]), f"[{out['agent']['stopped']}]")
print(f"\n{len(APPROVALS.pending())} actions waiting for a person in the approval queue.")
