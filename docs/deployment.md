# Deployment

## Public inference

[NewsLens](https://newslens-ishanx22.sunlitorangutan16384.chatgpt.site/) uses ChatGPT Sites on Cloudflare Workers. It serves the same UI and three trained linear classifiers as the Python container. The Worker accepts JSON prediction, explanation and batch requests, with 60 POSTs per minute per peer per isolate. Access is public. The request handler keeps no article history. The underlying host may apply its own access controls, logging, traffic and compute limits.

This deployment uses the existing hosting connection. No paid service was provisioned. Each isolate has a 128 MB memory limit and an ephemeral model cache. Cold starts, quota exhaustion and provider throttling can affect availability. The limiter is best effort across isolates. There is no uptime guarantee. The Python metrics endpoint and Swagger are container features.

To rebuild the public entry point, create a dist directory and run `node edge/build.mjs dist/worker.mjs`, then `node tests/worker.mjs` with the Python environment active. The build checks artifact hashes and embeds static assets plus [the handler](../edge/handler.js) in one module. Deploy the generated module as the server entry point. Publish the worker separately from Pages whenever the shared weights or UI change. Compare the two registries and run the release test after deployment.

## Container

Run the Docker commands in the [README](../README.md). The image installs the locked serving subset only and runs as UID 10001. It listens on port 8000 and checks /health/ready. Configuration is optional. REQUESTS_PER_MINUTE is a positive integer defaulting to 60 POSTs per direct peer per worker. Uvicorn limits concurrency to 64 and ignores forwarded headers. Behind a proxy, configure a trusted ingress with TLS, timeouts, per-client quotas and body limits. Otherwise the proxy shares a single quota. Restrict metrics access there if aggregate counts are sensitive. The Docker command disables access logs. Do not log request bodies at the ingress.

To refresh serving pins run `uv export --no-dev --no-emit-project --no-hashes --frozen > requirements.txt` after updating the lock. Retrain in a separate checkout, inspect test metrics, drift references, error examples and licenses, then publish code and artifacts together. Revert to a known commit and rebuild to roll back. No persistent volume is needed.

## Free static demo

The workflow publishes only newslens/static. The default github.io hostname activates local scoring. Append `?mode=local` to the root URL to test that mode on localhost. Predictions stay inside the browser, and there is no public FastAPI endpoint in this mode. Custom domains require changing the host check in app.js.

The [Pages demo](https://ishanx22.github.io/NewsLens/) deploys from main through GitHub Actions when the PUBLISH_PAGES variable is true and verification passes. It has no server API and requires JavaScript and an initial download of each selected model.

## Render free web service

The [Render Blueprint](../render.yaml) selects a single free Docker web service, port 8000 and the readiness path. Connect the repository to a Render workspace, select **New → Blueprint**, choose the main branch, confirm that the only proposed resource is a **Free** web service, and apply. Stop if the workspace requires paid resources. The container includes the weights and requires no database, secrets or build-time training. Check the URL assigned by Render before using it in integrations.

[Render's free plan](https://render.com/docs/free) can spin down after 15 minutes without inbound traffic. The next request can take about a minute while the process starts. Free compute hours are shared across the workspace. Expect resource limits, ephemeral storage, and loss of monitoring windows on restart. Use the service for demonstrations. Avoid sensitive text in any public demo.

## Cross-check a deployment

Install the browser test dependency from [testing](testing.md). Run the command below with the UI and FastAPI base URLs, including trailing slashes. The API can be an independent Docker instance for checking a static deployment.

```sh
NODE_PATH=/tmp/browser/node_modules node tests/release.cjs "$UI_URL" "$API_URL"
```

The check downloads actual CSV results and compares labels, confidence and probabilities with HTTP batch and individual predictions. It also reconstructs probabilities from explanation terms and checks two rejection paths.
