"""Exercise real HTTP validation, matching and SQLite reads end to end."""

import copy
import json
import sqlite3
from datetime import datetime, timedelta, timezone

import httpx
import pytest
from sqlalchemy.exc import OperationalError

from src.api import main
from src.normalizers.part_resolver import PartResolver
from src.normalizers.vehicle_resolver import VehicleResolver
from src.pricing.calculator import PricingCalculator
from src.quality.deduplication import DeduplicationEngine

NOW = datetime.now(timezone.utc)


def listing(index=1, *, price=30000, part="Генератор", completeness="STANDARD", **updates):
    row = {
        "source": "manual",
        "url": f"https://example.com/listing/{index}",
        "listing_id": str(index),
        "title": f"{part} Passat B5 AEB",
        "price_kzt": price,
        "posted_at": (NOW - timedelta(days=2)).isoformat(),
        "verification_status": "VERIFIED",
        "vehicle": {
            "make": "Volkswagen",
            "model": "Passat",
            "generation": "B5",
            "engine_code": "AEB",
        },
        "part_canonical_name": part,
        "part_info": {"completeness": completeness, "condition": "GOOD"},
    }
    row.update(updates)
    return row


async def post(body):
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=main.app), base_url="http://test"
    ) as client:
        return await client.post("/api/v1/price/analyze", json=body)


def assert_no_price(response):
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["status"] == "INSUFFICIENT_DATA"
    assert body["shrot47_recommendation"]["recommended_price"] is None


@pytest.mark.parametrize(
    "body",
    [
        {"query": ""},
        {"query": "   "},
        {"query": "x" * 2001},
        {"query": "Генератор Passat B5", "condition": "BROKEN"},
        {"query": "Генератор Passat B5", "completeness": "MAGIC"},
        *[
            {"query": "Генератор Passat B5", "manager_overrides": override}
            for override in [
                {"markup_percent": "oops"},
                {"markup_percent": -100},
                {"markup_percent": "nan"},
                {"min_price_kzt": -1},
                {"min_price_kzt": "500"},
                {"min_price_kzt": 32000, "max_price_kzt": 30000},
                {"min_price_kzt": 30101, "max_price_kzt": 30499},
            ]
        ],
    ],
)
async def test_invalid_inputs_return_422(body):
    response = await post(body)
    assert response.status_code == 422, response.text


@pytest.mark.parametrize(
    "query", ["Генератор Toyota Camry 40", "Генератор", "Passat B5", "абракадабра"]
)
async def test_wrong_or_missing_identity_has_no_price(monkeypatch, query):
    monkeypatch.setattr(main, "real_data", [listing(), listing(2)])
    assert_no_price(await post({"query": query}))


async def test_matching_data_and_repeated_requests(monkeypatch):
    monkeypatch.setattr(main, "real_data", [listing(), listing(2, price=32000)])
    for _ in range(2):
        response = await post({"query": "Генератор Passat B5 AEB"})
        assert response.status_code == 200, response.text
        body = response.json()
        assert body["status"] == "OK"
        assert body["external_market"]["median_kzt"] == 31000
        assert body["external_market"]["count"] == 2
        assert len(body["evidence_items"]) == 2


async def test_price_range_after_duplicate_url_variant(monkeypatch):
    duplicate = listing(1, url="https://example.com/listing/1?ref=other")
    monkeypatch.setattr(main, "real_data", [listing(), duplicate, listing(2, price=34000)])
    response = await post({"query": "Генератор Passat B5 AEB"})
    assert response.status_code == 200
    body = response.json()
    assert body["external_market"]["count"] == 2
    assert body["external_market"]["min_kzt"] == 30000
    assert body["external_market"]["max_kzt"] == 34000
    assert body["external_market"]["median_kzt"] == 32000
    assert body["shrot47_recommendation"]["recommended_price"] == 32000
    assert body["shrot47_recommendation"]["confidence_level"] in {"LOW", "MEDIUM", "HIGH"}


async def test_conflicting_duplicate_is_excluded_in_both_orders(monkeypatch):
    records = [listing(1), listing(1, price=90000), listing(2, price=34000)]
    for ordered in (records, list(reversed(records))):
        monkeypatch.setattr(main, "real_data", ordered)
        response = await post({"query": "Генератор Passat B5 AEB"})
        assert_no_price(response)
        assert response.json()["external_market"]["count"] == 1


async def test_parser_market_filters(monkeypatch):
    from src.api import analysis

    def parser_row(index, price, **overrides):
        row = listing(index, price=price, source="kolesa_kz", region="Караганда", **overrides)
        row.update(parser_job_id="job", parser_snapshot_id=str(index),
                   parser_rules_version="v1", parser_price_quote=f"{price} ₸")
        row["part_info"]["oem_number"] = "OEM-1"
        return row

    rows = [parser_row(1, 30000), parser_row(2, 34000),
            parser_row(3, 90000, posted_at=(NOW - timedelta(days=91)).isoformat()),
            parser_row(4, 91000, market_condition="NEW_ORIGINAL"), parser_row(5, 92000)]
    rows[-1]["part_info"]["oem_number"] = "OEM-2"

    async def candidates(_):
        return rows

    monkeypatch.setattr(main.settings, "parser_snapshots_enabled", True)
    monkeypatch.setattr(analysis, "latest_candidates", candidates)
    query = {"query": "Генератор Passat B5 AEB", "oem_number": "OEM-1", "region": "Караганда"}
    body = (await post(query)).json()
    assert body["external_market"]["count"] == 2
    assert body["external_market"]["median_kzt"] == 32000
    assert_no_price(await post({**query, "region": "Алматы"}))


@pytest.mark.parametrize(
    "updates",
    [
        {"verification_status": "QUARANTINE"},
        {"price_kzt": 0},
        {"price_kzt": -1},
        {"posted_at": "not-a-date"},
        {"posted_at": None},
        {"posted_at": (NOW + timedelta(days=10)).isoformat()},
        {"title": ""},
        {"url": "javascript:alert(1)"},
        {"listing_id": None},
        {"vehicle": {"make": "Volkswagen", "model": "Golf", "generation": "4"}},
        {"vehicle": {"make": "Volkswagen", "model": "Passat", "generation": "B4"}},
        {
            "vehicle": {
                "make": "Volkswagen",
                "model": "Passat",
                "generation": "B5",
                "engine_code": "ADR",
            }
        },
    ],
)
async def test_unusable_observations_are_excluded(monkeypatch, updates):
    monkeypatch.setattr(main, "real_data", [listing(**updates), listing(2, **updates)])
    assert_no_price(await post({"query": "Генератор Passat B5 AEB"}))


async def test_duplicates_cannot_supply_two_samples(monkeypatch):
    monkeypatch.setattr(main, "real_data", [listing(), listing()])
    assert_no_price(await post({"query": "Генератор Passat B5 AEB"}))


async def test_completeness_and_explicit_override(monkeypatch):
    monkeypatch.setattr(
        main,
        "real_data",
        [
            listing(1, part="Двигатель", price=100000, completeness="BARE"),
            listing(2, part="Двигатель", price=110000, completeness="BARE"),
            listing(3, part="Двигатель", price=200000, completeness="COMPLETE"),
            listing(4, part="Двигатель", price=210000, completeness="COMPLETE"),
        ],
    )
    for suffix, completeness, median in [
        ("голый столб", "BARE", 105000),
        ("в сборе", "COMPLETE", 205000),
    ]:
        response = await post({"query": f"Двигатель Passat B5 AEB {suffix}"})
        body = response.json()
        assert body["normalized_part"]["completeness"] == completeness
        assert body["external_market"]["count"] == 2
        assert body["shrot47_recommendation"]["recommended_price"] == median
    response = await post(
        {"query": "Двигатель Passat B5 AEB голый столб", "completeness": "COMPLETE"}
    )
    assert response.json()["normalized_part"]["completeness"] == "COMPLETE"


async def test_wrong_side_is_not_comparable(monkeypatch):
    rows = [listing(1, part="Фара"), listing(2, part="Фара")]
    for row in rows:
        row["part_info"]["side"] = "RIGHT"
    monkeypatch.setattr(main, "real_data", rows)
    assert_no_price(await post({"query": "Фара Passat B5 левая"}))


def seed_history(
    path,
    *,
    status="VERIFIED",
    engine_code="AEB",
    observation_type="FINAL_SALE_PRICE",
    evidence=None,
    completeness="STANDARD",
):
    with sqlite3.connect(path) as connection:
        connection.execute(
            "INSERT INTO vehicles (vehicle_id,make,model,generation,engine_code,created_at,updated_at) VALUES (1,'Volkswagen','Passat','B5',?,CURRENT_TIMESTAMP,CURRENT_TIMESTAMP)",
            (engine_code,),
        )
        connection.execute(
            "INSERT INTO parts (part_id,canonical_name,created_at,updated_at) VALUES (1,'Генератор',CURRENT_TIMESTAMP,CURRENT_TIMESTAMP)"
        )
        for index in (1, 2):
            connection.execute(
                """INSERT INTO price_observations
                (observation_type,source_type,vehicle_id,part_id,compatibility_level,compatibility_score,
                 price_kzt,condition,completeness,observed_at,evidence_json,verification_status,created_at)
                VALUES (?,'INTERNAL_CRM',1,1,'HIGH',0.85,30000,'GOOD',?,?,?,?,CURRENT_TIMESTAMP)""",
                (
                    observation_type,
                    completeness,
                    (NOW - timedelta(days=index)).replace(tzinfo=None).isoformat(),
                    evidence if evidence is not None else json.dumps({
                        "source": "crm", "sale_id": index,
                        "evidence_quotes": ["Оплачено 30000"],
                    }),
                    status,
                ),
            )


async def test_internal_history_without_market(monkeypatch, history_database):
    monkeypatch.setattr(main, "real_data", [])
    seed_history(history_database)
    response = await post({"query": "Генератор Passat B5 AEB"})
    body = response.json()
    assert body["status"] == "OK", body
    assert body["shrot47_history"]["verified_sales_count"] == 2
    assert body["shrot47_history"]["last_sale_kzt"] == 30000
    assert body["shrot47_recommendation"]["recommended_price"] == 30000
    assert body["shrot47_recommendation"]["quick_sale_price"] == 25500
    assert len(body["evidence_items"]) == 2


@pytest.mark.parametrize("reference", ["sale_id", "crm_record_id", "call_id", "conversation_id"])
async def test_repeated_internal_event_cannot_supply_two_samples(
    monkeypatch, history_database, reference
):
    monkeypatch.setattr(main, "real_data", [])
    seed_history(history_database, evidence=json.dumps({
        "source": "crm", reference: 1, "evidence_quotes": ["Оплачено 30000"],
    }))
    with sqlite3.connect(history_database) as connection:
        connection.execute("UPDATE price_observations SET price_kzt=50000 WHERE observation_id=2")
    response = await post({"query": "Генератор Passat B5 AEB"})
    assert_no_price(response)
    assert response.json()["shrot47_history"]["verified_sales_count"] == 1
    assert response.json()["shrot47_history"]["last_sale_kzt"] == 30000


async def test_unknown_history_completeness_is_standard(monkeypatch, history_database):
    monkeypatch.setattr(main, "real_data", [])
    seed_history(history_database, completeness="UNKNOWN")
    response = await post({"query": "Генератор Passat B5 AEB"})
    assert response.json()["status"] == "OK"
    assert response.json()["shrot47_history"]["verified_sales_count"] == 2
    for completeness in ("BARE", "COMPLETE"):
        assert_no_price(await post({
            "query": "Генератор Passat B5 AEB", "completeness": completeness,
        }))


@pytest.mark.parametrize("query", ["Генератор Audi A4 б5 AEB", "Генератор ауди а4 б5 AEB"])
async def test_audi_cyrillic_generation_does_not_use_passat_prices(monkeypatch, query):
    monkeypatch.setattr(main, "real_data", [listing(), listing(2)])
    response = await post({"query": query})
    assert_no_price(response)
    assert response.json()["normalized_vehicle"]["make"] == "Audi"
    assert response.json()["normalized_vehicle"]["model"] == "A4"


@pytest.mark.parametrize(
    "updates",
    [
        {"status": "QUARANTINE"},
        {"engine_code": "ADR"},
        {"observation_type": "ASKING_PRICE"},
        {"evidence": "[]"},
        {"evidence": "invalid"},
        {"evidence": "{}"},
    ],
)
async def test_unusable_internal_history(monkeypatch, history_database, updates):
    monkeypatch.setattr(main, "real_data", [])
    seed_history(history_database, **updates)
    assert_no_price(await post({"query": "Генератор Passat B5 AEB"}))


async def test_database_failure_returns_503(monkeypatch):
    from src.api import analysis

    async def unavailable(session):
        raise OperationalError("select", {}, Exception("unavailable"))

    monkeypatch.setattr(analysis, "collect_history", unavailable)
    response = await post({"query": "Генератор Passat B5 AEB"})
    assert response.status_code == 503


async def test_ambiguity_and_slang(monkeypatch):
    monkeypatch.setattr(main, "real_data", [])
    response = await post({"query": "сколько поставить за гур на б4"})
    body = response.json()
    assert body["status"] == "AMBIGUOUS_PART_VARIANT"
    assert body["clarifying_questions"]
    assert all(v["recommended_price"] is None for v in body["variant_splits"])


async def test_limits_preserve_order(monkeypatch):
    monkeypatch.setattr(main, "real_data", [listing(), listing(2)])
    response = await post(
        {
            "query": "Генератор Passat B5",
            "manager_overrides": {"min_price_kzt": 35101, "max_price_kzt": 36001},
        }
    )
    recommendation = response.json()["shrot47_recommendation"]
    prices = [
        recommendation[k] for k in ("quick_sale_price", "recommended_price", "upper_market_price")
    ]
    assert prices == sorted(prices)
    assert all(35500 <= p <= 36000 and p % 500 == 0 for p in prices)


async def test_limits_never_invent_price(monkeypatch):
    monkeypatch.setattr(main, "real_data", [])
    assert_no_price(
        await post({"query": "Генератор Passat B5", "manager_overrides": {"min_price_kzt": 30000}})
    )


async def test_overflowing_markup_returns_422(monkeypatch):
    monkeypatch.setattr(main, "real_data", [listing(), listing(2)])
    response = await post(
        {"query": "Генератор Passat B5", "manager_overrides": {"markup_percent": 1e308}}
    )
    assert response.status_code == 422


async def test_empty_history_stays_empty(monkeypatch):
    monkeypatch.setattr(main, "real_data", [])
    response = await post({"query": "Генератор Passat B5"})
    assert_no_price(response)
    assert response.json()["shrot47_history"]["verified_sales_count"] == 0


async def test_outlier_is_not_returned_as_evidence(monkeypatch):
    monkeypatch.setattr(
        main,
        "real_data",
        [
            listing(index, price=price)
            for index, price in enumerate([30000, 31000, 32000, 33000, 500000])
        ],
    )
    response = await post({"query": "Генератор Passat B5"})
    body = response.json()
    assert body["external_market"]["outliers_removed"] == 1
    assert all(item["url"] != "https://example.com/listing/4" for item in body["evidence_items"])


def test_csv_and_database_defaults_are_independent_of_cwd(monkeypatch, tmp_path):
    from src.core.config import Settings
    from src.collectors.csv_importer import CsvImporter

    monkeypatch.chdir(tmp_path)
    settings = Settings(_env_file=None)
    assert settings.market_csv_path.is_absolute()
    assert settings.market_csv_path.exists()
    assert CsvImporter().import_from_file(settings.market_csv_path)
    from sqlalchemy.engine import make_url
    from src.core.config import DATABASE_PATH

    assert make_url(settings.database_url).database == DATABASE_PATH.as_posix()


def test_calculator_does_not_mutate_and_rejects_bad_dates():
    observations = [
        {"price_kzt": 30000, "observed_at": NOW.replace(tzinfo=None)},
        {"price_kzt": 32000, "observed_at": NOW.isoformat()},
        {"price_kzt": 999999, "observed_at": "invalid"},
    ]
    original = copy.deepcopy(observations)
    result = PricingCalculator().calculate_prices(observations, [], analysis_date=NOW)
    assert result["recommended_price_kzt"] == 31000
    assert result["external_count"] == 2
    assert observations == original


def test_zero_iqr_contributes_spread_confidence():
    observations = [{"price_kzt": 30000, "observed_at": NOW, "compatibility_level": "HIGH"}] * 6
    result = PricingCalculator().calculate_prices(observations, [], analysis_date=NOW)
    assert result["confidence_score"] == 75


def test_no_fabricated_engine_code_and_no_spurious_side():
    assert VehicleResolver().resolve("Passat B4 1.9 TDI")[3] is None
    assert PartResolver().resolve("Генератор пассат б5")[1] is None


def test_deduplication_is_request_local():
    deduplication = DeduplicationEngine()
    for _ in range(2):
        assert len(deduplication.deduplicate_listings([listing(), listing()])) == 1
