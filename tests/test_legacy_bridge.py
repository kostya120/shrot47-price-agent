import httpx
import pytest

from src.api import main


@pytest.mark.parametrize("payload", [
    {"query": "Volkswagen Passat B5 AEB двигатель"},
    {"make": "Volkswagen", "model": "Passat", "generation": "B5", "engine_code": "AEB", "part": "двигатель"},
    {"make": "Audi", "model": "A6", "generation": "C5", "part": "блок ABS", "oem": "example"},
])
async def test_legacy_no_data_is_explicit(monkeypatch, payload):
    monkeypatch.setattr(main, "real_data", [])
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=main.app), base_url="http://test") as client:
        response = await client.post("/price/analyze", json=payload)
        assert response.status_code == 200, response.text
        body = response.json()
        assert body["status"] == "INSUFFICIENT_DATA"
        assert body["recommendation"]["recommended_price"] is None
        assert body["run_persisted"] is False
        assert body["confidence"] == "INSUFFICIENT_DATA"


async def test_legacy_feedback_and_conflicting_inputs():
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=main.app), base_url="http://test") as client:
        assert (await client.post("/price/feedback", json={})).status_code == 501
        assert (await client.post("/price/analyze", json={"query": "Audi A6 C5", "make": "Volkswagen"})).status_code == 422
        assert (await client.get("/price/search", params={"q": " "})).status_code == 422
