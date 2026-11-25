"""Live Kolesa.kz search adapter to fetch real-time market cards into v1.0.0 SearchResult."""

import asyncio
from datetime import datetime, timezone
import hashlib
import re
from urllib.parse import quote, urljoin
import uuid

import httpx
from bs4 import BeautifulSoup


HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
    "Accept-Language": "ru-RU,ru;q=0.9",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
}


async def search_kolesa_live(query_text: str, max_results: int = 15) -> dict | None:
    """Fetch live search results from Kolesa.kz and package as canonical SearchResult payload."""
    clean_query = query_text.strip()
    if not clean_query:
        return None

    url = f"https://kolesa.kz/zapchasti/prodazha/?_txt_={quote(clean_query)}"
    try:
        async with httpx.AsyncClient(timeout=10.0, follow_redirects=True) as client:
            resp = await client.get(url, headers=HEADERS)
            if resp.status_code != 200:
                return None
            html = resp.text
    except Exception:
        return None

    soup = BeautifulSoup(html, "html.parser")
    listings = []
    seen_ids = set()
    now_iso = datetime.now(timezone.utc).isoformat()

    # Search for all links with /a/show/\d+
    for a in soup.find_all("a", href=re.compile(r"/a/show/\d+")):
        href = a.get("href", "")
        m = re.search(r"/a/show/(\d+)", href)
        if not m:
            continue
        listing_id = m.group(1)
        if listing_id in seen_ids:
            continue

        raw_title = a.get_text(" ", strip=True)
        if not raw_title or len(raw_title) < 4:
            continue

        # Look up price in nearest parent hierarchy
        price_val = None
        price_quote = ""
        parent = a.parent
        for _ in range(5):
            if not parent:
                break
            text_block = parent.get_text(" ", strip=True)
            pm = re.search(r"(\d[\d\s]{0,12})\s*(?:₸|тг|kzt|тенге)", text_block, re.I)
            if pm:
                clean_num = int("".join(pm.group(1).split()))
                if 500 <= clean_num <= 50_000_000:
                    price_val = clean_num
                    price_quote = f"{price_val} ₸"
                    break
            parent = parent.parent

        if not price_val:
            continue

        seen_ids.add(listing_id)
        full_url = urljoin("https://kolesa.kz", href.split("?")[0])
        snap_id = str(uuid.uuid4())
        content_hash = "sha256:" + hashlib.sha256(f"{listing_id}:{price_val}:{raw_title}".encode()).hexdigest()

        listings.append({
            "source": "kolesa_kz",
            "source_listing_id": listing_id,
            "url": full_url,
            "title": raw_title[:300],
            "description": "",
            "raw_price_text": price_quote,
            "observed_price": price_val,
            "currency": "KZT",
            "price_parse_status": "PARSED",
            "attributes_raw": {},
            "attributes_normalized": {
                "condition": "USED_ORIGINAL",
            },
            "evidence": [
                {
                    "field": "observed_price",
                    "location": "PRICE_BLOCK",
                    "quote": price_quote,
                    "extractor_version": "live-html-1.0.0",
                }
            ],
            "city": "Казахстан",
            "published_at": None,
            "listing_status": "ACTIVE",
            "seller_type": "UNKNOWN",
            "extraction_warnings": [],
            "fetched_at": now_iso,
            "snapshot_id": snap_id,
            "content_hash": content_hash,
            "is_synthetic": False,
            "observations": [
                {
                    "seen_at": now_iso,
                    "url": full_url,
                    "snapshot_id": snap_id,
                }
            ],
        })

        if len(listings) >= max_results:
            break

    if not listings:
        return None

    job_id = str(uuid.uuid4())
    return {
        "schema_version": "1.0.0",
        "job_id": job_id,
        "mode": "LIVE",
        "status": "COMPLETED",
        "query": {"raw": clean_query, "normalized": {}, "search_variants": [], "clarifying_questions": []},
        "source_statuses": [{
            "source": "kolesa_kz",
            "status": "OK",
            "reason": None,
            "http_status": 200,
            "retry_after_seconds": None,
            "adapter_version": "live-html-1.0.0",
            "checked_at": now_iso,
        }],
        "fetched_at": now_iso,
        "data_as_of": now_iso,
        "cache": {"hit": False, "cached_at": None, "ttl_seconds": None},
        "warnings": [],
        "counts": {
            "returned": len(listings),
            "seen": len(listings),
            "exact_duplicates_merged": 0,
            "price_missing_or_non_numeric": 0,
            "parse_errors": 0,
        },
        "pagination": {"pages_fetched": 1, "pages_limit": 1, "truncated": False, "truncation_reason": None},
        "rules_version": "1.0.0",
        "listings": listings,
    }
