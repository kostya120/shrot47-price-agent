"""Data quality gate for validating price observations."""

from typing import Dict, Any, Optional
from enum import Enum
from datetime import datetime, timezone
from urllib.parse import urlsplit
from ..core.dates import as_utc


class VerificationStatus(Enum):
    """Verification status enumeration."""

    VERIFIED = "VERIFIED"
    PROBABLE = "PROBABLE"
    QUARANTINE = "QUARANTINE"
    REJECTED = "REJECTED"


class ReasonCode(Enum):
    """Reason code for quality decisions."""

    MISSING_VEHICLE = "MISSING_VEHICLE"
    MISSING_PART = "MISSING_PART"
    ZERO_PRICE = "ZERO_PRICE"
    NO_EVIDENCE = "NO_EVIDENCE"
    CONTRADICTION = "CONTRADICTION"
    OUTLIER = "OUTLIER"
    DUPLICATE = "DUPLICATE"
    INCOMPATIBLE = "INCOMPATIBLE"
    SUSPICIOUS_PATTERN = "SUSPICIOUS_PATTERN"
    INSUFFICIENT_CONTEXT = "INSUFFICIENT_CONTEXT"


class DataQualityGate:
    """Validates price observations and assigns verification status."""

    def __init__(self):
        """Initialize data quality gate."""
        pass

    def validate(
        self, observation: Dict[str, Any]
    ) -> tuple[VerificationStatus, Optional[ReasonCode], Optional[str]]:
        """
        Validate a price observation.

        Returns:
            Tuple of (status, reason_code, reason_detail)
        """
        # Rule 1: Evidence completeness
        try:
            observed_at = as_utc(observation.get("observed_at"))
            if observed_at.year < 1990 or observed_at > datetime.now(timezone.utc):
                raise ValueError("Observation date outside valid range")
        except (ValueError, TypeError):
            return (
                VerificationStatus.REJECTED,
                ReasonCode.INSUFFICIENT_CONTEXT,
                "Invalid observation date",
            )

        status, reason_code, reason_detail = self._check_evidence(observation)
        if status != VerificationStatus.VERIFIED:
            return status, reason_code, reason_detail

        # Rule 2: Vehicle resolution
        status, reason_code, reason_detail = self._check_vehicle(observation)
        if status != VerificationStatus.VERIFIED:
            return status, reason_code, reason_detail

        # Rule 3: Part resolution
        status, reason_code, reason_detail = self._check_part(observation)
        if status != VerificationStatus.VERIFIED:
            return status, reason_code, reason_detail

        # Rule 4: Price validity
        status, reason_code, reason_detail = self._check_price(observation)
        if status != VerificationStatus.VERIFIED:
            return status, reason_code, reason_detail

        # Rule 5: Compatibility level
        status, reason_code, reason_detail = self._check_compatibility(observation)
        if status != VerificationStatus.VERIFIED:
            return status, reason_code, reason_detail

        # Rule 6: Consistency check
        status, reason_code, reason_detail = self._check_consistency(observation)
        if status != VerificationStatus.VERIFIED:
            return status, reason_code, reason_detail

        # All checks passed
        return VerificationStatus.VERIFIED, None, None

    def _check_evidence(
        self, observation: Dict[str, Any]
    ) -> tuple[VerificationStatus, Optional[ReasonCode], Optional[str]]:
        """Check evidence completeness."""
        evidence = observation.get("evidence_json")

        if not evidence:
            return VerificationStatus.REJECTED, ReasonCode.NO_EVIDENCE, "Missing evidence_json"

        if isinstance(evidence, str):
            import json

            try:
                evidence = json.loads(evidence)
            except json.JSONDecodeError:
                return (
                    VerificationStatus.REJECTED,
                    ReasonCode.NO_EVIDENCE,
                    "Invalid JSON in evidence_json",
                )

        if not isinstance(evidence, dict):
            return VerificationStatus.REJECTED, ReasonCode.NO_EVIDENCE, "Evidence must be an object"

        # Check for required fields based on source type
        source_type = observation.get("source_type")

        if source_type == "EXTERNAL":
            try:
                url = urlsplit(evidence.get("url") or "")
                safe_url = url.scheme in {"http", "https"} and bool(url.hostname)
            except (ValueError, TypeError):
                safe_url = False
            if not safe_url:
                return (
                    VerificationStatus.REJECTED,
                    ReasonCode.NO_EVIDENCE,
                    "Missing URL for external source",
                )
            if not evidence.get("listing_snapshot_id"):
                return (
                    VerificationStatus.QUARANTINE,
                    ReasonCode.NO_EVIDENCE,
                    "Missing listing_snapshot_id",
                )
        elif source_type in ["INTERNAL_WHATSAPP", "INTERNAL_CALL", "INTERNAL_CRM"]:
            if not any(
                evidence.get(key)
                for key in ("conversation_id", "call_id", "sale_id", "crm_record_id")
            ):
                return (
                    VerificationStatus.REJECTED,
                    ReasonCode.NO_EVIDENCE,
                    "Missing internal source reference",
                )
        else:
            return VerificationStatus.REJECTED, ReasonCode.NO_EVIDENCE, "Unknown source type"

        # Check for evidence quotes
        evidence_quotes = evidence.get("evidence_quotes", [])
        if not isinstance(evidence_quotes, list) or not any(
            isinstance(q, str) and q.strip() for q in evidence_quotes
        ):
            return VerificationStatus.REJECTED, ReasonCode.NO_EVIDENCE, "Missing evidence_quotes"

        return VerificationStatus.VERIFIED, None, None

    def _check_vehicle(
        self, observation: Dict[str, Any]
    ) -> tuple[VerificationStatus, Optional[ReasonCode], Optional[str]]:
        """Check vehicle resolution."""
        vehicle_id = observation.get("vehicle_id")

        vehicle = observation.get("vehicle", {})
        if not vehicle_id and not all(
            vehicle.get(field) for field in ("make", "model", "generation")
        ):
            # Check if vehicle is required for this part type
            # For now, we'll quarantine if vehicle is missing
            return (
                VerificationStatus.QUARANTINE,
                ReasonCode.MISSING_VEHICLE,
                "Could not resolve vehicle",
            )

        return VerificationStatus.VERIFIED, None, None

    def _check_part(
        self, observation: Dict[str, Any]
    ) -> tuple[VerificationStatus, Optional[ReasonCode], Optional[str]]:
        """Check part resolution."""
        part_id = observation.get("part_id")

        if not part_id and not observation.get("part_name"):
            return VerificationStatus.QUARANTINE, ReasonCode.MISSING_PART, "Could not resolve part"

        return VerificationStatus.VERIFIED, None, None

    def _check_price(
        self, observation: Dict[str, Any]
    ) -> tuple[VerificationStatus, Optional[ReasonCode], Optional[str]]:
        """Check price validity."""
        price_kzt = observation.get("price_kzt")

        if type(price_kzt) is not int or price_kzt <= 0:
            return VerificationStatus.REJECTED, ReasonCode.ZERO_PRICE, f"Invalid price: {price_kzt}"

        if price_kzt >= 10_000_000:
            return (
                VerificationStatus.QUARANTINE,
                ReasonCode.SUSPICIOUS_PATTERN,
                f"Suspiciously high price: {price_kzt}",
            )

        if price_kzt < 500:
            return (
                VerificationStatus.QUARANTINE,
                ReasonCode.SUSPICIOUS_PATTERN,
                f"Suspiciously low price: {price_kzt}",
            )

        return VerificationStatus.VERIFIED, None, None

    def _check_compatibility(
        self, observation: Dict[str, Any]
    ) -> tuple[VerificationStatus, Optional[ReasonCode], Optional[str]]:
        """Check compatibility level."""
        compatibility_level = observation.get("compatibility_level")

        if compatibility_level not in {"EXACT", "HIGH"}:
            return (
                VerificationStatus.REJECTED,
                ReasonCode.INCOMPATIBLE,
                "Compatibility level is REJECT",
            )

        return VerificationStatus.VERIFIED, None, None

    def _check_consistency(
        self, observation: Dict[str, Any]
    ) -> tuple[VerificationStatus, Optional[ReasonCode], Optional[str]]:
        """Check for contradictions."""
        # Check if part category matches price range
        # For example, engine should be expensive, small parts should be cheap
        # This is a simplified check

        part_name = observation.get("part_name", "")
        price_kzt = observation.get("price_kzt", 0)

        # If part is "Двигатель" (engine) but price is very low
        if "двигатель" in part_name.lower() and price_kzt < 10000:
            return (
                VerificationStatus.QUARANTINE,
                ReasonCode.CONTRADICTION,
                f"Engine price suspiciously low: {price_kzt}",
            )

        # If part is small (e.g., sensor) but price is very high
        if "датчик" in part_name.lower() and price_kzt > 100000:
            return (
                VerificationStatus.QUARANTINE,
                ReasonCode.CONTRADICTION,
                f"Sensor price suspiciously high: {price_kzt}",
            )

        return VerificationStatus.VERIFIED, None, None
