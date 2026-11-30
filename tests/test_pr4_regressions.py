"""Regression coverage for PR 4 against offline source captures."""
from copy import deepcopy
from datetime import datetime, timedelta, timezone
import os
from pathlib import Path
import subprocess
import sys
import uuid
import zipfile

from httpx import ASGITransport, AsyncClient
import pytest
from sqlalchemy.ext.asyncio import create_async_engine

from src.api import analysis, main
from src.collectors import live_search
from src.collectors.parser_contract import import_live_candidates
from src.collectors.parser_import import import_result, latest_candidates
from src.core import database as db
from src.normalizers.vehicle_resolver import VehicleResolver
from src.quality.parser_gate import decide_parser_candidate
from tests.test_pa03_pa04_e2e import _live_payload
from tests.test_parser_contract_bridge import live_batch


def test_private_quotes_and_explicit_vehicle_attributes():
    batch = live_batch()
    listing = batch["listings"][0]
    listing["evidence"].append({
        "field": "title", "location": "TITLE",
        "quote": listing["title"] + " seller@example.test", "extractor_version": "test",
    })
    extra = dict(body_type="hatchback", engine_volume_l=1.9, fuel_type="DIESEL",
                 transmission_type="MANUAL", transmission_code="02J")
    listing["attributes_normalized"].update(extra, year_from=1997, year_to=2004)
    original = deepcopy(batch)
    row, = import_live_candidates(batch)
    assert batch == original
    assert "701" not in row["parser_evidence"][1]["quote"]
    assert "@" not in row["parser_evidence"][1]["quote"]
    vehicle = dict(make="Volkswagen", model="Golf", generation="4", year_from=2001, **extra)
    part = {"canonical_name": "Генератор"}
    assert decide_parser_candidate(row, vehicle, part)[0]["included_in_calculation"]
    assert not decide_parser_candidate(row, dict(vehicle, year_from=2005), part)[0]["included_in_calculation"]
    assert not decide_parser_candidate(row, dict(vehicle, transmission_code="02M"), part)[0]["included_in_calculation"]


@pytest.mark.parametrize("title", [
    "Ремонт генератора Volkswagen Golf 4 ALH",
    "Стартер и гена Volkswagen Golf 4 ALH",
])
def test_non_single_part_offers_stay_unverified(title):
    batch = live_batch()
    batch["listings"][0]["title"] = title
    candidate, = import_live_candidates(batch)
    decision, _ = decide_parser_candidate(
        candidate, candidate["vehicle"], {"canonical_name": "Генератор"}
    )
    assert not decision["included_in_calculation"]


def recapture(batch, timestamp, *, status="ACTIVE"):
    batch = deepcopy(batch)
    listing, = batch["listings"]
    listing.update(fetched_at=timestamp, snapshot_id=str(uuid.uuid4()), listing_status=status)
    listing["observations"][0].update(
        seen_at=timestamp, snapshot_id=listing["snapshot_id"]
    )
    return batch


@pytest.mark.parametrize("status", ["INACTIVE", "REMOVED"])
async def test_recapture_dedup_freshness_and_tombstone(status, monkeypatch):
    database = create_async_engine("sqlite+aiosqlite:///:memory:")
    monkeypatch.setattr(db, "engine", database)
    try:
        await db.init_db()
        first = live_batch()
        timestamp = first["listings"][0]["fetched_at"]
        await import_result(first, database)
        await import_result(recapture(first, timestamp), database)
        async with database.connect() as connection:
            assert len(await latest_candidates(connection)) == 1
        removed = recapture(first, "2026-11-22T04:00:00.000001Z", status=status)
        await import_result(removed, database)
        async with database.connect() as connection:
            assert await latest_candidates(connection) == []
        await db.drop_db()
        await db.init_db()
        assert (await import_result(first, database))["inserted"] == 1
    finally:
        await database.dispose()


async def test_html_card_price_vehicle_and_schema_are_isolated(monkeypatch):
    html = """
      <section>
        <div class="a-card">
          <a href="/a/show/1">Генератор Golf 4 ALH</a>
          <div class="a-card__price">Договорная</div>
        </div>
        <div class="a-card">
          <a href="/a/show/2">Фара Golf, б/у, как новая</a>
          <div class="a-card__price">4 000 ₸</div>
          <div class="a-card__city">Караганда</div>
        </div>
        <div class="a-card">
          <a href="/a/show/3">Рычаг верхний Golf 4</a>
          <div class="a-card__price">35 000 ₸</div>
        </div>
        <div class="a-card">
          <a href="/a/show/4">Генератор Golf ALH 4 контакта</a>
          <div class="a-card__price">20 000 ₸</div>
        </div>
      </section>
    """
    requested_urls = []

    class FakeClient:
        def __init__(self, **kwargs):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            pass

        async def get(self, url, **kwargs):
            from httpx import Response

            requested_urls.append(url)
            return Response(200, text=html)

    monkeypatch.setattr(live_search.httpx, "AsyncClient", FakeClient)
    batch = await live_search.search_kolesa_live("Golf 4", make="Volkswagen", model="Golf")
    assert requested_urls == ["https://kolesa.kz/zapchasti/prodazha/?_txt_=Golf%204"]
    rows = import_live_candidates(batch)
    assert [(row["listing_id"], row["price_kzt"]) for row in rows] == [
        ("2", 4000), ("3", 35000), ("4", 20000),
    ]
    assert rows[0]["vehicle"]["generation"] is None
    assert rows[0]["market_condition"] == "USED_ORIGINAL"
    assert rows[0]["region"] == "Караганда"
    assert rows[1]["region"] is None
    assert rows[1]["part_info"]["position"] is None
    database = create_async_engine("sqlite+aiosqlite:///:memory:")
    try:
        await import_result(batch, database)
        async with database.connect() as connection:
            stored = {row["listing_id"]: row for row in await latest_candidates(connection)}
        assert stored["3"]["part_info"]["position"] == "UPPER"
        assert stored["4"]["vehicle"]["generation"] is None
    finally:
        await database.dispose()


@pytest.mark.parametrize("completeness", [None, "STANDARD", "UNKNOWN"])
async def test_api_uses_fresh_results_when_cached_assemblies_are_ineligible(
    history_database, monkeypatch, completeness
):
    database = create_async_engine(f"sqlite+aiosqlite:///{history_database.as_posix()}")
    for listing_id in ("91", "92"):
        batch = _live_payload(listing_id, 90000)
        batch["listings"][0]["title"] += " в сборе"
        await import_result(batch, database)
    monkeypatch.setattr(main.settings, "parser_snapshots_enabled", True)
    monkeypatch.setattr(main.settings, "live_search_enabled", True)
    monkeypatch.setattr(main, "real_data", [])
    monkeypatch.setattr(analysis, "engine", database)
    calls = []

    async def search(query, **kwargs):
        calls.append(query)
        if len(calls) != 1:
            return None
        batch = _live_payload("93", 34000, days_ago=0)
        batch["listings"] += _live_payload("94", 38000, days_ago=0)["listings"]
        batch["counts"].update(returned=2, seen=2)
        return batch

    monkeypatch.setattr(analysis, "search_kolesa_live", search)
    try:
        async with AsyncClient(transport=ASGITransport(app=main.app), base_url="http://test") as client:
            response = await client.post("/api/v1/price/analyze", json={
                "query": "Генератор Golf 4 ALH", "completeness": completeness,
            })
        assert calls
        assert response.status_code == 200
        assert response.json()["external_market"]["median_kzt"] == 36000
        assert response.json()["external_market"]["count"] == 2
    finally:
        await database.dispose()


async def test_defective_prices_with_matching_sale_are_not_discounted_twice(
    history_database, monkeypatch
):
    database = create_async_engine(f"sqlite+aiosqlite:///{history_database.as_posix()}")
    for listing_id in ("71", "72"):
        await import_result(_live_payload(listing_id, 30000, condition="FAULTY"), database)
    now = datetime.now(timezone.utc) - timedelta(days=1)
    matching = {
        "price_kzt": 30000, "observed_at": now,
        "source_type": "INTERNAL_CRM", "observation_type": "FINAL_SALE_PRICE", "part_name": "Генератор",
        "verification_status": "VERIFIED", "condition": "DEFECT",
        "vehicle": {"make": "Volkswagen", "model": "Golf", "generation": "4", "engine_code": "ALH"},
        "part": {"canonical_name": "Генератор", "completeness": "STANDARD"},
        "evidence_json": {"sale_id": "sale-71", "evidence_quotes": ["30 000 KZT"]},
    }

    async def history(_session):
        return [matching]

    monkeypatch.setattr(analysis, "collect_history", history)
    monkeypatch.setattr(main.settings, "parser_snapshots_enabled", True)
    monkeypatch.setattr(main, "real_data", [])
    try:
        async with AsyncClient(transport=ASGITransport(app=main.app), base_url="http://test") as client:
            response = await client.post("/api/v1/price/analyze", json={
                "query": "Генератор Golf 4 ALH", "condition": "DEFECT",
            })
        assert response.status_code == 200
        data = response.json()
        assert data["shrot47_history"]["verified_sales_count"] == 1
        assert data["shrot47_recommendation"]["recommended_price"] == 30000
    finally:
        await database.dispose()




def test_built_wheel_validates_contract_outside_checkout(tmp_path):
    root = Path(__file__).resolve().parents[1]
    subprocess.run(
        [sys.executable, "-m", "hatchling", "build", "-t", "wheel", "-d", str(tmp_path)],
        cwd=root, check=True,
    )
    wheel, = tmp_path.glob("*.whl")
    with zipfile.ZipFile(wheel) as archive:
        assert b"Requires-Dist: beautifulsoup4" in archive.read(
            "shrot47_price_agent-0.1.0.dist-info/METADATA"
        )
    site = tmp_path / "wheel-site"
    env = dict(os.environ, PYTHONPATH=str(site))
    env.pop("SHROT47_PARSER_SCHEMA", None)
    subprocess.run(
        [sys.executable, "-m", "pip", "install", "--no-index", "--no-deps",
         "--target", str(site), str(wheel)],
        cwd=tmp_path, env=env, check=True,
    )
    subprocess.run(
        [sys.executable, "-c",
         "from pathlib import Path; from src.collectors import parser_contract; "
         "assert Path(parser_contract.__file__).resolve().is_relative_to(Path('wheel-site').resolve()); "
         "parser_contract._contract_validator(); import src.api.main"],
        cwd=tmp_path, env=env, check=True,
    )


async def test_verified_defective_csv_listing_excluded_for_good_request(monkeypatch):
    row, = import_live_candidates(_live_payload("611", 25000, condition="FAULTY"))
    for key in list(row):
        if key.startswith("parser_"):
            del row[key]
    row["verification_status"] = "VERIFIED"
    monkeypatch.setattr(main, "real_data", [row])
    async with AsyncClient(transport=ASGITransport(app=main.app), base_url="http://test") as client:
        good = await client.post("/api/v1/price/analyze", json={
            "query": "Генератор Golf 4 ALH", "condition": "GOOD",
        })
        defect = await client.post("/api/v1/price/analyze", json={
            "query": "Генератор Golf 4 ALH", "condition": "DEFECT",
        })
    assert good.status_code == defect.status_code == 200
    assert good.json()["external_market"]["count"] == 0
    assert defect.json()["external_market"]["count"] == 1



@pytest.mark.parametrize("title, generation", [
    ("Генератор Golf 4 1.9 TDI", "4"),
    ("Генератор Golf-4 ALH", "4"),
    ("Генератор Гольф-4 ALH", "4"),
    ("Генератор Golf-4 контакта", None),
    ("Генератор Golf ALH 4 контакта", None),
    ("Генератор Golf 4 контакта", None),
    ("Генератор Golf 4 000 ₸", None),
])
def test_generation_requires_model_context(title, generation):
    assert VehicleResolver().resolve(title)[2] == generation


@pytest.mark.parametrize("condition, observed", [("DEFECT", "GOOD"), ("GOOD", "DEFECT")])
async def test_incompatible_condition_never_supplies_recommendation(monkeypatch, condition, observed):
    row, = import_live_candidates(_live_payload("771", 25000, condition="FAULTY"))
    row["part_info"]["condition"] = observed
    row["verification_status"] = "VERIFIED"
    for key in list(row):
        if key.startswith("parser_"):
            del row[key]
    monkeypatch.setattr(main, "real_data", [row])
    matching = {
        "price_kzt": 30000, "observed_at": datetime.now(timezone.utc) - timedelta(days=1),
        "source_type": "INTERNAL_CRM", "observation_type": "FINAL_SALE_PRICE",
        "part_name": "Генератор", "verification_status": "VERIFIED",
        "condition": observed, "vehicle": row["vehicle"],
        "part": {"canonical_name": "Генератор", "completeness": "STANDARD"},
        "evidence_json": {"sale_id": "sale-771", "evidence_quotes": ["30 000 KZT"]},
    }

    async def history(_session):
        return [matching]

    monkeypatch.setattr(analysis, "collect_history", history)
    async with AsyncClient(transport=ASGITransport(app=main.app), base_url="http://test") as client:
        response = await client.post("/api/v1/price/analyze", json={
            "query": "Генератор Golf-4 ALH", "condition": condition,
        })
    assert response.status_code == 200
    data = response.json()
    assert data["normalized_vehicle"]["engine_code"] == "ALH"
    assert data["normalized_vehicle"]["generation"] == "4"
    assert data["external_market"]["count"] == 0
    assert data["shrot47_history"]["verified_sales_count"] == 0
    assert data["status"] == "INSUFFICIENT_DATA"
