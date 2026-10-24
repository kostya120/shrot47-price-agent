# Confidence and Data Quality — Price Agent for «Шрот 47»

## Overview

The system uses a multi-layered quality assurance framework to ensure that only reliable price observations participate in pricing calculations. This includes:

1. **Evidence tracking** — every observation must have a verifiable source
2. **Data Quality Gate** — automatic validation rules
3. **Confidence scoring** — composite 0-100 score for recommendations
4. **Quarantine/Rejection** — isolation of suspicious data

---

## Evidence-First Principle

### Mandatory Evidence Fields

Every `price_observations` record MUST include `evidence_json` with verifiable source references.

#### External Market Evidence
```json
{
  "source": "kolesa_kz",
  "listing_snapshot_id": 567,
  "url": "https://kolesa.kz/a/show/123456789",
  "platform_listing_id": "123456789",
  "evidence_quotes": ["Насос ГУР на Passat B5, 25000 тг"],
  "timestamp": "2026-10-20T15:30:00+06:00"
}
```

#### WhatsApp Evidence
```json
{
  "source": "whatsapp_sendpulse",
  "conversation_id": "conv_8841",
  "message_ids": ["msg_1", "msg_2", "msg_4"],
  "evidence_quotes": [
    "почем гена на пассат б5 1.8?",
    "В наличии привозной Бош 90А, 25 000 тг",
    "Ок, приезжайте, отложил, оплата прошла"
  ],
  "timestamp": "2026-09-15T14:22:10+05:00"
}
```

#### Call Transcription Evidence
```json
{
  "source": "internal_call",
  "call_id": "call_12345",
  "transcript_id": 42,
  "evidence_quotes": [
    "Клиент: Сколько стоит стартер на Camry 40?",
    "Менеджер: У нас есть за 45 тысяч, хороший, с гарантией",
    "Клиент: Ладно, за 40 заберу",
    "Менеджер: Договорились, 40 тысяч"
  ],
  "timestamp": "2026-10-10T11:45:00+06:00"
}
```

### Evidence Validation Rules

The Data Quality Gate rejects observations that:

1. **Missing `evidence_json`** → `REJECTED`
2. **Empty `evidence_quotes` array** → `REJECTED`
3. **Missing `url` for external sources** → `REJECTED`
4. **Missing `conversation_id` or `call_id` for internal sources** → `REJECTED`
5. **Invalid timestamps** (future dates, unreasonable dates like 1970) → `REJECTED`

---

## Data Quality Gate

### Pipeline: RAW → PARSED → NORMALIZED → STAGING → QA → VERIFIED

```
RAW (ingested from external sources or internal systems)
  ↓ [entity extraction, parsing]
PARSED (structured with extracted entities)
  ↓ [normalization: vehicle_id, part_id, slang resolution]
NORMALIZED (canonical identifiers assigned)
  ↓ [evidence attachment, initial validation]
STAGING (ready for quality checks)
  ↓ [Data Quality Gate validation]
QA (quarantine or rejection decision)
  ↓ [passed checks]
VERIFIED (participates in pricing calculations)
```

### Validation Rules

#### Rule 1: Vehicle Resolution
- **PASS**: `vehicle_id` is not NULL
- **QUARANTINE**: Vehicle could not be resolved (e.g., "мотор на что-то")
- **REJECT**: If vehicle is required for the part type (e.g., engine needs specific make/model)

#### Rule 2: Part Resolution
- **PASS**: `part_id` is not NULL
- **QUARANTINE**: Part could not be resolved from slang
- **REJECT**: If part name is completely missing

#### Rule 3: Price Validity
- **PASS**: `price_kzt > 0` and `price_kzt < 10,000,000` (reasonable upper bound)
- **REJECT**: `price_kzt <= 0` or `price_kzt >= 10,000,000`
- **QUARANTINE**: Suspicious prices (e.g., 1,000 KZT for engine, or 500,000 KZT for small part)

#### Rule 4: Evidence Completeness
- **PASS**: All required evidence fields present
- **REJECT**: Missing mandatory evidence fields

#### Rule 5: Consistency Check
- **PASS**: No contradictions in evidence (e.g., price and part match description)
- **QUARANTINE**: Potential contradictions (e.g., message says "двигатель" but price suggests small part)

#### Rule 6: Duplicate Detection
- **PASS**: Unique observation (not a duplicate)
- **REJECT**: Exact duplicate of existing observation (same source, same price, same timestamp)

#### Rule 7: Compatibility Level
- **PASS**: `compatibility_level` is not `REJECT`
- **REJECT**: `compatibility_level = REJECT` (wrong side, wrong body, incompatible revision)

### Quality Review Log

All quarantine/rejection decisions are logged in `data_quality_reviews`:

| Field | Description |
|-------|-------------|
| observation_id | Reviewed observation |
| previous_status | Status before review (typically QUARANTINE) |
| new_status | Status after review (VERIFIED, QUARANTINE, REJECTED) |
| reason_code | Standardized reason code |
| reason_detail | Human-readable explanation |
| reviewed_by | SYSTEM (automatic) or MANUAL (human review) |

### Reason Codes

| Code | Description |
|------|-------------|
| MISSING_VEHICLE | Could not resolve vehicle from query |
| MISSING_PART | Could not resolve part from query |
| ZERO_PRICE | Price is zero or negative |
| NO_EVIDENCE | Missing or incomplete evidence |
| CONTRADICTION | Contradictory information in evidence |
| OUTLIER | Price outlier (IQR filtering) |
| DUPLICATE | Duplicate of existing observation |
| INCOMPATIBLE | Compatibility level is REJECT |
| SUSPICIOUS_PATTERN | Matches known scam pattern |
| INSUFFICIENT_CONTEXT | Not enough context to verify |

---

## Verification Status Lifecycle

### VERIFIED
- **Definition**: Passed all quality checks, used in pricing calculations
- **Promotion from**: QUARANTINE (after manual review), PROBABLE (after automatic pass)
- **Demotion to**: QUARANTINE (if new evidence contradicts), REJECTED (if proven invalid)

### PROBABLE
- **Definition**: Likely valid but missing minor evidence (e.g., missing engine code)
- **Use in calculations**: Included in statistics but with reduced weight
- **Promotion to**: VERIFIED (when missing evidence is added)
- **Demotion to**: QUARANTINE (if more issues found)

### QUARANTINE
- **Definition**: Suspicious or incomplete, requires manual review
- **Use in calculations**: EXCLUDED from VERIFIED statistics
- **Promotion to**: VERIFIED (after manual review), PROBABLE (partial fix)
- **Demotion to**: REJECTED (if confirmed invalid)

### REJECTED
- **Definition**: Invalid, data poisoning risk
- **Use in calculations**: NEVER used
- **Promotion to**: VERIFIED (only if error in quality gate logic)
- **Final state**: Typically permanent

---

## Confidence Score Formula

The confidence score (0-100) is calculated as described in `PRICE_LOGIC.md`:

$$C = C_{\text{sample}} + C_{\text{match}} + C_{\text{spread}} + C_{\text{internal}} + C_{\text{freshness}}$$

### Component Breakdown

#### Sample Size ($C_{\text{sample}}$, max 30)
- Measures quantity of clean observations
- Encourages larger datasets

#### Match Quality ($C_{\text{match}}$, max 25)
- Rewards exact/OEM matches
- Penalizes weak matches

#### Market Spread ($C_{\text{spread}}$, max 20)
- Rewards tight, consistent markets
- Penalizes volatile prices

#### Internal Data ($C_{\text{internal}}$, max 15)
- Rewards verified sales history
- Encourages building internal database

#### Freshness ($C_{\text{freshness}}$, max 10)
- Rewards recent data
- Penalizes stale information

### Confidence Level Classification

| Level | Score Range | Interpretation |
|-------|------------|----------------|
| HIGH | 75-100 | Strong confidence, price is reliable |
| MEDIUM | 45-74 | Moderate confidence, use with caution |
| LOW | 0-44 | Low confidence, insufficient data |

### Display in UI

The manager web UI displays confidence with visual indicators:
- **HIGH**: Green badge with score
- **MEDIUM**: Yellow badge with score
- **LOW**: Red badge with score

---

## Manual Review Workflow

### Quarantine Queue

Managers can review quarantined observations via:

1. **Web UI**: `/admin/quarantine` (admin-only route)
2. **CLI**: `python -m src.ui.cli review-quarantine`
3. **API**: `GET /api/v1/admin/quarantine` (admin-only)

### Review Actions

For each quarantined observation, managers can:

1. **Approve** → Promote to VERIFIED
2. **Partial approve** → Promote to PROBABLE
3. **Reject** → Demote to REJECTED
4. **Request more info** → Keep in QUARANTINE with note

### Audit Trail

All manual reviews are logged in `data_quality_reviews` with `reviewed_by = MANUAL`.

---

## Special Quality Cases

### Case 1: WhatsApp Price Hierarchy

In a conversation, prices evolve:

**Scenario**:
- msg_1 (customer): "почем гена на пассат б5 1.8?"
- msg_2 (manager): "В наличии привозной Бош 90А, 25 000 тг"
- msg_3 (customer): "За 22 000 заберу сейчас"
- msg_4 (manager): "Ок, приезжайте, отложил, оплата прошла"

**Extraction**:
1. From msg_2: `ASKING_PRICE = 25000` (weight = 0.35)
2. From msg_3: `OFFERED_PRICE = 22000` (weight = 0.75)
3. From msg_4: `FINAL_SALE_PRICE = 22000` (weight = 1.00)

**Quality Gate**:
- All three observations share the same `evidence_json` with all 4 message IDs
- FINAL_SALE_PRICE gets highest weight in time-decay calculation
- ASKING_PRICE is kept for historical context but with lower weight

### Case 2: Negotiated Price vs Final Price

If there's a negotiation but no confirmation:

**Scenario**:
- Manager: "45 000 тг"
- Customer: "Давай за 40"
- Manager: "Хорошо, 40"

**Extraction**:
- `NEGOTIATED_PRICE = 40000` (weight = 0.75)
- No `FINAL_SALE_PRICE` because payment confirmation is missing

**Quality Gate**:
- Marked as PROBABLE (missing final confirmation)
- Still included in calculations but with reduced weight

### Case 3: External Market "Договорная" Price

**Scenario**:
- Listing title: "Насос ГУР Passat B5"
- Listing price: "Договорная" (contract price)
- Extracted price: 0 (or missing)

**Quality Gate**:
- `REJECTED` due to zero price
- Alternative: If listing description mentions a price in text, extract that

### Case 4: Whole Car Listed as Part

**Scenario**:
- Listing title: "Passat B5 на запчасти"
- Listing price: 500,000 KZT (whole car price)
- Extracted part: "Passat B5" (incorrectly matched as vehicle)

**Quality Gate**:
- IQR filtering will mark as outlier (500,000 KZT vs typical 25,000-40,000 KZT for parts)
- `is_outlier = True`, excluded from VERIFIED statistics

### Case 5: Duplicate Listings

**Scenario**:
- Same seller posts 3 identical listings with same phone and description
- URL 1: https://kolesa.kz/a/111
- URL 2: https://kolesa.kz/a/222
- URL 3: https://kolesa.kz/a/333

**Deduplication Engine**:
- Calculate `seller_phone_hash` → all 3 have same hash
- Calculate `description_hash` → all 3 have same hash
- Keep only 1 observation (first or highest quality)
- Mark others as duplicates, exclude from statistics

---

## Data Quality Metrics

The system tracks quality metrics in `price_analyses`:

| Metric | Description |
|--------|-------------|
| external_count | Total external observations |
| external_outliers_removed | Number filtered by IQR |
| internal_verified_count | Number of internal VERIFIED observations |
| total_observations | external_count + internal_verified_count |
| quarantine_count | Number in QUARANTINE |
| rejected_count | Number REJECTED |
| data_quality_ratio | verified / (verified + quarantine + rejected) |

### Target Quality Metrics

- **Data quality ratio**: ≥ 0.85 (85% of observations are VERIFIED)
- **Outlier rate**: ≤ 0.15 (15% or less are outliers)
- **Quarantine rate**: ≤ 0.10 (10% or less are quarantined)

---

## Test Cases

See `tests/test_quality.py` for:
- Evidence validation tests
- Data Quality Gate rule tests
- Quarantine/rejection logic
- Duplicate detection

Golden test cases #21-25 in `tests/test_golden_25_cases.py` test quality scenarios including:
- IQR outlier rejection (#21)
- Deduplication (#22)
- WhatsApp price hierarchy (#23)
- Manager overrides (#24)
- Insufficient data handling (#25)
