# NewsLens · Explainable News Credibility Analysis

**[Launch NewsLens](https://newslens-ishanx22.sunlitorangutan16384.chatgpt.site/)** · [On-device demo](https://ishanx22.github.io/NewsLens/) · [Live model registry](https://newslens-ishanx22.sunlitorangutan16384.chatgpt.site/api/v1/models) · [Release report](docs/release.md)

[![CI](https://github.com/Ishanx22/NewsLens/actions/workflows/ci.yml/badge.svg)](https://github.com/Ishanx22/NewsLens/actions/workflows/ci.yml)
[Walkthrough](docs/tour.gif) · [Model card](docs/model-card.md) · [API](docs/api.md) · [Benchmarks](docs/benchmarks.md)

Paste a news lead, compare three classifiers and inspect which phrases moved their scores. NewsLens also processes CSV batches and shows where each model failed on a held-out test set.

**What does the score mean?** It measures resemblance to two groups of historical articles. A classifier can assign the same score to contradictory claims. NewsLens cannot verify events or replace independent reporting.

![NewsLens article analyzer](docs/home.png)

[Comparison view](docs/analysis.png) · [Performance dashboard](docs/performance.png) · [Mobile dark theme](docs/mobile.png)

## What the experiment found

The calibrated linear SVM made 74 errors on 2,400 held-out ISOT leads. A shortcut using just the presence of a Reuters dateline achieved **99.58%** accuracy. We removed the marker before fitting, yet source, period and style remain confounded. The scores below measure performance within this dataset before abstention.

| Model | Accuracy | Macro F1 | ROC AUC | Brier ↓ | Artifact |
|---|---:|---:|---:|---:|---:|
| **Linear SVM** | **96.92%** | **0.9692** | **0.9961** | **0.0215** | 1.25 MB |
| Logistic regression | 96.79% | 0.9679 | 0.9951 | 0.0245 | 1.25 MB |
| Multinomial NB | 93.96% | 0.9396 | 0.9866 | 0.0438 | 1.24 MB |
| Frozen Tiny BERT + logistic head | 90.67% | 0.9067 | 0.9744 | 0.0618 | 17.97 MB |

[Protocol and errors](docs/experiments.md) · [Registry](newslens/static/registry.json) · [Per-row probabilities](reports/heldout.csv)

![Precision-recall and calibration](reports/curves.png)

## Try the public API

The live application runs the calibrated weights in a Cloudflare Worker hosted through ChatGPT Sites. GitHub Pages offers browser-only inference. The Python container includes the full FastAPI contract, Swagger and monitoring. All three use the same serialized linear models. Use synthetic or public text for testing.

```sh
curl --json '{"text":"The council said on Monday that it would publish a report on the new bus routes after the public meeting next week."}' https://newslens-ishanx22.sunlitorangutan16384.chatgpt.site/api/v1/explain
```

## Run locally

The packaged classifiers work offline. Use Python 3.12 with uv or Docker.

```sh
uv sync --frozen
uv run uvicorn newslens.api:app --no-access-log
# Alternatively
docker build -t newslens .
docker run --rm -p 127.0.0.1:8000:8000 newslens
```

Open [the analyzer](http://localhost:8000/) or [Swagger](http://localhost:8000/docs). Try the synthetic sample twice for contrasting writing styles.

```sh
curl --json '{"text":"The council said on Monday that it would publish a report on the new bus routes after the public meeting next week."}' http://localhost:8000/api/v1/explain
uv run newslens predict 'A short headline triggers abstention'
uv run newslens evaluate
uv run pytest -q
```

## Engineering

```mermaid
flowchart LR
  UI[Analyzer and CSV reader] --> API[FastAPI and Pydantic]
  API --> S[Shared sparse scorer]
  S --> E[Signed log-odds contributions]
  S --> M[Rolling drift and latency statistics]
  J[Versioned JSON weights] --> S
  J --> W[Public HTTP inference worker]
  J --> P[Browser scorer on GitHub Pages]
```

The API verifies artifacts at startup, runs inference in worker threads, and retains bounded numeric summaries. The browser-only deployment uses the same weights. A parity test checks both implementations. The local API took **1.66 ms median** and **3.22 ms P95** on an Apple M4 in a sequential loopback benchmark.

```mermaid
flowchart LR
  A[ISOT checksum] --> B[Normalize and deduplicate]
  B --> C[Stratified split]
  C --> D[TF-IDF cross-validation or frozen BERT]
  D --> E[Sigmoid calibration]
  E --> F[Validation threshold and selection]
  F --> G[Test metrics and error audit]
```

## Reproduce training

Review [data terms](docs/datasets.md) first. Run from a clean checkout. Training replaces the local registry, classifiers and held-out reports. Keep each release together in Git.

```sh
uv sync --frozen --group encoder
source .venv/bin/activate
newslens train
newslens evaluate
python -m newslens.error_analysis
python -m newslens.probes
```

For a CPU-only linear experiment use `uv run newslens train --linear-only` without the encoder group. The full experiment also runs on CPU. Dataset and encoder downloads stay in the ignored data directory.

## Walkthrough and reference

![Animated tour of the running application](docs/tour.gif)

[Architecture](docs/architecture.md) · [Datasets](docs/datasets.md) · [Experiments](docs/experiments.md) · [Deployment](docs/deployment.md) · [Testing and security](docs/testing.md) · [Interview guide](docs/interview.md)

[Release verification and resume bullets](docs/release.md)
