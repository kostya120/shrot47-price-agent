"""End-to-end QA tests for PA-03 (SQLite, migrations, backup) and PA-04 (pricing, filters, dedup)."""

from contextlib import closing
from datetime import datetime, timedelta, timezone
import sqlite3

from httpx import ASGITransport, AsyncClient
import pytest
from sqlalchemy import create_engine
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from src.api import main
from src.collectors.parser_import import import_result, latest_candidates
from src.core.database import Base
from src.core.sqlite_backup import backup
from src.quality.deduplication import DeduplicationEngine
from src.quality.pipeline import eligible_observations, from_listing


def _live_payload(listing_id: str, price: int, *, days_ago: int = 1, city: str = "Караганда",
                  oem: str | None = "06A903023", condition: str = "USED_ORIGINAL",
                  content_suffix: str | None = None) -> dict:
    fetched = (datetime.now(timezone.utc) - timedelta(days=days_ago)).isoformat()
    suffix = content_suffix or listing_id.zfill(4)
    attrs = {
        "make": "Volkswagen",
        "model": "Golf",
        "generation": "4",
        "engine_code": "ALH",
        "part_name": "Генератор",
        "condition": condition,
    }
    if oem is not None:
        attrs["oem_number"] = oem
    snapshot_id = f"12345678-1234-4123-8123-{listing_id.zfill(12)[-12:]}"
    return {
        "schema_version": "1.0.0",
        "job_id": f"11111111-1111-4111-8111-{listing_id.zfill(12)[-12:]}",
        "mode": "LIVE",
        "status": "COMPLETED",
        "query": {"raw": "генератор golf 4 alh", "normalized": {}, "search_variants": [], "clarifying_questions": []},
        "source_statuses": [{
            "source": "kolesa_kz",
            "status": "OK",
            "reason": None,
            "http_status": 200,
            "retry_after_seconds": None,
            "adapter_version": "cf-html-1.0.0",
            "checked_at": fetched,
        }],
        "fetched_at": fetched,
        "data_as_of": fetched,
        "cache": {"hit": False, "cached_at": None, "ttl_seconds": None},
        "warnings": [],
        "counts": {
            "returned": 1,
            "seen": 1,
            "exact_duplicates_merged": 0,
            "price_missing_or_non_numeric": 0,
            "parse_errors": 0,
        },
        "pagination": {"pages_fetched": 1, "pages_limit": 1, "truncated": False, "truncation_reason": None},
        "rules_version": "1.0.0",
        "listings": [
            {
                "source": "kolesa_kz",
                "source_listing_id": listing_id,
                "url": f"https://kolesa.kz/a/show/{listing_id}",
                "title": "Генератор Volkswagen Golf 4 ALH",
                "description": "",
                "observed_price": price,
                "currency": "KZT",
                "raw_price_text": f"{price} ₸",
                "price_parse_status": "PARSED",
                "attributes_raw": {},
                "attributes_normalized": attrs,
                "city": city,
                "published_at": None,
                "listing_status": "ACTIVE",
                "seller_type": "UNKNOWN",
                "extraction_warnings": [],
                "fetched_at": fetched,
                "snapshot_id": snapshot_id,
                "content_hash": f"sha256:{suffix.encode().hex().ljust(64, '0')[:64]}",
                "is_synthetic": False,
                "evidence": [
                    {
                        "field": "observed_price",
                        "location": "PRICE_BLOCK",
                        "quote": f"{price} ₸",
                        "extractor_version": "cf-html-1.0.0",
                    }
                ],
                "observations": [
                    {
                        "seen_at": fetched,
                        "url": f"https://kolesa.kz/a/show/{listing_id}",
                        "snapshot_id": snapshot_id,
                    }
                ],
            }
        ],
    }


@pytest.mark.asyncio
async def test_legacy_sqlite_without_snapshots_table_returns_empty_and_no_503(monkeypatch, tmp_path):
    db_path = tmp_path / "legacy.db"
    sync_engine = create_engine(f"sqlite:///{db_path.as_posix()}")
    Base.metadata.create_all(sync_engine)
    sync_engine.dispose()

    async_engine = create_async_engine(f"sqlite+aiosqlite:///{db_path.as_posix()}")
    session_factory = async_sessionmaker(async_engine, class_=AsyncSession, expire_on_commit=False)

    async def override_session():
        async with session_factory() as session:
            yield session

    monkeypatch.setattr(main, "real_data", [])
    monkeypatch.setattr(main.settings, "parser_snapshots_enabled", True)
    main.app.dependency_overrides[main.history_session] = override_session
    try:
        async with session_factory() as session:
            assert await latest_candidates(session) == []

        async with AsyncClient(transport=ASGITransport(app=main.app), base_url="http://test") as client:
            response = await client.post("/api/v1/price/analyze", json={"query": "Генератор Golf 4 ALH"})
        assert response.status_code == 200
        assert response.json()["status"] == "INSUFFICIENT_DATA"
    finally:
        main.app.dependency_overrides.clear()
        await async_engine.dispose()


def test_backup_creates_parent_directory_and_verifies_integrity(tmp_path):
    source = tmp_path / "prices.db"
    target = tmp_path / "nested" / "backups" / "prices-backup.db"
    with closing(sqlite3.connect(source)) as conn:
        conn.execute("CREATE TABLE t (id INTEGER PRIMARY KEY, val TEXT)")
        conn.execute("INSERT INTO t VALUES (1, 'ok')")
        conn.commit()
    backup(source, target)
    assert target.exists()
    with closing(sqlite3.connect(target)) as restored:
        assert restored.execute("SELECT val FROM t").fetchone() == ("ok",)


def test_dedup_eliminates_identical_content_hash_across_listing_ids():
    first = _live_payload("1001", 35000, content_suffix="aaaa")["listings"][0]
    second = _live_payload("1002", 35000, content_suffix="aaaa")["listings"][0]
    from src.collectors.parser_contract import import_live_candidates

    candidates = [
        *import_live_candidates(_live_payload("1001", 35000, content_suffix="aaaa")),
        *import_live_candidates(_live_payload("1002", 35000, content_suffix="aaaa")),
    ]
    for c in candidates:
        c["verification_status"] = "VERIFIED"
    vehicle = {"make": "Volkswagen", "model": "Golf", "generation": "4", "engine_code": "ALH"}
    part = {"canonical_name": "Генератор", "completeness": "STANDARD"}
    eligible = eligible_observations([from_listing(c) for c in candidates], vehicle, part)
    assert len(eligible) == 1
    assert first["source_listing_id"] != second["source_listing_id"]
    # Verify reset() clears content hash state
    engine = DeduplicationEngine()
    assert len(engine.deduplicate_listings([from_listing(c) for c in candidates])) == 1
    assert len(engine.deduplicate_listings([from_listing(c) for c in candidates])) == 1


@pytest.mark.asyncio
async def test_e2e_parser_snapshots_pricing_filters_and_confidence(monkeypatch, tmp_path):
    db_path = tmp_path / "pa04.db"
    sync_engine = create_engine(f"sqlite:///{db_path.as_posix()}")
    Base.metadata.create_all(sync_engine)
    sync_engine.dispose()

    async_engine = create_async_engine(f"sqlite+aiosqlite:///{db_path.as_posix()}")
    # Import: 2 valid recent Karaganda OEM listings, 1 stale (>90d), 1 wrong city, 1 NEW_ORIGINAL, 1 duplicate content
    batches = [
        _live_payload("201", 34000, days_ago=2, city="Караганда", oem="06A903023", content_suffix="b201"),
        _live_payload("202", 38000, days_ago=5, city="Караганда", oem="06A903023", content_suffix="b202"),
        _live_payload("203", 120000, days_ago=120, city="Караганда", oem="06A903023", content_suffix="b203"),
        _live_payload("204", 90000, days_ago=1, city="Алматы", oem="06A903023", content_suffix="b204"),
        _live_payload("205", 150000, days_ago=1, city="Караганда", oem="06A903023", condition="NEW_ORIGINAL", content_suffix="b205"),
        _live_payload("206", 34000, days_ago=2, city="Караганда", oem="06A903023", content_suffix="b201"),
    ]
    for batch in batches:
        await import_result(batch, database=async_engine)

    session_factory = async_sessionmaker(async_engine, class_=AsyncSession, expire_on_commit=False)

    async def override_session():
        async with session_factory() as session:
            yield session

    monkeypatch.setattr(main, "real_data", [])
    monkeypatch.setattr(main.settings, "parser_snapshots_enabled", True)
    main.app.dependency_overrides[main.history_session] = override_session
    try:
        async with AsyncClient(transport=ASGITransport(app=main.app), base_url="http://test") as client:
            resp = await client.post(
                "/api/v1/price/analyze",
                json={"query": "Генератор Golf 4 ALH", "oem_number": "06A903023", "region": "Караганда"},
            )
        assert resp.status_code == 200
        body = resp.json()
        assert body["status"] == "OK"
        assert body["external_market"]["count"] == 2
        assert body["external_market"]["median_kzt"] == 36000
        rec = body["shrot47_recommendation"]
        assert rec["quick_sale_price"] <= rec["recommended_price"] <= rec["upper_market_price"]
        assert rec["recommended_price"] == 36000
        assert rec["confidence_level"] in {"LOW", "MEDIUM", "HIGH"}
        assert 0 <= rec["confidence_score"] <= 100
    finally:
        main.app.dependency_overrides.clear()
        await async_engine.dispose()
