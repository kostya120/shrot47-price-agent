"""Regression gates for evidence-backed customer-visible prices."""

from datetime import datetime

import pytest
from fastapi.testclient import TestClient
from src.api import main
from src.compatibility.engine import CompatibilityEngine


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setattr(
        main.vehicle_resolver, "resolve", lambda query: ("Volkswagen", "Passat", "B5", "AHB", None)
    )
    monkeypatch.setattr(
        main.part_resolver,
        "resolve",
        lambda *args, **kwargs: ("Насос гидроусилителя руля", None, None, "STANDARD"),
    )
    return TestClient(main.app)


def observation(price=30000, verified=True):
    return {
        "source": "manual",
        "url": f"https://example.com/verified/{price}",
        "listing_id": str(price),
        "title": "Насос гидроусилителя руля",
        "price_kzt": price,
        "posted_at": datetime.utcnow().isoformat(),
        "verification_status": "VERIFIED" if verified else "UNVERIFIED",
        "vehicle": {
            "make": "Volkswagen",
            "model": "Passat",
            "generation": "B5",
            "engine_code": "AHB",
        },
        "part_canonical_name": "Насос гидроусилителя руля",
        "part_info": {},
    }


def assert_no_price(response):
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "INSUFFICIENT_DATA"
    assert all(
        body["shrot47_recommendation"][key] is None
        for key in ("quick_sale_price", "recommended_price", "upper_market_price")
    )


def test_ambiguity_never_fabricates_variant_prices():
    ambiguous, questions, variants = CompatibilityEngine().check_ambiguity(
        "Volkswagen", "Passat", "B4", "Насос гидроусилителя руля", None
    )
    assert ambiguous and questions and variants
    assert all(not any("price" in key for key in variant) for variant in variants)


def test_current_one_row_csv_has_no_price(client, monkeypatch):
    rows = main.csv_importer.import_from_file("data/real_market_data.csv")
    assert len(rows) == 1
    assert rows[0]["verification_status"] == "UNVERIFIED"
    monkeypatch.setattr(main, "real_data", rows)
    assert_no_price(client.post("/api/v1/price/analyze", json={"query": "test"}))


def test_empty_data_never_falls_back_to_fixtures(client, monkeypatch):
    monkeypatch.setattr(main, "real_data", [])
    monkeypatch.setattr(
        main.fixture_collector, "collect", lambda query: pytest.fail("fixture fallback called")
    )
    assert_no_price(client.post("/api/v1/price/analyze", json={"query": "test"}))


def test_two_unverified_observations_cannot_create_price(client, monkeypatch):
    monkeypatch.setattr(main, "real_data", [observation(30000, False), observation(32000, False)])
    assert_no_price(client.post("/api/v1/price/analyze", json={"query": "test"}))


def test_part_title_cannot_bypass_vehicle_mismatch(client, monkeypatch):
    rows = [observation(30000), observation(32000)]
    for row in rows:
        row["vehicle"]["model"] = "Golf"
    monkeypatch.setattr(main, "real_data", rows)
    assert_no_price(client.post("/api/v1/price/analyze", json={"query": "test"}))


def test_verified_matching_observations_can_create_price(client, monkeypatch):
    monkeypatch.setattr(main, "real_data", [observation(30000), observation(32000)])
    response = client.post("/api/v1/price/analyze", json={"query": "test"})
    assert response.status_code == 200
    assert response.json()["status"] == "OK"
    assert response.json()["shrot47_recommendation"]["recommended_price"] > 0
