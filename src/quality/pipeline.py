"""One evidence and compatibility gate for CSV, demo and database observations."""

import json

from ..compatibility.engine import CompatibilityEngine
from ..core.dates import as_utc
from .deduplication import DeduplicationEngine
from .gate import DataQualityGate, VerificationStatus


def from_listing(listing: dict) -> dict:
    part = listing.get("part_info") or {}
    vehicle = listing.get("vehicle") or listing.get("vehicle_info") or {}
    name = listing.get("part_canonical_name") or part.get("canonical_name")
    return {
        "price_kzt": listing.get("price_kzt"),
        "observed_at": listing.get("posted_at"),
        "observation_type": "MARKET_LISTING",
        "source_type": "EXTERNAL",
        "source_listing_key": (listing["source"], listing["listing_id"])
        if listing.get("source") and listing.get("listing_id") else None,
        "vehicle": vehicle,
        "part": {
            **part,
            "canonical_name": name,
            "completeness": part.get("completeness", "STANDARD"),
        },
        "part_name": name,
        "condition": part.get("condition", "GOOD"),
        "completeness": part.get("completeness", "STANDARD"),
        "verification_status": listing.get("verification_status"),
        "evidence_json": {
            "source": listing.get("source"),
            "url": listing.get("url"),
            "listing_snapshot_id": listing.get("parser_snapshot_id") or listing.get("listing_id"),
            "parser_evidence": listing.get("parser_evidence", []),
            "evidence_quotes": [listing.get("parser_price_quote") or listing.get("title", "")],
            "parser_job_id": listing.get("parser_job_id"),
            "parser_snapshot_id": listing.get("parser_snapshot_id"),
            "parser_content_hash": listing.get("parser_content_hash"),
            "parser_rules_version": listing.get("parser_rules_version"),
        },
        "seller_phone": listing.get("seller_phone"),
        "description": listing.get("description", ""),
    }


def eligible_observations(observations: list[dict], vehicle: dict, part: dict) -> list[dict]:
    engine = CompatibilityEngine()
    gate = DataQualityGate()
    accepted = []
    for original in observations:
        if original.get("verification_status") != "VERIFIED":
            continue
        observation = dict(original)
        evidence = observation.get("evidence_json")
        if isinstance(evidence, str):
            try:
                evidence = json.loads(evidence)
            except (ValueError, TypeError):
                continue
        observation["evidence_json"] = evidence
        level, score = engine.calculate_compatibility(
            vehicle, part, observation.get("vehicle", {}), observation.get("part", {})
        )
        observation.update(compatibility_level=level.value, compatibility_score=score)
        if gate.validate(observation)[0] != VerificationStatus.VERIFIED:
            continue
        observation["observed_at"] = as_utc(observation["observed_at"])
        observation["url"] = (
            evidence.get("url") if observation["source_type"] == "EXTERNAL" else None
        )
        accepted.append(observation)
    # Prefer the latest snapshot of a listing, with fresh request-local dedup state.
    accepted.sort(key=lambda observation: observation["observed_at"], reverse=True)
    grouped = {}
    unique = []
    for observation in accepted:
        key = observation.get("source_listing_key")
        if key is None:
            unique.append(observation)
            continue
        group = grouped.setdefault(key, [])
        if not group or group[0]["observed_at"] == observation["observed_at"]:
            group.append(observation)
    unique.extend(group[0] for group in grouped.values()
                  if len({item["price_kzt"] for item in group}) == 1)
    return DeduplicationEngine().deduplicate_listings(unique)
