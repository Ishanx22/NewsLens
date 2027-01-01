"""HTTP boundary for the NewsLens runtime."""

import json
import logging
import os
import time
import uuid
from collections import deque
from contextlib import asynccontextmanager
from typing import Literal

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field
from starlette.exceptions import HTTPException

from .inference import ROOT, load, predict
from .monitor import Monitor


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.registry, app.state.models = load()
    app.state.monitor = Monitor(app.state.models)
    app.state.clients = {}
    yield


app = FastAPI(title="NewsLens", version="1.0.0", lifespan=lifespan)
log = logging.getLogger("uvicorn.error")
RATE = int(os.getenv("REQUESTS_PER_MINUTE", "60"))


class Article(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    text: str = Field(min_length=1, max_length=12000)
    model: Literal["logistic", "bayes", "svm"] | None = None


class Batch(BaseModel):
    model_config = ConfigDict(extra="forbid")
    articles: list[Article] = Field(min_length=1, max_length=20)


class Prediction(BaseModel):
    model: str
    label: Literal["real", "fake", "uncertain"]
    confidence: float | None
    reason: str | None
    p_fake: float
    words: int
    baseline: float
    effects: dict[str, float]


def error(status: int, message: str):
    return JSONResponse({"error": message}, status_code=status)


@app.exception_handler(RequestValidationError)
async def invalid(request, exc):
    return error(
        422,
        "Invalid input. Use 1–12000 characters per article and 1–20 articles per batch.",
    )


@app.exception_handler(HTTPException)
async def http_error(request, exc):
    return error(exc.status_code, "Request rejected")


@app.middleware("http")
async def guard(request: Request, call_next):
    start = time.monotonic()
    rid = uuid.uuid4().hex

    async def process():
        if request.method == "POST":
            key = request.client.host if request.client else "unknown"
            clients = app.state.clients
            if len(clients) >= 4096 and key not in clients:
                for k in list(clients):
                    if clients[k][-1] <= start - 60:
                        del clients[k]
                if len(clients) >= 4096:
                    return error(429, "Busy")
            window = clients.setdefault(key, deque())
            while window and window[0] <= start - 60:
                window.popleft()
            if len(window) >= RATE:
                return error(429, "Rate limit exceeded")
            window.append(start)
            if (
                request.headers.get("content-type", "").split(";")[0]
                != "application/json"
            ):
                return error(415, "JSON required")
            length = request.headers.get("content-length", "")
            if not length.isdigit() or len(length) > 8 or int(length) > 300000:
                return error(413, "Body exceeds limit or missing length")
            body = bytearray()
            async for chunk in request.stream():
                body.extend(chunk)
                if len(body) > 300000:
                    return error(413, "Body exceeds limit")
            request._body = bytes(body)
        return await call_next(request)

    try:
        response = await process()
    except Exception:  # noqa: BLE001 - avoid echoing user content
        response = error(500, "Internal error")
    elapsed = round((time.monotonic() - start) * 1000, 3)
    response.headers.update(
        {
            "X-Request-ID": rid,
            "Server-Timing": f"total;dur={elapsed}",
            "X-Content-Type-Options": "nosniff",
            "Referrer-Policy": "no-referrer",
        }
    )
    if request.url.path == "/":
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; style-src 'self' 'unsafe-inline'; object-src 'none'; frame-ancestors 'none'"
        )
    log.info(
        json.dumps(
            {
                "id": rid,
                "status": response.status_code,
                "ms": elapsed,
                "method": request.method,
            }
        )
    )
    return response


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/health/ready")
def ready() -> dict[str, str]:
    return {"version": app.state.registry["version"]}


@app.get("/api/v1/models")
def models() -> dict:
    return app.state.registry


@app.get("/api/v1/metrics")
def metrics() -> dict:
    return app.state.monitor.snapshot()


def analyze(article: Article, detail=False):
    name = article.model or app.state.registry["default"]
    start = time.perf_counter()
    result = predict(app.state.models[name], article.text, name, detail)
    app.state.monitor.record(result, 1000 * (time.perf_counter() - start))
    return result


@app.post("/api/v1/predict")
def classify(article: Article) -> Prediction:
    return Prediction(**analyze(article))


@app.post("/api/v1/explain")
def explain(article: Article) -> Prediction:
    return Prediction(**analyze(article, True))


@app.post("/api/v1/batch-predict")
def batch(data: Batch) -> list[Prediction]:
    return [classify(article) for article in data.articles]


app.mount("/", StaticFiles(directory=ROOT, html=True))
