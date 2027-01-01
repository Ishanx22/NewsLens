# Dataset record

NewsLens uses the University of Victoria ISOT Fake News dataset via [Clément Bisaillon’s Kaggle release](https://www.kaggle.com/datasets/clmentbisaillon/fake-and-real-news-dataset), version 1. The distributor lists [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/). Credit the dataset creators and distributor, preserve attribution, use the derived data and model artifacts here for noncommercial purposes under the same terms, and check source rights before reuse. Original publishers may retain rights to article text. We distribute numeric outputs and learned vocabulary and weights without article bodies.

The training command downloads the ZIP directly. If Kaggle challenges the request, download that version manually into `data/isot.zip`. The checksum in [data.py](../newslens/data.py) must match. The original row number is zero-based across True.csv followed by Fake.csv. Labels are 0 for real and 1 for fake.

## Attrition and sampling

| Stage | Removed | Remaining |
|---|---:|---:|
| Input | 0 | 44,898 |
| Missing or fewer than 20 normalized words | 1,180 | 43,718 |
| Identical normalized leads | 5,772 | 37,946 |
| Matching nonempty titles or near duplicates | 215 | 37,731 |
| Seeded sample for accessible retraining | 25,731 | 12,000 |

The pipeline shuffles with seed 42, strips URLs, common boilerplate, Reuters datelines and selected publisher tokens, lowercases, and retains the first 100 alphabetic English tokens of length two or greater within 12,000 characters. Numbers and non-ASCII letters lose information. A rare-token prefix index finds candidate pairs. A greedy pass drops a candidate when word-set Jaccard similarity with an accepted lead is at least 0.8. This guards against direct overlap across splits. Related stories and paraphrases can remain. Titles and dates never enter the vectorizer.

The sample has 6,140 real and 5,860 fake labels, a 1.05 to 1 ratio. No oversampling was used. Year extraction finds 575 articles from 2015, all labeled fake. For 2017, 4,824 real and 2,295 fake articles appear. Nine dates lack a four-digit year. The raw Reuters marker occurs in 6,083 real and five fake leads across the sample. Publisher identity is proxied by this marker because the files lack reliable per-row publisher metadata.

The small [headline fixture](../tests/examples.csv) exercises abstention only. [Synthetic probes](../reports/probes.json) test sensitivity outside the training style. No independent contemporary accuracy estimate is available.
