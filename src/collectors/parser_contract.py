"""Fail-closed adapter: Parser v1.0.0 LIVE SearchResult -> unverified Price Agent candidates.

This bridge never performs network requests and never marks a market listing VERIFIED.
Price Agent must independently review matching, source permission and price evidence.
"""
from datetime import datetime
import hashlib
import json
import os
from pathlib import Path
import re
from typing import Any, Mapping
from urllib.parse import urlsplit

from jsonschema import Draft202012Validator, FormatChecker

from ..normalizers.part_resolver import is_non_sale_offer

ALLOWED_HOSTS = frozenset({"kolesa.kz", "www.kolesa.kz"})
PHONE = re.compile(r"(?:\+?7|8)[\s().-]*\d[\d\s().-]{8,16}")


EMAIL = re.compile(r"[\w.+-]+@[\w.-]+\.[a-z]{2,}", re.I)


def redact_contact(text: str) -> str:
    return EMAIL.sub("[REDACTED_CONTACT]", PHONE.sub("[REDACTED_CONTACT]", text))


def clean_evidence(items: list[dict]) -> list[dict]:
    return [{**item, "quote": redact_contact(item["quote"])} for item in items]


class ParserContractError(ValueError):
    """A parser payload cannot be safely consumed by the Price Agent."""


def _contract_validator() -> Draft202012Validator:
    configured = os.getenv("SHROT47_PARSER_SCHEMA")
    path = Path(configured) if configured else Path(__file__).resolve().parents[2] / "contracts" / "shrot47-contract-v1.schema.json"
    if not path.is_file():
        raise ParserContractError(f"Canonical Parser schema is unavailable: {path}")
    try:
        raw = path.read_bytes()
        if not configured:
            manifest = json.loads(path.with_name("UPSTREAM.json").read_bytes())
            if hashlib.sha256(raw.replace(b"\r\n", b"\n")).hexdigest() != manifest["sha256"]:
                raise ValueError("Bundled Parser schema checksum mismatch")
        schema = json.loads(raw)
    except (OSError, KeyError, ValueError) as exc:
        raise ParserContractError("Could not load canonical Parser schema") from exc
    Draft202012Validator.check_schema(schema)
    return Draft202012Validator(
        {"$schema": schema["$schema"], "$defs": schema["$defs"], "$ref": "#/$defs/SearchResult"},
        format_checker=FormatChecker(),
    )


def _timestamp(value: Any) -> str:
    if not isinstance(value, str):
        raise ParserContractError("Missing observation time")
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ParserContractError("Invalid observation time") from exc
    if parsed.utcoffset() is None:
        raise ParserContractError("Observation time must be timezone-aware")
    return value


def _listing_url(value: Any) -> str:
    if not isinstance(value, str):
        raise ParserContractError("Missing listing URL")
    try:
        parsed = urlsplit(value)
        valid = (
            parsed.scheme == "https"
            and (parsed.hostname or "").lower() in ALLOWED_HOSTS
            and parsed.username is None and parsed.password is None
            and parsed.port in (None, 443)
            and parsed.path not in ("", "/", "/zapchasti/", "/zapchasti")
        )
    except ValueError as exc:
        raise ParserContractError("Invalid listing URL") from exc
    if not valid:
        raise ParserContractError("Listing URL is not an approved Kolesa page")
    return value


def _candidate(listing: Mapping[str, Any], batch: Mapping[str, Any]) -> dict:
    if listing.get("source") != "kolesa_kz" or listing.get("is_synthetic") is not False:
        raise ParserContractError("Synthetic or unknown source cannot enter LIVE import")
    identifier = listing.get("source_listing_id")
    if not isinstance(identifier, str) or not identifier.strip():
        raise ParserContractError("Missing listing ID")
    url = _listing_url(listing.get("url"))
    price = listing.get("observed_price")
    if (listing.get("price_parse_status") != "PARSED" or
            type(price) is not int or price <= 0 or listing.get("currency") != "KZT"):
        raise ParserContractError("Only proved positive KZT prices are candidates")
    evidence = listing.get("evidence")
    price_evidence = [
        item["quote"] for item in evidence
        if
        isinstance(item, dict)
        and item.get("field") in {"observed_price", "raw_price_text", "price"}
        and item.get("location") in {"PRICE_BLOCK", "STRUCTURED_DATA"}
        and isinstance(item.get("quote"), str)
        and (amounts := re.findall(r"(?<!\d)(\d[\d\s]{0,12})\s*(?:₸|тг|kzt|тенге)", item["quote"], re.I))
        and len(amounts) == 1 and int("".join(amounts[0].split())) == price
    ]
    if not price_evidence:
        raise ParserContractError("Missing price evidence")
    title = listing.get("title")
    if not isinstance(title, str) or not title.strip():
        raise ParserContractError("Missing listing title")
    attrs = listing.get("attributes_normalized")
    if not isinstance(attrs, dict):
        raise ParserContractError("Missing normalized attribute map")
    fetched_at = _timestamp(listing.get("fetched_at"))

    # No raw description, phone, seller identity, or unknown vehicle/part guesses.
    part_name = attrs.get("part_name")
    vehicle = {k: attrs.get(k) for k in ("make", "model", "generation", "engine_code",
                                         "year_from", "year_to", "body_type", "engine_volume_l",
                                         "fuel_type", "transmission_type", "transmission_code")}
    part = {k: attrs.get(k) for k in ("side", "position", "oem_number")}
    market_condition = attrs.get("condition")
    condition = "DEFECT" if market_condition in {"FAULTY", "FOR_PARTS"} else "UNKNOWN"
    part.update(canonical_name=part_name, condition=condition, completeness="UNKNOWN")
    return {
        "source": "kolesa_kz",
        "region": listing.get("city"),
        "market_condition": market_condition,
        "listing_id": identifier,
        "url": url,
        "title": redact_contact(title).strip()[:500],
        "listing_status": listing.get("listing_status"),
        "non_sale_offer": is_non_sale_offer(title + " " + (listing.get("description") or "")),
        "price_kzt": price,
        "currency": "KZT",
        "posted_at": fetched_at,
        "vehicle": vehicle,
        "part_canonical_name": part_name,
        "part_info": part,
        "verification_status": "PROBABLE",
        "parser_job_id": batch["job_id"],
        "parser_snapshot_id": listing.get("snapshot_id"),
        "parser_content_hash": listing.get("content_hash"),
        "parser_rules_version": batch["rules_version"],
        "parser_evidence": clean_evidence(evidence),
        "parser_price_quote": redact_contact(price_evidence[0]),
    }


def import_live_candidates(batch: Mapping[str, Any], *, quarantine: list | None = None) -> list[dict]:
    """Validate a whole batch; never silently mix fixtures, sources or bad prices.

    Returns PROBABLE candidates for a separate review gate, not eligible prices.
    """
    if not isinstance(batch, Mapping):
        raise ParserContractError("Expected SearchResult object")
    errors = sorted(_contract_validator().iter_errors(dict(batch)), key=lambda item: tuple(str(part) for part in item.path))
    if errors:
        first = errors[0]
        location = ".".join(str(part) for part in first.path) or "$"
        raise ParserContractError(f"SearchResult violates canonical schema at {location}")
    if (batch.get("schema_version") != "1.0.0" or batch.get("mode") != "LIVE" or
            batch.get("status") not in {"COMPLETED", "PARTIAL_RESULT"}):
        raise ParserContractError("Expected completed LIVE Parser contract v1.0.0")
    statuses = batch.get("source_statuses")
    if not isinstance(statuses, list) or not statuses or any(
        not isinstance(item, dict) or item.get("source") != "kolesa_kz"
        or item.get("status") not in {"OK", "PARTIAL"}
        for item in statuses
    ):
        raise ParserContractError("Unexpected source status")
    listings = batch.get("listings")
    if not isinstance(listings, list) or len(listings) > 100:
        raise ParserContractError("Invalid listings collection")
    result = []
    seen = {}
    for listing in listings:
        if not isinstance(listing, dict):
            raise ParserContractError("Invalid listing record")
        try:
            candidate = _candidate(listing, batch)
        except ParserContractError:
            if (quarantine is None or listing["is_synthetic"] or listing["source"] != "kolesa_kz"
                    or listing["price_parse_status"] == "PARSED"):
                raise
            quarantine.append({
                "source": listing["source"], "listing_id": listing["source_listing_id"],
                "url": _listing_url(listing["url"]), "posted_at": listing["fetched_at"],
                "parser_snapshot_id": listing["snapshot_id"], "parser_job_id": batch["job_id"],
                "parser_content_hash": listing["content_hash"],
                "parser_rules_version": batch["rules_version"],
                "raw_price_text": redact_contact(listing["raw_price_text"] or ""),
                "parser_evidence": clean_evidence(listing["evidence"]),
                "verification_status": "QUARANTINE", "reason": listing["price_parse_status"],
            })
            continue
        key = (candidate["source"], candidate["listing_id"], candidate["parser_snapshot_id"])
        if key in seen:
            if seen[key] != candidate:
                raise ParserContractError("Conflicting records for the same Parser snapshot")
            continue
        seen[key] = candidate
        result.append(candidate)
    return result
