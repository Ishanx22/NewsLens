# Architecture

NewsLens has one deployable Python process. The [API](../newslens/api.py) serves static files and validates JSON. Lifespan loads a versioned bundle of three classifiers into shared read-only use. SHA-256 checks detect inconsistent files. The registry and code must come from a trusted release. Each prediction creates its own term counts. Synchronous FastAPI routes run in the thread pool. The event loop handles request limits and IDs.

[Feature extraction](../newslens/features.py) and [inference](../newslens/inference.py) use sparse dictionaries. Logistic and SVM coefficients are linear. For multinomial Bayes we subtract class log probabilities and priors. The calibration slope and offset fold into each model's weights and intercept. This removes the need to load training libraries or pickles at startup.

[Monitoring](../newslens/monitor.py) uses a lock to append or copy at most 1,000 observations per model. Each stores a label, score, elapsed time and normalized word count. Metrics compare ten score bins against validation with a two-sample chi-square test after 200 observations. Adjacent sparse bins merge until expected counts reach five. Insufficient support produces null. A small p-value suggests investigating source mix or preprocessing. Overlapping windows and repeated testing make it unsuitable as an automatic retraining trigger. Verified labels would be required to estimate current accuracy.

No database is necessary. Deployments reset statistics and multiple workers have independent windows. For multi-instance use, export aggregate counters to a shared metrics system. The Pages deployment uses a [browser scorer](../newslens/static/local.js) with no server monitoring. Both implementations share model JSON and a parity test.
