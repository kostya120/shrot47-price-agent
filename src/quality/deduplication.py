"""Deduplication engine for removing duplicate observations."""

import hashlib
from typing import List, Dict, Any


class DeduplicationEngine:
    """Deduplicates observations by URL, phone hash, and description hash."""

    def __init__(self):
        """Initialize deduplication engine."""
        self.seen_urls = set()
        self.seen_phone_hashes = {}  # phone_hash -> list of observation_ids
        self.seen_description_hashes = {}  # description_hash -> list of observation_ids

    def deduplicate_listings(
        self,
        listings: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """
        Deduplicate listings by URL, seller phone, and description.

        Returns:
            List of unique listings
        """
        unique_listings = []

        for listing in listings:
            url = listing.get("url")
            seller_phone = listing.get("seller_phone")
            description = listing.get("description", "")

            # Skip if URL already seen
            if url and url in self.seen_urls:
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
                if url:
                    self.seen_urls.add(url)
                if phone_hash:
                    if phone_hash not in self.seen_phone_hashes:
                        self.seen_phone_hashes[phone_hash] = []
                    self.seen_phone_hashes[phone_hash].append(listing.get("id"))
                if description_hash:
                    if phone_hash not in self.seen_description_hashes:
                        self.seen_description_hashes[phone_hash] = []
                    self.seen_description_hashes[phone_hash].append(description_hash)

        return unique_listings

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
        self.seen_phone_hashes.clear()
        self.seen_description_hashes.clear()
