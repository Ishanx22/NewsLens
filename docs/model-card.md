# Production model card

**NewsLens release cac424340aae** serves a sigmoid-calibrated linear SVM trained on [ISOT](datasets.md). The default JSON is 1,248,432 bytes. Use it to study English news writing and classification errors. Do not use it to moderate speech, rank journalists, verify claims or make consequential decisions.

| Actual / predicted | Real | Fake |
|---|---:|---:|
| Real | 1,187 | 41 |
| Fake | 33 | 1,139 |

The SVM threshold is 0.42 before abstention. The app withholds decisions below 20 normalized words, below ten distinct known unigrams, within 0.10 of 0.50, or when threshold and majority probability disagree. It returns a diagnostic score and null confidence for abstentions. Confidence estimates similarity under the training distribution. Cross-check primary records and independent reporting.

**Failure demonstration.** In [four authored probes](../reports/probes.json), swapping Earth and Moon in a statement about orbits left the SVM score identical. An official-sounding template yielded 1.79% fake probability for either claim. An urgent sharing appeal yielded 99.998% for either. The models lack an evidence retrieval mechanism. Historical source imbalance, political vocabulary, translated text, satire and newer topics all limit transfer.

## Local explanation

For a fixed normalized TF-IDF vector x, the calibrated log odds equal the intercept plus the sum of wᵢxᵢ. With an all-zero reference, fixing absent features to zero makes every marginal contribution equal wᵢxᵢ regardless of coalition order. This gives exact interventional linear SHAP values for this feature-space game in closed form. No sampling or SHAP library is required. The values do not measure causal influence. Removing raw words changes normalization and adjacent bigrams, which is a different operation. The UI displays up to three contributions per sign, while the API returns all active features.
