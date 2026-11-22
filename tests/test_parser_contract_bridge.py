"""Offline parser-to-pricing safety tests. No external Kolesa requests."""
from copy import deepcopy

import pytest

from src.collectors.parser_contract import ParserContractError, import_live_candidates
from src.quality.pipeline import eligible_observations, from_listing


def live_batch():
    return {
        "schema_version": "1.0.0",
        "mode": "LIVE",
        "status": "COMPLETED",
        "source_statuses": [{"source": "kolesa_kz", "status": "OK"}],
        "listings": [{
            "source": "kolesa_kz",
            "source_listing_id": "123",
            "url": "https://kolesa.kz/a/show/123",
            "title": "Генератор Golf 4 1.9 TDI +7 701 234 56 78",
            "description": "Seller data must not transfer",
            "observed_price": 35000,
            "currency": "KZT",
            "price_parse_status": "PARSED",
            "is_synthetic": False,
            "fetched_at": "2026-11-22T04:00:00Z",
            "snapshot_id": "12345678-1234-1234-1234-123456789abc",
            "attributes_normalized": {
                "make": "Volkswagen", "model": "Golf", "generation": "4",
                "engine_code": "ALH", "part_name": "Генератор",
            },
            "evidence": [{
                "field": "observed_price", "location": "PRICE_BLOCK",
                "quote": "35 000 ₸", "extractor_version": "cf-html-1.0.0"
            }],
        }]
    }


def test_valid_batch_is_only_unverified_candidate():
    rows = import_live_candidates(live_batch())
    assert len(rows) == 1
    assert rows[0]["price_kzt"] == 35000
    assert rows[0]["verification_status"] == "PROBABLE"
    assert rows[0]["vehicle"]["engine_code"] == "ALH"
    assert rows[0]["part_info"]["completeness"] == "UNKNOWN"
    assert rows[0]["part_info"]["condition"] == "UNKNOWN"
    assert "description" not in rows[0]
    assert "seller_phone" not in rows[0]
    assert "+7 701" not in rows[0]["title"]


def test_unverified_parser_candidate_never_calculates_price():
    rows = import_live_candidates(live_batch())
    accepted = eligible_observations(
        [from_listing(row) for row in rows],
        {"make": "Volkswagen", "model": "Golf", "generation": "4",
         "engine_code": "ALH"},
        {"canonical_name": "Генератор", "completeness": "UNKNOWN"},
    )
    assert accepted == []


@pytest.mark.parametrize("change", [
    ("mode", "FIXTURE"),
    ("schema_version", "2.0.0"),
    ("status", "SOURCE_BLOCKED"),
])
def test_invalid_batch_header_fails_closed(change):
    batch = live_batch()
    batch[change[0]] = change[1]
    with pytest.raises(ParserContractError):
        import_live_candidates(batch)


@pytest.mark.parametrize("field,value", [
    ("source", "fixture"),
    ("is_synthetic", True),
    ("currency", "USD"),
    ("price_parse_status", "MISSING"),
    ("observed_price", 0),
    ("observed_price", True),
    ("url", "https://not-kolesa.kz/a/show/123"),
    ("url", "https://kolesa.kz.evil.test/a/show/123"),
    ("fetched_at", "2026-11-22T04:00:00"),
    ("evidence", []),
])
def test_invalid_listing_fails_closed(field, value):
    batch = live_batch()
    batch["listings"][0][field] = value
    with pytest.raises(ParserContractError):
        import_live_candidates(batch)


def test_exact_duplicates_deduplicated():
    batch = live_batch()
    batch["listings"].append(deepcopy(batch["listings"][0]))
    assert len(import_live_candidates(batch)) == 1


def test_missing_raw_attrs_does_not_invent_vehicle():
    batch = live_batch()
    batch["listings"][0]["attributes_normalized"] = {}
    rows = import_live_candidates(batch)
    assert rows[0]["vehicle"]["make"] is None
    assert rows[0]["part_canonical_name"] is None
