"""Held-out binary metrics and uncertainty."""

import numpy as np
from sklearn import metrics as m
from sklearn.calibration import calibration_curve


def threshold(y, p):
    return float(
        max(
            np.linspace(0.4, 0.6, 41),
            key=lambda t: (m.f1_score(y, p >= t, average="macro"), -abs(t - 0.5)),
        )
    )


def evaluate(y, p, t):
    pred = p >= t
    correct = pred == y
    rng = np.random.default_rng(42)
    return {
        "accuracy": float(correct.mean()),
        "accuracy_ci": np.quantile(
            rng.choice(correct, (1000, len(y))).mean(axis=1), [0.025, 0.975]
        ).tolist(),
        "precision": m.precision_score(y, pred, zero_division=0),
        "recall": m.recall_score(y, pred),
        "f1": m.f1_score(y, pred),
        "macro_f1": m.f1_score(y, pred, average="macro"),
        "auc": m.roc_auc_score(y, p),
        "brier": m.brier_score_loss(y, p),
        "matrix": m.confusion_matrix(y, pred).tolist(),
    }


def charts(y, probs):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, (left, right) = plt.subplots(1, 2, figsize=(10, 4), layout="constrained")
    for name, p in probs.items():
        precision, recall, _ = m.precision_recall_curve(y, p)
        left.plot(recall, precision, label=name)
        actual, mean = calibration_curve(y, p, n_bins=10, strategy="uniform")
        right.plot(mean, actual, "o-", label=name)
    right.plot([0, 1], [0, 1], "k:")
    left.set(xlabel="Recall", ylabel="Precision", title="Fake class")
    right.set(
        xlabel="Mean probability", ylabel="Observed fraction", title="Calibration"
    )
    for ax in (left, right):
        ax.legend()
    fig.savefig("reports/curves.png", dpi=150)
    plt.close(fig)
