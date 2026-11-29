"""Live Kolesa.kz search adapter to fetch real-time market cards into v1.0.0 SearchResult."""

from datetime import datetime, timezone
import hashlib
import re
from urllib.parse import quote, urljoin
import uuid

from bs4 import BeautifulSoup
import httpx

from ..normalizers.part_resolver import PartResolver
from ..normalizers.vehicle_resolver import VehicleResolver

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
    "Accept-Language": "ru-RU,ru;q=0.9",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
}

KZ_CITIES = (
    "Алматы",
    "Астана",
    "Караганда",
    "Шымкент",
    "Актобе",
    "Тараз",
    "Павлодар",
    "Усть-Каменогорск",
    "Семей",
    "Атырау",
    "Костанай",
    "Кызылорда",
    "Уральск",
    "Петропавловск",
    "Актау",
    "Темиртау",
    "Туркестан",
    "Кокшетау",
    "Талдыкорган",
    "Экибастуз",
    "Рудный",
)


def _extract_condition(card_text: str) -> str:
    lower = card_text.lower()
    if re.search(r"б/[уy]", lower):
        return "USED_ORIGINAL"
    if re.search(r"\bнов(?:ая|ый|ое)\b", re.sub(r"\bкак\s+нов\w+", "", lower)):
        return "NEW_ORIGINAL"
    return "UNKNOWN"


def _extract_city(card_text: str) -> str | None:
    for city in KZ_CITIES:
        if city in card_text:
            return city
    return None


async def search_kolesa_live(
    query_text: str,
    *,
    make: str | None = None,
    model: str | None = None,
    max_results: int = 50,
) -> dict | None:
    """Fetch live search results from Kolesa.kz and package as canonical SearchResult payload."""
    clean_query = query_text.strip()
    if not clean_query:
        return None

    # Use the general catalog route until model slugs can be verified.
    url = f"https://kolesa.kz/zapchasti/prodazha/?_txt_={quote(clean_query)}"
    try:
        async with httpx.AsyncClient(timeout=12.0, follow_redirects=True) as client:
            resp = await client.get(url, headers=HEADERS)
            if resp.status_code != 200:
                return None
            html = resp.text
    except Exception:
        return None

    soup = BeautifulSoup(html, "html.parser")
    vehicle_resolver = VehicleResolver()
    part_resolver = PartResolver()
    listings = []
    seen_ids = set()
    now_iso = datetime.now(timezone.utc).isoformat()

    for a in soup.find_all("a", href=re.compile(r"/a/show/\d+")):
        href = a.get("href", "")
        m = re.fullmatch(r"/a/show/(\d+)(?:[?#].*)?", href)
        if not m:
            continue
        listing_id = m.group(1)
        if listing_id in seen_ids:
            continue

        raw_title = a.get_text(" ", strip=True)
        if not raw_title or len(raw_title) < 4:
            continue

        card = a.find_parent(class_="a-card")
        if card is None:
            continue
        price_node = card.select_one(".a-card__price")
        if price_node is None or price_node.find_parent(class_="a-card") is not card:
            continue
        price_quote = price_node.get_text(" ", strip=True)
        amount = re.fullmatch(r"(\d+|\d{1,3}(?:\s+\d{3})+)\s*(?:₸|тг|kzt|тенге)", price_quote, re.I)
        if amount is None:
            continue
        price_val = int("".join(amount[1].split()))
        if not 500 <= price_val <= 50_000_000:
            continue

        seen_ids.add(listing_id)
        full_url = urljoin("https://kolesa.kz", f"/a/show/{listing_id}")
        snap_id = str(uuid.uuid4())
        content_hash = "sha256:" + hashlib.sha256(
            f"{listing_id}:{price_val}:{raw_title}".encode()
        ).hexdigest()

        v_make, v_model, v_gen, v_eng, v_year = vehicle_resolver.resolve(raw_title)
        p_name, p_side, p_pos, _ = part_resolver.resolve(raw_title)
        condition_node = card.select_one(".a-card__condition")
        condition = _extract_condition(
            condition_node.get_text(" ", strip=True) if condition_node else raw_title
        )
        city_node = card.select_one(".a-card__city")
        city = _extract_city(city_node.get_text(" ", strip=True)) if city_node else None

        attrs_norm: dict[str, object] = {"condition": condition}
        if v_make:
            attrs_norm["make"] = v_make
        if v_model:
            attrs_norm["model"] = v_model
        if v_gen:
            attrs_norm["generation"] = v_gen
        if v_eng:
            attrs_norm["engine_code"] = v_eng
        if v_year:
            attrs_norm["year_from"] = v_year
        if p_name:
            attrs_norm["part_name"] = p_name
        if p_side in {"LEFT", "RIGHT", "BOTH"}:
            attrs_norm["side"] = p_side
        if p_pos in {"FRONT", "REAR", "CENTER"}:
            attrs_norm["position"] = p_pos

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
            "attributes_normalized": attrs_norm,
            "evidence": [
                {
                    "field": "observed_price",
                    "location": "PRICE_BLOCK",
                    "quote": price_quote,
                    "extractor_version": "live-html-1.0.0",
                }
            ],
            "city": city,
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

    return {
        "schema_version": "1.0.0",
        "job_id": str(uuid.uuid4()),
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
