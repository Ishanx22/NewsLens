# HTTP API

The [public service](https://newslens-ishanx22.sunlitorangutan16384.chatgpt.site/) provides health, readiness, models, predict, explain and batch-predict over HTTPS. It executes the portable scorer server-side. The full route table below describes FastAPI. Metrics, Swagger, OpenAPI and Server-Timing are specific to the Python container. Browser-only GitHub Pages has no HTTP inference endpoints.

```sh
curl --json '{"articles":[{"text":"Short input"},{"text":"The city council said on Wednesday that it would publish an updated plan after a public meeting on the proposed new bus routes."}]}' https://newslens-ishanx22.sunlitorangutan16384.chatgpt.site/api/v1/batch-predict
```


Run the service as described in the [README](../README.md). Interactive routes are at [/docs](http://localhost:8000/docs) and the contract is at [/openapi.json](http://localhost:8000/openapi.json).

| Method and path | Behavior |
|---|---|
| GET /health | Process liveness |
| GET /health/ready | Loaded version, startup fails on integrity errors |
| GET /api/v1/models | Registry, metrics, dataset profile and default |
| GET /api/v1/metrics | Process-local distribution, quality, drift p-value and P95 |
| POST /api/v1/predict | One classification |
| POST /api/v1/explain | Same prediction plus signed log-odds contributions |
| POST /api/v1/batch-predict | Ordered array of predictions |

```sh
curl --json '{"articles":[{"text":"Short input"},{"text":"A second lead","model":"bayes"}]}' http://localhost:8000/api/v1/batch-predict
```

An article requires a nonblank text field of up to 12,000 characters. Optional model names are svm, logistic and bayes. Send 1–20 articles per batch and at most 300,000 bytes per request including JSON encoding. The service requires application/json and Content-Length. CSV parsing occurs in the browser. Use UTF-8 with one column named text and at most 250,000 bytes.

Predictions contain model, label, confidence, p_fake, reason, words, baseline and effects. A label of uncertain has null confidence and a reason. The model card explains [contributions and thresholds](model-card.md).

Responses carry X-Request-ID and Server-Timing. Errors use an error field. Expect 413 for size or length headers, 415 for media type, 422 for schema errors and 429 for quota. Wait for the rolling minute to expire before retrying a limited request.
