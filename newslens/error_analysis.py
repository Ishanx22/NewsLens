"""Describe mistakes without exporting source text."""

import json
from pathlib import Path

import pandas as pd

from .data import ingest
from .inference import load, predict


def main():
    registry, models = load()
    df = pd.read_csv("reports/heldout.csv").set_index("row")
    raw = ingest().loc[df.index]
    preds = pd.DataFrame(
        {k: df[k] >= v["threshold"] for k, v in registry["models"].items()}
    )
    name = registry["default"]
    mistakes = preds[name] != df.actual
    calls = [predict(models[name], s[:12000], name, True) for s in raw.text]
    accepted = pd.Series([r["label"] != "uncertain" for r in calls], index=df.index)
    assert (
        max(abs(r["p_fake"] - v) for r, v in zip(calls, df[name], strict=False)) < 1e-8
    )
    out = {
        "disagree": int((preds.nunique(axis=1) > 1).sum()),
        "accepted": int(accepted.sum()),
        "errors_accepted": int((accepted & mistakes).sum()),
    }
    for key, mask in [
        ("false_positive", mistakes & preds[name]),
        ("false_negative", mistakes & ~preds[name]),
        ("split_vote", preds.sum(axis=1) == 2),
    ]:
        ids = df.index[mask]
        out[key] = {
            "count": len(ids),
            "median_words": float(raw.text.loc[ids].str.split().str.len().median()),
            "examples": [],
        }
        for i in ids[:3]:
            out[key]["examples"].append(
                {
                    "row": int(i),
                    "actual": int(df.actual[i]),
                    "votes": preds.loc[i].to_dict(),
                    "terms": list(calls[df.index.get_loc(i)]["effects"])[:4],
                }
            )
    Path("reports/errors.json").write_text(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
