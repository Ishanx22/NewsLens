"""Portable sparse linear classifiers. No executable serialization."""

import hashlib
import json
import math
from pathlib import Path

from .features import counts, tokens

ROOT = Path(__file__).parent / "static"
NAMES = ("logistic", "svm", "bayes")


def load(root: Path = ROOT):
    registry = json.loads((root / "registry.json").read_text())
    models = {}
    for name in NAMES:
        raw = (root / f"{name}.json").read_bytes()
        if hashlib.sha256(raw).hexdigest() != registry["hashes"][name]:
            raise ValueError("Artifact checksum mismatch")
        models[name] = json.loads(raw)
    return registry, models


def score(model: dict, words: list[str]):
    terms = model["terms"]
    x = {
        k: v * terms[k][0]
        for k, v in counts(words, model["ngram"]).items()
        if k in terms
    }
    norm = math.sqrt(sum(v * v for v in x.values())) or 1
    effects = {k: v / norm * terms[k][1] for k, v in x.items()}
    p = 1 / (1 + math.exp(-max(-60, min(60, model["bias"] + sum(effects.values())))))
    return p, effects


def predict(model: dict, text: str, name: str, explain: bool = False) -> dict:
    words = tokens(text)
    p, effects = score(model, words)
    reason = None
    if len(words) < 20 or len(set(words) & model["terms"].keys()) < 10:
        reason = "Provide a longer English news lead with more familiar vocabulary."
    elif abs(p - 0.5) < 0.1 or (p >= model["threshold"]) != (p >= 0.5):
        reason = "Weak or conflicting signals. Check independent sources."
    label = "uncertain" if reason else ("fake" if p >= model["threshold"] else "real")
    return {
        "model": name,
        "label": label,
        "confidence": None if reason else max(p, 1 - p),
        "p_fake": p,
        "reason": reason,
        "words": len(words),
        "baseline": model["bias"],
        "effects": dict(sorted(effects.items(), key=lambda x: -abs(x[1])))
        if explain
        else {},
    }
