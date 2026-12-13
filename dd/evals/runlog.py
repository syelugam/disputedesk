"""Save every eval run so you can compare versions (prompt, model, code) over time."""
from __future__ import annotations

import json
import subprocess
import time
from pathlib import Path

from ..config import RUNS, settings


def git_sha() -> str:
    try:
        return subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True,
                              timeout=5).stdout.strip() or "nogit"
    except Exception:  # noqa: BLE001
        return "nogit"


def save(kind: str, summary: dict, rows: list[dict]) -> Path:
    RUNS.mkdir(exist_ok=True)
    s = settings()
    meta = {"kind": kind, "time": time.strftime("%Y-%m-%dT%H:%M:%S"), "provider": s.provider,
            "small_model": s.small_model, "large_model": s.large_model, "git": git_sha()}
    path = RUNS / f"{kind}-{time.strftime('%Y%m%d-%H%M%S')}.json"
    path.write_text(json.dumps({"meta": meta, "summary": summary, "rows": rows}, indent=1))
    return path
