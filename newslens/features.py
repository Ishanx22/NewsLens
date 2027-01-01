"""Shared news lead representation."""

import itertools
import re
from collections import Counter

LIMIT = 100


def tokens(text: str) -> list[str]:
    text = re.sub(r"https?://\S+|www\.\S+", " ", text.lower())
    text = re.sub(r"^.{0,90}?\(reuters\)\s*[-–—]?", " ", text)
    text = re.sub(
        r"\b(reuters|via|getty images|featured image|read more|follow us|click here|associated press|twitter|facebook|video)\b",
        " ",
        text,
    )
    return re.findall("[a-z]{2,}", text)[:LIMIT]


def counts(words: list[str], n: int) -> Counter[str]:
    result = Counter(words)
    if n == 2:
        result.update(a + " " + b for a, b in itertools.pairwise(words))
    return result
