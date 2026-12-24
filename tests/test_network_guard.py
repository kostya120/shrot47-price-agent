"""Remote clients must not read prices unless they present the server key."""

import httpx
import pytest

from src.api import main
from src.core.config import get_settings


async def post(body, client_host="203.0.113.8", headers=None):
    transport = httpx.ASGITransport(app=main.app, client=(client_host, 50000))
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        return await client.post("/api/v1/price/analyze", json=body, headers=headers)


async def test_loopback_without_key_still_answers():
    response = await post({"query": ""}, client_host="127.0.0.1")
    assert response.status_code == 422


async def test_remote_without_key_is_rejected():
    response = await post({"query": "Генератор Passat B5"})
    assert response.status_code == 401
    assert "recommended_price" not in response.text


async def test_forwarded_loopback_is_not_trusted():
    response = await post(
        {"query": "Генератор Passat B5"},
        client_host="127.0.0.1",
        headers={"X-Forwarded-For": "203.0.113.9"},
    )
    assert response.status_code == 401


async def test_remote_with_wrong_key_is_rejected(monkeypatch):
    monkeypatch.setenv("PRICE_AGENT_API_KEY", "correct-key")
    get_settings.cache_clear()
    try:
        response = await post(
            {"query": "Генератор Passat B5"},
            headers={"X-API-Key": "wrong-key"},
        )
        assert response.status_code == 401
    finally:
        get_settings.cache_clear()


async def test_remote_with_key_reaches_validation(monkeypatch):
    monkeypatch.setenv("PRICE_AGENT_API_KEY", "correct-key")
    get_settings.cache_clear()
    try:
        response = await post({"query": ""}, headers={"Authorization": "Bearer correct-key"})
        assert response.status_code == 422
    finally:
        get_settings.cache_clear()


@pytest.mark.parametrize(
    "path",
    ["/docs", "/redoc", "/openapi.json"],
)
async def test_schema_is_not_public(path):
    transport = httpx.ASGITransport(app=main.app, client=("203.0.113.8", 50000))
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get(path)
    assert response.status_code == 401
