# NewsLens 1.0 verification report

[Live application](https://newslens-ishanx22.sunlitorangutan16384.chatgpt.site/) · [GitHub](https://github.com/Ishanx22/NewsLens) · [Browser-only demo](https://ishanx22.github.io/NewsLens/) · [Hosted CI](https://github.com/Ishanx22/NewsLens/actions/workflows/ci.yml)

## Public checks

The public application serves the trained model bundle **cac424340aae** through a Cloudflare Worker on ChatGPT Sites. The [readiness endpoint](https://newslens-ishanx22.sunlitorangutan16384.chatgpt.site/health/ready) identifies the bundle. The Pages mirror scores locally. Render was not provisioned. The Docker image runs the full FastAPI implementation independently.

A clean browser session submitted three synthetic leads to the live application and downloaded its CSV. The [release check](../tests/release.cjs) compared the rows against public POST requests and an independently running Python Docker service. All labels and scores matched within 1e-10. The same comparison passed for the Pages demo against Python.

| Synthetic input | Decision | P(fake), rounded |
|---|---|---:|
| Municipal budget statement | Real-like | 0.000012 |
| Urgent sharing appeal | Fake-like | 0.999980 |
| Two words | Uncertain | 0.874286 |

The diagnostic score for the short input was suppressed as a decision by the quality gate. Individual and batch predictions agreed. Explanation contributions reconstructed each probability. A 21-item batch and a 12,001-character article both returned HTTP 422. Browser tests exercised the comparison view, confusion matrix, mobile layout, dark mode and CSV download. These checks establish functional parity on the probes. They do not estimate hosted accuracy.


NewsLens combines a Python training and evaluation CLI, three portable calibrated classifiers, a research-only transformer, a FastAPI service and a responsive dashboard. The browser can also run entirely against static model files. The [architecture](architecture.md) and [deployment guide](deployment.md) cover both modes.

## Evidence

- [Experiment registry](../newslens/static/registry.json) and [held-out comparison](experiments.md) record SVM accuracy of 96.92%, logistic regression 96.79%, multinomial Bayes 93.96% and frozen Tiny BERT 90.67% on 2,400 leads. The default SVM achieved 0.9692 macro F1 and 0.0215 Brier score.
- [Local benchmark](benchmarks.md) measured 0.075 ms median in-process scoring, 1.531 ms per 20-document batch and 1.663 ms per HTTP prediction. Eight concurrent clients recorded 13.093 ms P95.
- 33 Python and three Node tests passed. Browser smoke tests covered desktop and mobile viewport sizes, comparison, HTML escaping, the matrix and CSV workflows. Ruff, mypy, Python builds, container builds, readiness and prediction checks passed locally.
- [Security review](testing.md) found no known issues in the pinned serving dependency audit. The credential scan flagged dataset and model digests and the encoder revision. No credentials were identified. The development-only Pillow advisory remains open.
- [GitHub Actions run 53131018510](https://github.com/Ishanx22/NewsLens/actions/runs/53131018510) passed verification and Pages publication. The first run exposed an early readiness probe during Docker startup. CI now retries transient startup errors.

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
