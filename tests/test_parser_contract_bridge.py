"""Offline parser-to-pricing safety tests. No external Kolesa requests."""
from copy import deepcopy
from datetime import datetime, timezone
import json
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator, FormatChecker

from src.collectors.parser_contract import ParserContractError, import_live_candidates
from src.quality.pipeline import eligible_observations, from_listing
from src.quality.parser_gate import decide_parser_candidate
from src.pricing.calculator import PricingCalculator


def live_batch():
    return {
        "schema_version": "1.0.0",
        "job_id": "11111111-1111-4111-8111-111111111111",
        "mode": "LIVE",
        "status": "COMPLETED",
        "query": {"raw": "Golf 4 generator", "normalized": {}, "search_variants": [], "clarifying_questions": []},
        "source_statuses": [{"source": "kolesa_kz", "status": "OK", "reason": None, "http_status": 200, "retry_after_seconds": None, "adapter_version": "cf-html-1.0.0", "checked_at": "2026-11-22T04:00:00Z"}],
        "fetched_at": "2026-11-22T04:00:00Z",
        "data_as_of": "2026-11-22T04:00:00Z",
        "cache": {"hit": False, "cached_at": None, "ttl_seconds": None},
        "warnings": [],
        "counts": {"returned": 1, "seen": 1, "exact_duplicates_merged": 0, "price_missing_or_non_numeric": 0, "parse_errors": 0},
        "pagination": {"pages_fetched": 1, "pages_limit": 1, "truncated": False, "truncation_reason": None},
        "rules_version": "1.0.0",
        "listings": [{
            "source": "kolesa_kz",
            "source_listing_id": "123",
            "url": "https://kolesa.kz/a/show/123",
            "title": "Генератор Golf 4 1.9 TDI +7 701 234 56 78",
            "description": "Seller data must not transfer",
            "raw_price_text": "35 000 ₸",
            "observed_price": 35000,
            "currency": "KZT",
            "price_parse_status": "PARSED",
            "is_synthetic": False,
            "fetched_at": "2026-11-22T04:00:00Z",
            "snapshot_id": "12345678-1234-1234-1234-123456789abc",
            "content_hash": "sha256:0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef",
            "observations": [{"seen_at": "2026-11-22T04:00:00Z", "url": "https://kolesa.kz/a/show/123", "snapshot_id": "12345678-1234-1234-1234-123456789abc"}],
            "attributes_raw": {},
            "attributes_normalized": {
                "make": "Volkswagen", "model": "Golf", "generation": "4",
                "engine_code": "ALH", "part_name": "Генератор",
            },
            "evidence": [{
                "field": "observed_price", "location": "PRICE_BLOCK",
                "quote": "35 000 ₸", "extractor_version": "cf-html-1.0.0"
            }],
            "city": "Karaganda",
            "published_at": None,
            "listing_status": "ACTIVE",
            "seller_type": "UNKNOWN",
            "extraction_warnings": [],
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
    ("observed_price", 90000),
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


def test_offline_e2e_strict_gate_to_recommendation():
    batch = live_batch()
    second = deepcopy(batch["listings"][0])
    second["source_listing_id"] = "124"
    second["url"] = "https://kolesa.kz/a/show/124"
    second["observed_price"] = 37000
    second["evidence"][0]["quote"] = "37 000 ₸"
    second["snapshot_id"] = "22345678-1234-1234-1234-123456789abc"
    second["content_hash"] = "sha256:1123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef"
    second["observations"] = [{"seen_at": "2026-11-22T04:00:00Z", "url": second["url"], "snapshot_id": second["snapshot_id"]}]
    batch["listings"].append(second)
    batch["counts"]["returned"] = batch["counts"]["seen"] = 2
    expected_vehicle = {"make": "Volkswagen", "model": "Golf", "generation": "4", "engine_code": "ALH"}
    expected_part = {"canonical_name": "Генератор", "completeness": "UNKNOWN"}
    promoted = [decide_parser_candidate(row, expected_vehicle, expected_part)[1]
                for row in import_live_candidates(batch)]
    observations = eligible_observations([from_listing(row) for row in promoted], expected_vehicle, expected_part)
    result = PricingCalculator().calculate_prices(observations, [], analysis_date=datetime(2026, 11, 23, tzinfo=timezone.utc))
    assert result["external_clean_count"] == 2
    assert result["recommended_price_kzt"] > 0


def test_strict_gate_quarantines_engine_mismatch_and_decision_matches_schema():
    candidate = import_live_candidates(live_batch())[0]
    decision, promoted = decide_parser_candidate(
        candidate,
        {"make": "Volkswagen", "model": "Golf", "generation": "4", "engine_code": "AZM"},
        {"canonical_name": "Генератор"},
    )
    assert decision["included_in_calculation"] is False
    assert decision["match_status"] == "NEEDS_REVIEW"
    assert promoted["verification_status"] == "PROBABLE"
    schema = json.loads((Path(__file__).parents[1] / "contracts" / "shrot47-contract-v1.schema.json").read_text(encoding="utf-8"))
    Draft202012Validator({"$schema": schema["$schema"], "$defs": schema["$defs"], "$ref": "#/$defs/ListingDecision"}, format_checker=FormatChecker()).validate(decision)
