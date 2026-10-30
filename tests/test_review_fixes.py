"""Regression coverage for vehicle identity and independent evidence."""

import copy

import pytest

from src.compatibility.engine import CompatibilityEngine, CompatibilityLevel
from src.normalizers.vehicle_resolver import VehicleResolver
from src.quality.deduplication import DeduplicationEngine


@pytest.mark.parametrize(
    "query, expected",
    [
        ("Audi A4 б5 AEB", ("Audi", "A4", "B5")),
        ("ауди а4 б5 AEB", ("Audi", "A4", "B5")),
        ("A4 б5 AEB", ("Audi", "A4", "B5")),
        ("а4 б5 AEB", ("Audi", "A4", "B5")),
        ("Volkswagen Golf б5", ("Volkswagen", "Golf", "B5")),
        ("Golf б5", ("Volkswagen", "Golf", "B5")),
        ("б5 AEB", ("Volkswagen", "Passat", "B5")),
        ("гур на б4", ("Volkswagen", "Passat", "B4")),
        ("а6 с5", ("Audi", "A6", "C5")),
    ],
)
def test_generation_shortcut_preserves_explicit_identity(query, expected):
    assert VehicleResolver().resolve(query)[:3] == expected


@pytest.mark.parametrize("query_completeness", [None, "UNKNOWN", "STANDARD"])
@pytest.mark.parametrize(
    "observation_completeness", [None, "UNKNOWN", "STANDARD", "BARE", "COMPLETE"]
)
def test_completeness_defaults_are_symmetric(query_completeness, observation_completeness):
    vehicle = {"make": "Volkswagen", "model": "Passat", "generation": "B5"}
    level, _ = CompatibilityEngine().calculate_compatibility(
        vehicle,
        {"canonical_name": "Генератор", "completeness": query_completeness},
        vehicle,
        {"canonical_name": "Генератор", "completeness": observation_completeness},
    )
    expected = (
        CompatibilityLevel.REJECT
        if observation_completeness in {"BARE", "COMPLETE"}
        else CompatibilityLevel.HIGH
    )
    assert level == expected


def internal_event(**updates):
    row = {
        "source_type": "INTERNAL_CRM",
        "observation_type": "FINAL_SALE_PRICE",
        "vehicle": {"make": "Volkswagen", "model": "Passat", "generation": "B5"},
        "part": {"canonical_name": "Генератор", "completeness": "STANDARD"},
        "evidence_json": {"sale_id": 1},
    }
    row.update(updates)
    return row


def test_same_sale_across_sources_is_one_observation_and_state_resets():
    rows = [internal_event(), internal_event(source_type="INTERNAL_WHATSAPP")]
    original = copy.deepcopy(rows)
    engine = DeduplicationEngine()
    for _ in range(2):
        assert engine.deduplicate_listings(rows) == [rows[0]]
    assert rows == original


@pytest.mark.parametrize(
    "updates",
    [
        {"evidence_json": {"sale_id": 2}},
        {"observation_type": "ASKING_PRICE"},
        {"part": {"canonical_name": "Стартер", "completeness": "STANDARD"}},
        {"part": {"canonical_name": "Генератор", "completeness": "COMPLETE"}},
    ],
)
def test_distinct_sales_parts_and_observation_types_remain(updates):
    rows = [internal_event(), internal_event(**updates)]
    assert DeduplicationEngine().deduplicate_listings(rows) == rows


def test_distinct_sales_in_same_conversation_remain():
    rows = [
        internal_event(evidence_json={"sale_id": sale_id, "conversation_id": 1})
        for sale_id in (1, 2)
    ]
    assert DeduplicationEngine().deduplicate_listings(rows) == rows
