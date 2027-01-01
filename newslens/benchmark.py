"""Benchmark a local server started with REQUESTS_PER_MINUTE=1000."""

import json
import platform
import subprocess
import time
from concurrent.futures import ThreadPoolExecutor
from importlib.metadata import version
from pathlib import Path

import httpx
import numpy as np

from .inference import load, predict

TEXT = (
    "The city council said in a statement on Monday that the government would review the decision after a public hearing next week. "
    * 4
)


def measure(fn, n=100, workers=1):
    def timed(_):
        start = time.perf_counter()
        fn()
        return (time.perf_counter() - start) * 1000

    with ThreadPoolExecutor(workers) as pool:
        values = list(pool.map(timed, range(n)))
    return {
        "n": n,
        "workers": workers,
        "median_ms": np.median(values),
        "p95_ms": np.percentile(values, 95),
    }


def main():
    registry, models = load()
    name = registry["default"]
    cpu = (
        subprocess.check_output(
            ["sysctl", "-n", "machdep.cpu.brand_string"], text=True
        ).strip()
        if platform.system() == "Darwin"
        else platform.processor()
    )
    report = {
        "cpu": cpu,
        "platform": platform.platform(),
        "python": platform.python_version(),
        "dependencies": {
            p: version(p) for p in ["fastapi", "uvicorn", "httpx", "numpy"]
        },
        "model": name,
        "version": registry["version"],
        "sizes": {k: v["bytes"] for k, v in registry["models"].items()},
    }

    def single():
        return predict(models[name], TEXT, name)

    report["load"] = measure(load, 12)
    report["single"] = measure(single)
    report["batch20"] = measure(lambda: [single() for _ in range(20)])
    with httpx.Client(base_url="http://127.0.0.1:8124", trust_env=False) as client:

        def request():
            client.post("/api/v1/predict", json={"text": TEXT}).raise_for_status()

        request()
        report["http"] = measure(request)
        report["concurrent_http"] = measure(request, 200, 8)
    Path("reports/benchmark.json").write_text(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
