import json
import math

import pandas as pd
import pytest

from newslens.data import prepare, split
from newslens.features import counts, tokens
from newslens.inference import NAMES, ROOT, load, predict, score
from newslens.monitor import Monitor, drift
from newslens.train import train_linear


def test_tokens():
    assert tokens(
        "ROME (Reuters) - Read More Mayor https://example.org says VIA video"
    ) == ["mayor", "says"]
    assert len(tokens("word " * 200)) == 100
    assert counts(["no", "no", "no"], 2)["no no"] == 2


def test_schema():
    with pytest.raises(ValueError):
        prepare(pd.DataFrame())


def test_duplicates():
    lead = "the mayor said city news and state officials will work together for people on both sides of this important public issue"
    frame = pd.DataFrame(
        {
            "title": ["one", "two", "three", "four", "five"],
            "text": [lead, lead, lead + " today", None, "country " * 25],
            "date": ["2016"] * 5,
            "label": [0, 0, 0, 1, 1],
        }
    )
    clean, stats = prepare(frame)
    assert len(clean) == 2
    assert stats["exact"] == stats["short_or_missing"] == stats["near_or_title"] == 1


def test_partition():
    frame = pd.DataFrame({"label": [0, 1] * 50})
    parts = split(frame)
    assert [len(x) for x in parts] == [60, 10, 10, 20]
    assert pd.concat(parts).index.is_unique
    assert pd.concat(parts).equals(pd.concat(split(frame)))


@pytest.mark.parametrize("name", NAMES)
def test_fit(name):
    frame = pd.DataFrame(
        {
            "lead": ["officials announce policy", "shocking claim today"] * 12,
            "label": [0, 1] * 12,
        }
    )
    model, cv = train_linear(name, frame)
    model = json.loads(json.dumps(model))
    assert len(cv) == 4
    assert score(model, ["officials"])[0] < score(model, ["shocking"])[0]


def test_corrupt(tmp_path):
    (tmp_path / "registry.json").write_bytes((ROOT / "registry.json").read_bytes())
    (tmp_path / "logistic.json").write_bytes(b"{}")
    with pytest.raises(ValueError, match="checksum"):
        load(tmp_path)


@pytest.mark.parametrize("name", NAMES)
def test_additivity(name):
    _, models = load()
    r = predict(
        models[name],
        "the government said on monday the state would review a plan",
        name,
        True,
    )
    assert r["effects"]
    assert math.log(r["p_fake"] / (1 - r["p_fake"])) == pytest.approx(
        r["baseline"] + sum(r["effects"].values())
    )


def test_abstain():
    _, models = load()
    for text in pd.read_csv("tests/examples.csv").text:
        assert predict(models["svm"], text, "svm")["confidence"] is None


def test_drift():
    assert drift([100, 100], [4, 6]) is None
    assert drift([100, 100], [180, 20]) < 0.001
    assert drift([100, 100], [100, 100]) == 1


def test_monitor():
    m = Monitor({"svm": {"reference": [20] * 10}})
    for _ in range(1010):
        m.record({"model": "svm", "p_fake": 0.5, "label": "uncertain", "words": 5}, 2)
    assert m.snapshot()["svm"]["short"] == 1000


def test_sparse_bins():
    assert drift([100, 1, 100], [175, 0, 25]) < 0.001
