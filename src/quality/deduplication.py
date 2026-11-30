"""Deduplication engine for removing duplicate observations."""

import hashlib
from typing import List, Dict, Any


class DeduplicationEngine:
    """Deduplicates observations by source event, URL, phone and description."""

    def __init__(self):
        """Initialize deduplication engine."""
        self.seen_urls = set()
        self.seen_internal_events = set()
        self.seen_content_hashes = set()
        self.seen_phone_hashes = {}  # phone_hash -> list of observation_ids
        self.seen_description_hashes = {}  # description_hash -> list of observation_ids

    def deduplicate_listings(self, listings: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Deduplicate listings by URL, seller phone, and description.

        Returns:
            List of unique listings
        """
        unique_listings = []
        self.reset()

        for listing in listings:
            event_key = self._internal_event_key(listing)
            if event_key is not None and event_key in self.seen_internal_events:
                continue
            url = listing.get("url")
            evidence = listing.get("evidence_json")
            content_hash = (
                evidence.get("parser_content_hash")
                if isinstance(evidence, dict)
                else None
            )
            seller_phone = listing.get("seller_phone")
            description = listing.get("description", "")

            # Skip if URL or parser content hash already seen
            if url and url in self.seen_urls:
                continue
            if content_hash and content_hash in self.seen_content_hashes:
                continue

            # Calculate phone hash
            phone_hash = None
            if seller_phone:
                phone_hash = self._hash_phone(seller_phone)

            # Calculate description hash
            description_hash = None
            if description:
                description_hash = self._hash_description(description)

            # Check for duplicates by phone + description
            is_duplicate = False
            if phone_hash and description_hash:
                # Check if same phone has similar description
                if phone_hash in self.seen_phone_hashes:
                    phone_desc_hashes = self.seen_description_hashes.get(phone_hash, [])
                    if description_hash in phone_desc_hashes:
                        is_duplicate = True

            if not is_duplicate:
                unique_listings.append(listing)

                # Mark as seen
                if event_key is not None:
                    self.seen_internal_events.add(event_key)
                if url:
                    self.seen_urls.add(url)
                if content_hash:
                    self.seen_content_hashes.add(content_hash)
                if phone_hash:
                    if phone_hash not in self.seen_phone_hashes:
                        self.seen_phone_hashes[phone_hash] = []
                    self.seen_phone_hashes[phone_hash].append(listing.get("id"))
                    if description_hash:
                        if phone_hash not in self.seen_description_hashes:
                            self.seen_description_hashes[phone_hash] = []
                        self.seen_description_hashes[phone_hash].append(description_hash)

        return unique_listings

    @staticmethod
    def _internal_event_key(observation: Dict[str, Any]):
        if observation.get("source_type") not in {
            "INTERNAL_CRM",
            "INTERNAL_CALL",
            "INTERNAL_WHATSAPP",
        }:
            return None
        evidence = observation.get("evidence_json") or {}
        if not isinstance(evidence, dict):
            return None
        # Prefer a specific sale/record over a conversation containing several sales.
        for reference in ("sale_id", "crm_record_id", "call_id", "conversation_id"):
            if evidence.get(reference):
                vehicle = observation.get("vehicle") or {}
                part = observation.get("part") or {}
                completeness = part.get("completeness") or "STANDARD"
                if completeness == "UNKNOWN":
                    completeness = "STANDARD"
                return (
                    reference,
                    str(evidence[reference]),
                    observation.get("observation_type"),
                    tuple(
                        str(vehicle.get(field) or "").casefold()
                        for field in ("make", "model", "generation", "engine_code")
                    ),
                    tuple(
                        str(part.get(field) or "").casefold()
                        for field in ("canonical_name", "side", "position")
                    ),
                    completeness,
                )
        return None

    def _hash_phone(self, phone: str) -> str:
        """Hash phone number for deduplication."""
        # Normalize phone number
        normalized = phone.replace("+", "").replace(" ", "").replace("-", "")
        return hashlib.sha256(normalized.encode()).hexdigest()

    def _hash_description(self, description: str) -> str:
        """Hash description for deduplication."""
        # Normalize: lowercase, remove extra whitespace
        normalized = " ".join(description.lower().split())
        return hashlib.sha256(normalized.encode()).hexdigest()

    def reset(self):
        """Reset deduplication state."""
        self.seen_urls.clear()
        self.seen_internal_events.clear()
        self.seen_content_hashes.clear()
        self.seen_phone_hashes.clear()
        self.seen_description_hashes.clear()
