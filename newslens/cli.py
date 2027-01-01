"""Commands for developers and offline inference."""

import argparse
import json

from .inference import NAMES, load, predict


def main():
    parser = argparse.ArgumentParser(prog="newslens")
    sub = parser.add_subparsers(dest="action", required=True)
    sub.add_parser("train").add_argument("--linear-only", action="store_true")
    sub.add_parser("evaluate")
    cmd = sub.add_parser("predict")
    cmd.add_argument("text")
    cmd.add_argument("--model", choices=NAMES)
    args = parser.parse_args()
    if args.action == "train":
        from .train import run

        run(not args.linear_only)
        return
    registry, models = load()
    if args.action == "predict":
        model = args.model or registry["default"]
        print(
            json.dumps(predict(models[model], args.text[:12000], model, True), indent=2)
        )
    else:
        import numpy as np
        import pandas as pd

        from .evaluation import charts, evaluate

        df = pd.read_csv("reports/heldout.csv")
        probs = {}
        for name, entry in registry["models"].items():
            probs[name] = df[name].to_numpy()
            measured = evaluate(df.actual.to_numpy(), probs[name], entry["threshold"])
            for k, v in measured.items():
                if not np.allclose(entry["test"][k], v):
                    raise ValueError(f"{name} {k} mismatch")
            print(name, measured)
        charts(df.actual, probs)


if __name__ == "__main__":
    main()
