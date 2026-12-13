"""Small, dependency-free statistics for evals (week 6)."""
from __future__ import annotations

import random
from collections import Counter


def prf(gold: list[str], pred: list[str]) -> dict[str, dict[str, float]]:
    """Per-class precision, recall, F1 and support, plus macro averages."""
    raise NotImplementedError("w06: precision / recall / F1 per class and macro average")


def confusion(gold: list[str], pred: list[str]) -> dict[str, Counter]:
    m: dict[str, Counter] = {}
    for g, p in zip(gold, pred):
        m.setdefault(g, Counter())[p] += 1
    return m


def bootstrap_ci(values: list[float], n: int = 2000, alpha: float = 0.05, seed: int = 0) -> tuple[float, float]:
    """Percentile bootstrap confidence interval for a mean (e.g. accuracy over 0/1 values)."""
    raise NotImplementedError("w06: bootstrap confidence interval")


def paired_bootstrap_diff(a: list[float], b: list[float], n: int = 2000, seed: int = 0) -> tuple[float, float, float]:
    """Mean difference b - a on the same items, with a 95% CI. If the CI excludes 0 the change is real."""
    r = random.Random(seed)
    k = len(a)
    diffs = sorted(sum(b[i] - a[i] for i in (r.randrange(k) for _ in range(k))) / k for _ in range(n))
    return sum(y - x for x, y in zip(a, b)) / k, diffs[int(0.025 * n)], diffs[int(0.975 * n) - 1]


def cohen_kappa(a: list[str], b: list[str]) -> float:
    """Agreement between two raters beyond chance (use it to calibrate an LLM judge against your labels)."""
    raise NotImplementedError("w06: Cohen's kappa")


def pass_hat_k(successes: list[bool], k: int) -> float:
    """pass^k (tau-bench): probability that k independent tries ALL succeed, estimated from n >= k trials
    per task as C(c, k) / C(n, k) where c is the number of successes."""
    from math import comb

    n, c = len(successes), sum(successes)
    return comb(c, k) / comb(n, k) if n >= k else float("nan")


def pass_at_k(successes: list[bool], k: int) -> float:
    """pass@k: probability that at least one of k tries succeeds: 1 - C(n - c, k) / C(n, k)."""
    from math import comb

    n, c = len(successes), sum(successes)
    return 1 - comb(n - c, k) / comb(n, k) if n >= k else float("nan")
