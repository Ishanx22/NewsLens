# NewsLens 1.0 verification report

The local implementation combines a Python training and evaluation CLI, three portable calibrated classifiers, a research-only transformer, a FastAPI service and a responsive dashboard. The browser can also run entirely against static model files. The [architecture](architecture.md) and [deployment guide](deployment.md) cover both modes.

## Evidence

- [Experiment registry](../newslens/static/registry.json) and [held-out comparison](experiments.md) record SVM accuracy of 96.92%, logistic regression 96.79%, multinomial Bayes 93.96% and frozen Tiny BERT 90.67% on 2,400 leads. The default SVM achieved 0.9692 macro F1 and 0.0215 Brier score.
- [Local benchmark](benchmarks.md) measured 0.075 ms median in-process scoring, 1.531 ms per 20-document batch and 1.663 ms per HTTP prediction. Eight concurrent clients recorded 13.093 ms P95.
- 33 Python and three Node tests passed. Browser smoke tests covered desktop and mobile viewport sizes, comparison, HTML escaping, the matrix and CSV workflows. Ruff, mypy, Python builds, container builds, readiness and prediction checks passed locally.
- [Security review](testing.md) found no known issues in the pinned serving dependency audit. The credential scan flagged dataset and model digests and the encoder revision. No credentials were identified. The development-only Pillow advisory remains open.
- [Repository](https://github.com/Ishanx22/fake-news-detector) is the intended release destination. Local checks do not establish a successful hosted workflow or public deployment.

## Scope limits

The [publisher shortcut](datasets.md) achieved 99.58% test accuracy. A random historical split cannot establish modern fact-checking ability. No independently labeled external corpus was evaluated. The [synthetic stress test](../reports/probes.json) shows strong sensitivity to style. Monitoring detects score shifts without verified outcomes. Check the noncommercial dataset terms before reuse.

## Resume bullets for Python roles

- Built a FastAPI inference service with seven typed health, registry, monitoring and prediction routes, bounded batch processing and startup integrity checks for three model artifacts.
- Benchmarked a Docker-ready Python classifier on Apple M4 at 1.66 ms median loopback HTTP latency and 13.09 ms P95 across 200 requests with eight concurrent client threads.
- Implemented 33 pytest cases and three JavaScript tests covering data validation, inference consistency, API limits, explanations, drift and browser scoring parity.

## Resume bullets for AI and ML roles

- Prepared 12,000 ISOT leads from 44,898 records using checksum validation, text normalization and Jaccard-based near-duplicate filtering before stratified splitting.
- Compared four classifiers including frozen Tiny BERT and selected a calibrated linear SVM achieving 0.9692 macro F1 and 0.0215 Brier score on 2,400 held-out ISOT leads.
- Implemented exact linear feature attributions and confidence-based abstention that withheld 42 test predictions, capturing 24 of the SVM’s 74 errors.
