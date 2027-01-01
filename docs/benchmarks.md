# Local performance

[Recorded JSON](../reports/benchmark.json) covers an Apple M4, arm64 macOS 26.3.1, Python 3.12.16, FastAPI 0.170.9 and Uvicorn 0.58.0. Measurements are local with one server worker. No public-host latency is implied.

| Operation | Samples | Median ms | P95 ms |
|---|---:|---:|---:|
| Load and verify three JSON artifacts | 12 | 61.249 | 65.123 |
| Single SVM prediction | 100 | 0.075 | 0.088 |
| Sequential batch of 20 in process | 100 | 1.531 | 4.151 |
| HTTP single | 100 | 1.663 | 3.220 |
| HTTP with eight client threads | 200 | 10.591 | 13.093 |

The [driver](../newslens/benchmark.py) repeats a synthetic council report, uses perf_counter and reports per-operation percentiles. The client warms the loopback connection once and reuses an HTTPX pool. Concurrent latency starts inside each worker. Load includes JSON decoding and integrity checks with warm disk caches. The benchmark excludes interpreter startup. Repeated identical content and a local connection limit external validity.

From two shells with the development environment activated, start `REQUESTS_PER_MINUTE=1000 uvicorn newslens.api:app --port 8124` and run `python -m newslens.benchmark`. This replaces the local report. Restore the normal quota afterwards.
