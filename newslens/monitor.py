"""Bounded process-local monitoring, without submitted text."""

from collections import Counter, deque
from threading import Lock

import numpy as np
from scipy.stats import chi2_contingency


def drift(reference: list[int], current: list[int]):
    if sum(current) < 200:
        return None
    table = np.array([reference, current])
    table = table[:, table.sum(axis=0) > 0]
    if table.shape[1] < 2:
        return None
    # Pool adjacent sparse bins until the chi-square approximation is usable.
    while True:
        test = chi2_contingency(table)
        if test.expected_freq.min() >= 5:
            break
        if table.shape[1] <= 2:
            return None
        i = int(test.expected_freq.min(axis=0).argmin())
        table[:, i - 1 if i else 1] += table[:, i]
        table = np.delete(table, i, axis=1)
    return float(test.pvalue)


class Monitor:
    def __init__(self, models):
        self.lock = Lock()
        self.models = models
        self.rows = {name: deque(maxlen=1000) for name in models}

    def record(self, result, ms):
        with self.lock:
            self.rows[result["model"]].append(
                (result["label"], result["p_fake"], ms, result["words"])
            )

    def snapshot(self):
        with self.lock:
            copies = {k: list(v) for k, v in self.rows.items()}
        result = {}
        for k, rows in copies.items():
            if not rows:
                continue
            labels, p, ms, lengths = zip(*rows, strict=False)
            hist = np.histogram(p, bins=10, range=(0, 1))[0].tolist()
            result[k] = {
                "count": len(rows),
                "labels": dict(Counter(labels)),
                "short": sum(n < 20 for n in lengths),
                "probabilities": hist,
                "confidence": np.histogram(
                    [max(v, 1 - v) for v in p], bins=5, range=(0.5, 1)
                )[0].tolist(),
                "p95_ms": float(np.percentile(ms, 95)),
                "drift_p": drift(self.models[k]["reference"], hist),
            }
        return result
