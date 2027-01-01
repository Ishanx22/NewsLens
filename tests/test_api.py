import pytest
from fastapi.testclient import TestClient

from newslens.api import app


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


@pytest.mark.parametrize(
    "path",
    [
        "/",
        "/health",
        "/health/ready",
        "/api/v1/models",
        "/api/v1/metrics",
        "/docs",
        "/openapi.json",
    ],
)
def test_pages(client, path):
    res = client.get(path)
    assert res.status_code == 200 and res.headers["x-request-id"]


@pytest.mark.parametrize(
    "bad",
    [
        {},
        {"text": " "},
        {"text": None},
        {"text": "x" * 12001},
        {"text": "hello", "model": "missing"},
        {"text": "hello", "extra": 1},
    ],
)
def test_invalid(client, bad):
    res = client.post("/api/v1/predict", json=bad)
    assert res.status_code == 422 and list(res.json()) == ["error"]


def test_limits(client):
    assert (
        client.post("/api/v1/predict", json={"text": "x" * 300001}).status_code == 413
    )
    assert client.post("/api/v1/predict", content="x").status_code == 415


@pytest.mark.parametrize("n", [0, 21])
def test_size(client, n):
    assert (
        client.post(
            "/api/v1/batch-predict", json={"articles": [{"text": "word"}] * n}
        ).status_code
        == 422
    )


def test_consistency(client):
    article = {
        "text": "The government said on Monday that officials working in the city had reached an agreement with the council to increase funding for local services."
    }
    single = client.post("/api/v1/predict", json=article).json()
    assert client.post(
        "/api/v1/batch-predict", json={"articles": [article] * 2}
    ).json() == [single, single]
    detail = client.post("/api/v1/explain", json=article).json()
    assert detail["effects"] and detail["p_fake"] == single["p_fake"]
    assert article["text"] not in client.get("/api/v1/metrics").text


def test_rate(client, monkeypatch):
    monkeypatch.setattr("newslens.api.RATE", 0)
    assert client.post("/api/v1/predict", json={"text": "x"}).status_code == 429
