# Verification and security

From the repository root with Python 3.12, uv, Node 22, Chrome and Docker available, run the following.

```sh
uv sync --frozen
source .venv/bin/activate
ruff check newslens tests
ruff format --check newslens tests
mypy --ignore-missing-imports --follow-imports=skip newslens
pytest -q
node --test tests/frontend.cjs
newslens evaluate
uv build
docker build -t newslens .
docker run -d --rm -p 127.0.0.1:8125:8000 newslens
npm install --prefix /tmp/browser playwright-core@1.66.1
NODE_PATH=/tmp/browser/node_modules node tests/browser.cjs http://127.0.0.1:8125/
pip-audit --no-deps --disable-pip -r requirements.txt
```

Omit the browser URL to regenerate the PNGs from port 8125. The workflow checks comparison, hostile markup, matrix interaction, batch parsing, theme and mobile overflow. Python fixtures exercise leakage controls, training, hash failures, explanations, API boundaries and drift. The evaluation command reconstructs metrics from saved probabilities and checks the registry. The error analysis command independently checks default probabilities against raw leads.

The serving dependency audit returned no known vulnerabilities in the pinned set at release preparation. The full environment audit flagged Pillow 13.0.0 (CVE-2026-137940) without a listed fix. It is a development dependency for plots and screenshots. Limit image inputs to trusted files and rerun pip-audit before updating. The encoder reads a pinned safetensors checkpoint. Runtime models are plain JSON, never pickles. A trusted registry is essential because checksums cannot authenticate simultaneous replacement.

The service never fetches article URLs. The frontend escapes excerpts and outputs only generated row numbers, labels and numeric scores in CSV downloads. Input quotas, bounded histories and worker limits reduce resource exposure. The application has no user accounts. Treat internet-facing deployment as requiring ingress controls. Secret scanning is a point-in-time check.
