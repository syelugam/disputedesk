"""Week 13: turn labelled disputes into chat-format JSONL for supervised fine-tuning (SFT).
Train/validation split is by dispute so nothing leaks; the golden set is never used for training."""
from __future__ import annotations

import json
import random
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "data"
OUT = Path(__file__).resolve().parent / "sft"
SYSTEM = "Classify the card dispute. Reply with JSON: {\"category\": ..., \"reason_code\": ...}"


def main(val_frac: float = 0.15, seed: int = 1) -> None:
    raise NotImplementedError("w13: build SFT train/validation files in the messages format most trainers accept")


if __name__ == "__main__":
    main()
