"""Train, calibrate, select on validation and evaluate once on test."""

import hashlib
import json
import platform
import time
from pathlib import Path

import numpy as np
import pandas as pd
import sklearn
from scipy.special import expit
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import GridSearchCV
from sklearn.naive_bayes import MultinomialNB
from sklearn.pipeline import Pipeline
from sklearn.svm import LinearSVC

from .data import SEED, ingest, prepare, split
from .encoder import REV, embed
from .evaluation import charts, evaluate, threshold
from .inference import ROOT, score


def train_linear(name, train):
    model, param, values = {
        "logistic": (LogisticRegression(max_iter=500), "alpha", [1, 0.2]),
        "svm": (LinearSVC(random_state=SEED), "C", [0.25, 1]),
        "bayes": (MultinomialNB(), "alpha", [0.1, 1]),
    }[name]
    pipeline = Pipeline(
        [("tf", TfidfVectorizer(min_df=2, max_features=24000)), ("clf", model)]
    )
    grid = GridSearchCV(
        pipeline,
        {"tf__ngram_range": [(1, 1), (1, 2)], "clf__" + param: values},
        cv=3,
        scoring="f1_macro",
    )
    grid.fit(train.lead, train.label)
    tf, clf = grid.best_estimator_.steps
    vec = tf[1]
    fitted = clf[1]
    if name == "bayes":
        weights = np.diff(fitted.feature_log_prob_, axis=0)[0]
        bias = np.diff(fitted.class_log_prior_)[0]
    else:
        weights, bias = fitted.coef_[0], fitted.intercept_[0]
    return {
        "ngram": vec.ngram_range[1],
        "bias": bias,
        "terms": {
            k: [idf, w]
            for k, idf, w in zip(
                vec.get_feature_names_out(), vec.idf_, weights, strict=False
            )
        },
    }, dict(
        zip(
            map(str, grid.cv_results_["params"]),
            grid.cv_results_["mean_test_score"],
            strict=False,
        )
    )


def calibrate(raw, y):
    fit = LogisticRegression(alpha=0.01).fit(raw[:, None], y)
    return fit.coef_[0, 0], fit.intercept_[0]


def run(bert=True):
    df, stats = prepare(ingest())
    train, cal, val, test = split(df)
    sets = [train, cal, val, test]
    stats["splits"] = [len(d) for d in sets]
    stats["marker_test_accuracy"] = float((~test.marker == test.label).mean())
    registry = {
        "dataset": stats,
        "seed": SEED,
        "python": platform.python_version(),
        "sklearn": sklearn.__version__,
        "hashes": {},
        "models": {},
    }
    result = registry["models"]
    probs = {}
    for name in ["logistic", "svm", "bayes"] + (["bert"] if bert else []):
        print("Training", name, flush=True)
        start = time.perf_counter()
        if name == "bert":
            features = embed(pd.concat(sets).lead.tolist())
            x, a, b, _c = np.split(features, np.cumsum(stats["splits"])[:-1])
            head = LogisticRegression(alpha=0.2, max_iter=1000).fit(x, train.label)
            scale, offset = calibrate(head.decision_function(a), cal.label)
            pv = expit(head.decision_function(b) * scale + offset)
            t = threshold(val.label, pv)
            duration = time.perf_counter() - start
            before = time.perf_counter()
            p = expit(
                head.decision_function(embed(test.lead.tolist())) * scale + offset
            )
            elapsed = time.perf_counter() - before
            path = Path("data/head.json")
            path.write_text(
                json.dumps(
                    {
                        "weights": (head.coef_[0] * scale).tolist(),
                        "bias": float(head.intercept_[0] * scale + offset),
                        "threshold": t,
                        "revision": REV,
                    }
                )
            )
            size = path.stat().st_size + sum(
                f.stat().st_size for f in Path("data/bert").iterdir()
            )
            cv = {}
        else:
            model, cv = train_linear(name, train)

            def infer(d, model=model):
                return np.array([score(model, s.split())[0] for s in d.lead])

            raw = infer(cal)
            scale, offset = calibrate(np.log(raw / (1 - raw)), cal.label)
            model["bias"] = model["bias"] * scale + offset
            for pair in model["terms"].values():
                pair[1] *= scale
            pv = infer(val)
            t = model["threshold"] = threshold(val.label, pv)
            model["reference"] = np.histogram(pv, bins=10, range=(0, 1))[0].tolist()
            duration = time.perf_counter() - start
            path = ROOT / f"{name}.json"
            path.write_text(json.dumps(model, separators=(",", ":")))
            registry["hashes"][name] = hashlib.sha256(path.read_bytes()).hexdigest()
            size = path.stat().st_size
            before = time.perf_counter()
            p = infer(test)
            elapsed = time.perf_counter() - before
        probs[name] = p
        result[name] = {
            "validation": evaluate(val.label.to_numpy(), pv, t),
            "threshold": t,
            "cv": cv,
            "train_s": duration,
            "bytes": size,
            "ms": 1000 * elapsed / len(test),
        }

    def utility(name):
        entry = result[name]
        v = entry["validation"]
        return (
            0.5 * (v["macro_f1"] + v["accuracy"])
            - v["brier"]
            - 0.001 * entry["bytes"] / 1e6
            - 0.001 * entry["ms"]
        )

    registry["default"] = max(registry["hashes"], key=utility)
    out = pd.DataFrame({"row": test.index, "actual": test.label.to_numpy(), **probs})
    for name, p in probs.items():
        result[name]["test"] = evaluate(
            out.actual.to_numpy(), p, result[name]["threshold"]
        )
    registry["version"] = hashlib.sha256(
        json.dumps(registry["hashes"]).encode()
    ).hexdigest()[:12]
    (ROOT / "registry.json").write_text(json.dumps(registry, indent=2, default=float))
    Path("reports").mkdir(exist_ok=True)
    out.to_csv("reports/heldout.csv", index=False)
    charts(out.actual, probs)
