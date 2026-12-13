"""Week 13: a classical baseline. TF-IDF + logistic regression trained on data/disputes.jsonl,
tested on the same golden set as the LLM.   pip install scikit-learn   then   python ml/baseline.py"""
from __future__ import annotations

import json
from pathlib import Path

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import classification_report, f1_score
from sklearn.pipeline import make_pipeline

DATA = Path(__file__).resolve().parent.parent / "data"


def load(name: str) -> tuple[list[str], list[str]]:
    rows = [json.loads(l) for l in open(DATA / name)]
    return [r["text"] for r in rows], [r["label"]["category"] for r in rows]


def main() -> dict:
    raise NotImplementedError("w13: train and evaluate the classical baseline")


if __name__ == "__main__":
    main()
