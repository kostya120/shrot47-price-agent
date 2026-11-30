"""Strict, deterministic Parser candidate gate."""
from copy import deepcopy
from datetime import datetime, timezone

from ..normalizers.part_resolver import is_bundle, is_non_sale_offer


def decide_parser_candidate(candidate: dict, expected_vehicle: dict, expected_part: dict) -> tuple[dict, dict]:
    required_vehicle = ("make", "model", "generation")
    actual_vehicle = candidate.get("vehicle") or {}
    actual_part = candidate.get("part_canonical_name")
    vehicle_ok = all(
        expected_vehicle.get(key) and actual_vehicle.get(key)
        and str(expected_vehicle[key]).casefold() == str(actual_vehicle[key]).casefold()
        for key in required_vehicle
    )
    part_ok = bool(expected_part.get("canonical_name") and actual_part
                   and str(expected_part["canonical_name"]).casefold() == str(actual_part).casefold())
    constraints = [(expected_vehicle, actual_vehicle, key) for key in
                   ("engine_code", "body_type", "engine_volume_l",
                    "fuel_type", "transmission_type", "transmission_code")]
    actual_part_info = candidate.get("part_info") or {}
    constraints += [(expected_part, actual_part_info, key) for key in
                    ("oem_number", "side", "position", "completeness")]
    optional_ok = all(not expected.get(key) or (actual.get(key) and
                      str(expected[key]).casefold() == str(actual[key]).casefold())
                      for expected, actual, key in constraints)
    requested_start = expected_vehicle.get("year_from")
    requested_end = expected_vehicle.get("year_to") or requested_start
    actual_start = actual_vehicle.get("year_from")
    actual_end = actual_vehicle.get("year_to") or actual_start
    years_ok = not (requested_start or requested_end) or (
        actual_start is not None and actual_end is not None
        and actual_start <= (requested_start or requested_end) <= requested_end <= actual_end
    )
    title = candidate.get("title") or ""
    available = candidate.get("listing_status") not in {"INACTIVE", "REMOVED"}
    single_part = not (candidate.get("non_sale_offer") or is_non_sale_offer(title) or is_bundle(title))
    included = bool(vehicle_ok and part_ok and optional_ok and years_ok and available and single_part)
    reasons = ([{"code": "MATCH_VERIFIED", "explanation": "Vehicle generation and part match exactly"}]
               if included else [{"code": "NEEDS_REVIEW_LOW_SCORE", "explanation": "Strict vehicle and part match was not proven"}])
    decision = {
        "schema_version": "1.0.0", "job_id": candidate["parser_job_id"],
        "source": candidate["source"], "source_listing_id": candidate["listing_id"],
        "snapshot_id": candidate["parser_snapshot_id"],
        "match_status": "VERIFIED_MATCH" if included else "NEEDS_REVIEW",
        "relevance_score": 100 if included else 0,
        "included_in_calculation": included, "segment": "UNKNOWN", "reasons": reasons,
        "decided_at": datetime.now(timezone.utc).isoformat(), "decided_by": "RULES",
        "rules_version": candidate["parser_rules_version"], "model_version": None,
    }
    promoted = deepcopy(candidate)
    promoted["verification_status"] = "VERIFIED" if included else "PROBABLE"
    promoted["parser_decision"] = decision
    return decision, promoted
