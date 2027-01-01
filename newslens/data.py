"""Ingest checksum-pinned ISOT and remove overlapping leads before splitting."""

import hashlib
import re
import urllib.request
import zipfile
from collections import Counter, defaultdict
from pathlib import Path

import pandas as pd
from sklearn.model_selection import train_test_split

from .features import tokens

SEED = 42
SHA = "38bf7e046c3a59b2c746c38f2fb74f4603493c6ed9c997f2f2ddb3969705fb42"
URL = "https://www.kaggle.com/api/v1/datasets/download/clmentbisaillon/fake-and-real-news-dataset"


def ingest() -> pd.DataFrame:
    path = Path("data/isot.zip")
    path.parent.mkdir(exist_ok=True)
    if not path.exists():
        urllib.request.urlretrieve(URL, path)
    if hashlib.sha256(path.read_bytes()).hexdigest() != SHA:
        raise ValueError("Dataset checksum mismatch")
    with zipfile.ZipFile(path) as z:
        return pd.concat(
            [
                pd.read_csv(z.open(f"{name}.csv")).assign(label=i)
                for i, name in enumerate(["True", "Fake"])
            ],
            ignore_index=True,
        )


def prepare(df: pd.DataFrame, limit: int = 12000):
    if not {"text", "label", "title", "date"} <= set(df) or set(df.label) != {0, 1}:
        raise ValueError("Invalid schema or labels")
    df = df.sample(frac=1, random_state=SEED).copy()
    df["lead"] = df.text.fillna("").map(lambda s: " ".join(tokens(s[:12000])))
    valid = df[df.lead.str.count(" ") >= 19]
    unique = valid.drop_duplicates("lead")
    # Prefix filtering: sets at Jaccard >= .8 must intersect in their rarest 20% + 1.
    sets = [set(s.split()) for s in unique.lead]
    freq = Counter(w for s in sets for w in s)
    postings: dict[str, list[int]] = defaultdict(list)
    keep = []
    titles = set()
    for i, title in enumerate(unique.title.fillna("")):
        key = " ".join(tokens(title))
        if key and key in titles:
            continue
        s = sets[i]
        prefix = sorted(s, key=lambda w: (freq[w], w))[: len(s) // 5 + 1]
        if any(
            5 * len(s & sets[j]) >= 4 * len(s | sets[j])
            for w in prefix
            for j in postings[w]
        ):
            continue
        keep.append(i)
        titles.add(key)
        for w in prefix:
            postings[w].append(i)
    clean = unique.iloc[keep[:limit]].copy()
    clean["marker"] = clean.text.str.contains(r"\(Reuters\)", case=False)
    clean["year"] = clean.date.fillna("").map(
        lambda s: next(iter(re.findall(r"20\d\d", s)), "unknown")
    )
    return clean, {
        "raw": len(df),
        "short_or_missing": len(df) - len(valid),
        "exact": len(valid) - len(unique),
        "near_or_title": len(unique) - len(keep),
        "eligible": len(keep),
        "used": len(clean),
        "sha256": SHA,
        "labels": clean.label.value_counts().to_dict(),
        "years": pd.crosstab(clean.year, clean.label).to_dict(),
        "publisher": pd.crosstab(clean.marker, clean.label).to_dict(),
    }


def split(df: pd.DataFrame):
    def take(d, size):
        return train_test_split(d, test_size=size, stratify=d.label, random_state=SEED)

    train, rest = take(df, 0.4)
    val, test = take(rest, 0.5)
    cal, tune = take(val, 0.5)
    return train, cal, tune, test
