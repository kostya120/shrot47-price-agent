"""Fail-closed adapter from SHROT47 Kolesa Parser contract v1.0.0 to Price Agent.

This module performs *only* transport-free normalization and preliminary checks.
Consumers must apply the existing compatibility, segment, duplicate, evidence,
and statistical gates before pricing. No synthetic or unapproved listing can pass.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any
from urllib.parse import urlsplit

ALLOWED_HOSTS = frozenset({'kolesa.kz', 'www.kolesa.kz'})
DISQUALIFYING = frozenset({
    'NEEDS_REVIEW_LOW_SCORE', 'PART_TYPE_MISMATCH', 'VEHICLE_MISMATCH',
    'GENERATION_MISMATCH', 'ENGINE_MISMATCH', 'SIDE_MISMATCH', 'POSITION_MISMATCH',
    'TRANSMISSION_MISMATCH', 'OEM_MISMATCH', 'PRICE_MISSING', 'PRICE_NON_NUMERIC',
    'PRICE_ZERO_OR_NEGATIVE', 'PRICE_NEGOTIABLE', 'PRICE_ON_REQUEST',
    'DELIVERY_PRICE', 'RENTAL_PRICE', 'REPAIR_SERVICE', 'KIT_PRICE',
    'WHOLE_VEHICLE', 'WANTED_AD', 'CONDITIONAL_PRICE',
    'STATISTICAL_OUTLIER_SEGMENTED', 'DUPLICATE_GROUPED', 'SEGMENT_MISMATCH',
    'SYNTHETIC_DATA', 'STALE_DATA', 'INVALID_LISTING', 'MANUAL_EXCLUDE',
})

def _safe_url(value: object) -> bool:
    if not isinstance(value, str) or any(ch.isspace() for ch in value):
        return False
    try:
        p = urlsplit(value)
        port = p.port
    except (ValueError, TypeError):
        return False
    return (p.scheme == 'https' and p.hostname in ALLOWED_HOSTS and
            p.username is None and p.password is None and port in (None, 443)
            and p.path not in ('', '/', '/zapchasti/', '/search/'))

def _dated(value: object) -> bool:
    if not isinstance(value, str) or not value:
        return False
    try:
        dt = datetime.fromisoformat(value.replace('Z', '+00:00'))
        return dt.tzinfo is not None and dt.utcoffset() is not None
    except ValueError:
        return False

def _price_evidence(listing: dict[str, Any]) -> bool:
    return any(
        isinstance(item, dict) and
        item.get('field') in {'observed_price', 'raw_price_text', 'price'} and
        item.get('location') in {'PRICE_BLOCK', 'STRUCTURED_DATA'} and
        isinstance(item.get('quote'), str) and bool(item['quote'].strip())
        for item in listing.get('evidence', [])
    )

def _decision_is_eligible(listing: dict[str, Any], decision: dict[str, Any], job_id: str) -> bool:
    reasons = decision.get('reasons')
    if not isinstance(reasons, list) or not reasons:
        return False
    if any(not isinstance(r, dict) or r.get('code') in DISQUALIFYING for r in reasons):
        return False
    return (
        decision.get('schema_version') == '1.0.0' and
        decision.get('job_id') == job_id and
        decision.get('source') == 'kolesa_kz' and
        decision.get('source_listing_id') == listing.get('source_listing_id') and
        decision.get('snapshot_id') == listing.get('snapshot_id') and
        decision.get('included_in_calculation') is True and
        decision.get('match_status') == 'VERIFIED_MATCH' and
        any(r.get('code') == 'MATCH_VERIFIED' for r in reasons)
    )

def eligible_parser_rows(result: dict[str, Any], decisions: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Convert *verified* source observations to legacy Price Agent rows.

    No network access, no write side effects. Does not mark a raw listing verified
    without an explicitly linked decision from the Price Agent.
    """
    if (
        not isinstance(result, dict) or result.get('schema_version') != '1.0.0'
        or result.get('mode') != 'LIVE'
        or result.get('status') not in {'COMPLETED', 'PARTIAL_RESULT'}
        or not isinstance(result.get('listings'), list)
        or not isinstance(decisions, list)
    ):
        return []

    by_key: dict[tuple[str, str], dict[str, Any]] = {}
    for decision in decisions:
        if isinstance(decision, dict):
            key = (decision.get('source_listing_id'), decision.get('snapshot_id'))
            if all(isinstance(v, str) for v in key):
                by_key[key] = decision

    accepted: list[dict[str, Any]] = []
    for listing in result['listings']:
        if not isinstance(listing, dict) or listing.get('source') != 'kolesa_kz':
            continue
        if listing.get('is_synthetic') is not False or listing.get('price_parse_status') != 'PARSED':
            continue
        amount = listing.get('observed_price')
        if type(amount) is not int or amount <= 0 or listing.get('currency') != 'KZT':
            continue
        if not _safe_url(listing.get('url')) or not _dated(listing.get('fetched_at')):
            continue
        observations = listing.get('observations')
        if not isinstance(observations, list) or not observations or any(
            not isinstance(o, dict) or not _safe_url(o.get('url')) for o in observations
        ):
            continue
        if not _price_evidence(listing):
            continue
        attrs = listing.get('attributes_normalized')
        if not isinstance(attrs, dict) or not all(attrs.get(k) for k in ('make', 'model', 'generation', 'part_name')):
            continue
        key = (listing.get('source_listing_id'), listing.get('snapshot_id'))
        decision = by_key.get(key)
        if not decision or not _decision_is_eligible(listing, decision, result.get('job_id', '')):
            continue
        accepted.append({
            'listing_id': listing['source_listing_id'], 'url': listing['url'],
            'source': 'kolesa_kz', 'title': listing.get('title', ''),
            'description': '', 'seller_phone': None,
            'price_kzt': amount, 'posted_at': listing['fetched_at'],
            'verification_status': 'VERIFIED',
            'part_canonical_name': attrs['part_name'],
            'part_info': {'canonical_name': attrs['part_name'],
                          'side': attrs.get('side'), 'position': attrs.get('position'),
                          'condition': attrs.get('condition'), 'completeness': 'STANDARD'},
            'vehicle': {'make': attrs['make'], 'model': attrs['model'],
                        'generation': attrs['generation'], 'engine_code': attrs.get('engine_code')},
        })
    return accepted
