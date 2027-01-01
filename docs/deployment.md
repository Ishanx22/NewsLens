# Deployment

## Container

Run the Docker commands in the [README](../README.md). The image installs the locked serving subset only and runs as UID 10001. It listens on port 8000 and checks /health/ready. Configuration is optional. REQUESTS_PER_MINUTE is a positive integer defaulting to 60 POSTs per direct peer per worker. Uvicorn limits concurrency to 64 and ignores forwarded headers. Behind a proxy, configure a trusted ingress with TLS, timeouts, per-client quotas and body limits. Otherwise the proxy shares a single quota. Restrict metrics access there if aggregate counts are sensitive. The Docker command disables access logs. Do not log request bodies at the ingress.

To refresh serving pins run `uv export --no-dev --no-emit-project --no-hashes --frozen > requirements.txt` after updating the lock. Retrain in a separate checkout, inspect test metrics, drift references, error examples and licenses, then publish code and artifacts together. Revert to a known commit and rebuild to roll back. No persistent volume is needed.

## Free static demo

The workflow publishes only newslens/static. The default github.io hostname activates local scoring. Append `?mode=local` to the root URL to test that mode on localhost. Predictions stay inside the browser, and there is no public FastAPI endpoint in this mode. Custom domains require changing the host check in app.js.

For an authorized public release, select GitHub Actions as the Pages source in repository settings, set the Actions repository variable PUBLISH_PAGES to true, then push main or dispatch CI. The deploy job waits for verification. Confirm the URL reported by the job with `node tests/browser.cjs URL` after installing the browser test dependency. Set the repository website and add a README link only after the test succeeds.
