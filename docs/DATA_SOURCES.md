# Data Sources — Price Agent for «Шрот 47»

## Overview

The Price Agent ingests data from multiple sources: internal sales history (WhatsApp, SendPulse, phone calls) and external market data (Kazakhstan classifieds). All sources are processed through a unified pipeline with quality checks and evidence tracking.

---

## Internal Data Sources

### 1. WhatsApp / SendPulse Conversations

**Platform**: WhatsApp (via SendPulse integration)
**Data format**: JSON export from SendPulse
**Ingestion frequency**: Daily or on-demand
**Data retention**: Full message history preserved (never deleted)

#### Data Structure
```json
{
  "conversations": [
    {
      "conversation_id": "conv_8841",
      "customer_phone": "+77011234567",
      "customer_name": "Азамат",
      "platform": "whatsapp",
      "started_at": "2026-09-15T14:00:00+05:00",
      "messages": [
        {
          "message_id": "msg_1",
          "timestamp": "2026-09-15T14:05:00+05:00",
          "direction": "INBOUND",
          "sender": "CUSTOMER",
          "text": "Салам, почем гена на пассат б5 1.8?"
        },
        {
          "message_id": "msg_2",
          "timestamp": "2026-09-15T14:10:00+05:00",
          "direction": "OUTBOUND",
          "sender": "MANAGER",
          "text": "В наличии привозной Бош 90А, 25 000 тг"
        },
        {
          "message_id": "msg_3",
          "timestamp": "2026-09-15T14:15:00+05:00",
          "direction": "INBOUND",
          "sender": "CUSTOMER",
          "text": "За 22 000 заберу сейчас"
        },
        {
          "message_id": "msg_4",
          "timestamp": "2026-09-15T14:20:00+05:00",
          "direction": "OUTBOUND",
          "sender": "MANAGER",
          "text": "Ок, приезжайте, отложил, оплата прошла"
        }
      ]
    }
  ]
}
```

#### Entity Extraction

The parser extracts:
- **Vehicle**: Make, model, generation, engine code
- **Part**: Canonical name from slang
- **Price type**: ASKING_PRICE, OFFERED_PRICE, FINAL_SALE_PRICE
- **Context**: Condition, completeness, location

#### Price Type Detection

The system detects price type from conversation context:

| Pattern | Price Type | Weight |
|---------|------------|--------|
| Manager states price | ASKING_PRICE | 0.35 |
| Customer offers price | OFFERED_PRICE | 0.75 |
| Agreement reached | NEGOTIATED_PRICE | 0.75 |
| Payment confirmed | FINAL_SALE_PRICE | 1.00 |

**Keywords for FINAL_SALE_PRICE**:
- "оплата прошла", "оплачено", "забрал", "продано", "сделка завершена"

**Keywords for NEGOTIATED_PRICE**:
- "договорились", "согласился", "окей", "ладно" (after price negotiation)

---

### 2. Phone Call Transcriptions

**Platform**: PBX or call recording system
**Data format**: JSON with audio file reference and transcription
**Ingestion frequency**: On-demand or scheduled
**Transcription method**: Whisper (local), Google Speech-to-Text, Azure, or manual

#### Data Structure
```json
{
  "calls": [
    {
      "call_id": "call_12345",
      "customer_phone": "+77011234567",
      "customer_name": "Азамат",
      "timestamp": "2026-10-10T11:30:00+06:00",
      "direction": "INBOUND",
      "duration_sec": 180,
      "audio_file": "/recordings/call_12345.mp3",
      "transcription": {
        "method": "whisper",
        "confidence": 0.92,
        "segments": [
          {
            "speaker": "CUSTOMER",
            "start_time": 0.5,
            "end_time": 3.2,
            "text": "Алло, добрый день"
          },
          {
            "speaker": "MANAGER",
            "start_time": 3.5,
            "end_time": 5.0,
            "text": "Здравствуйте, Шрот 47"
          },
          {
            "speaker": "CUSTOMER",
            "start_time": 5.2,
            "end_time": 8.0,
            "text": "Сколько стоит стартер на Камри 40?"
          },
          {
            "speaker": "MANAGER",
            "start_time": 8.5,
            "end_time": 12.0,
            "text": "У нас есть хороший за 45 тысяч, с гарантией"
          },
          {
            "speaker": "CUSTOMER",
            "start_time": 12.5,
            "end_time": 14.0,
            "text": "Ладно, за 40 заберу"
          },
          {
            "speaker": "MANAGER",
            "start_time": 14.5,
            "end_time": 16.0,
            "text": "Договорились, 40 тысяч"
          }
        ]
      }
    }
  ]
}
```

#### Entity Extraction

Similar to WhatsApp, but with speaker segmentation:
- Extract entities from both CUSTOMER and MANAGER segments
- Track conversation flow to detect price negotiation
- Use speaker information to distinguish ASKING vs OFFERED prices

#### Transcription Accuracy

- **Confidence threshold**: ≥ 0.80 for automatic transcription
- **Low confidence**: Flag for manual review
- **Manual transcription**: Full accuracy, high weight

---

### 3. Internal CRM / Sales Database

**Platform**: Existing CRM system (if any)
**Data format**: SQL export or API
**Ingestion frequency**: Daily sync
**Data type**: Confirmed sales records

#### Data Structure
```json
{
  "sales": [
    {
      "sale_id": "sale_001",
      "customer_id": "cust_123",
      "customer_name": "Азамат",
      "vehicle": "Volkswagen Passat B5 1.8T AEB",
      "part": "Насос гидроусилителя руля",
      "final_price_kzt": 22000,
      "sale_date": "2026-09-15",
      "payment_method": "CASH",
      "manager": "Иван",
      "notes": "Клиент доволен"
    }
  ]
}
```

#### Use in Pricing

CRM sales are treated as `FINAL_SALE_PRICE` with maximum weight (1.00).

---

## External Data Sources

### 1. Kolesa.kz

**Platform**: https://kolesa.kz (largest Kazakhstan classifieds)
**Scraping method**: HTTP requests with 5-second timeout
**Anti-bot protection**: Graceful fallback to fixtures
**Rate limiting**: 10 requests per minute

#### Data Structure (Parsed)
```json
{
  "source": "kolesa_kz",
  "listing_id": "123456789",
  "url": "https://kolesa.kz/a/show/123456789",
  "title": "Насос ГУР на Passat B5",
  "price_kzt": 25000,
  "currency": "KZT",
  "seller_city": "Караганда",
  "seller_phone": "+77011234567",
  "description": "Насос ГУР в хорошем состоянии, работает без проблем",
  "vehicle_info": {
    "make": "Volkswagen",
    "model": "Passat",
    "generation": "B5",
    "year": 1999
  },
  "posted_at": "2026-10-20T10:00:00+06:00"
}
```

#### Scraping Strategy

1. **Search by keywords**: Query Kolesa search API with vehicle + part keywords
2. **Parse listing pages**: Extract title, price, seller info, description
3. **Deduplicate**: By URL, seller phone hash, description hash
4. **Normalize**: Resolve vehicle and part using VehicleResolver/PartResolver
5. **Quality check**: Validate price, exclude "договорная", filter duplicates

#### Anti-Bot Handling

Kolesa.kz blocks datacenter IPs. Strategy:
- **Timeout**: 5 seconds per request
- **On timeout**: Switch to `LocalFixtureCollector`
- **Fallback**: Use realistic market fixtures from `tests/fixtures/kolesa_fixtures.json`
- **No retries**: Do not waste ACU on circumvention attempts

---

### 2. OLX.kz

**Platform**: https://olx.kz (Kazakhstan classifieds)
**Scraping method**: HTTP requests with 5-second timeout
**Anti-bot protection**: Graceful fallback to fixtures
**Rate limiting**: 10 requests per minute

#### Data Structure (Parsed)
```json
{
  "source": "olx_kz",
  "listing_id": "987654321",
  "url": "https://olx.kz/d/offer/987654321",
  "title": "Насос ГУР Passat B5 1.8T",
  "price_kzt": 28000,
  "currency": "KZT",
  "seller_city": "Алматы",
  "seller_phone": "+77021234567",
  "description": "Б/У насос ГУР, оригинал, работающий",
  "vehicle_info": {
    "make": "Volkswagen",
    "model": "Passat",
    "generation": "B5",
    "year": 2000
  },
  "posted_at": "2026-10-18T15:30:00+06:00"
}
```

#### Scraping Strategy

Same as Kolesa.kz:
- Search by keywords
- Parse listing pages
- Deduplicate
- Normalize
- Quality check
- 5-second timeout with fixture fallback

---

### 3. CSV Dump Import

**Platform**: Manual CSV export from other sources
**Data format**: CSV with standardized columns
**Ingestion frequency**: On-demand
**Use case**: Bulk import from partners or legacy systems

#### CSV Format
```csv
source,listing_id,url,title,price_kzt,currency,seller_city,description,make,model,generation,part_name,posted_at
kolesa_kz,123456,https://kolesa.kz/a/123456,Насос ГУР Passat B5,25000,KZT,Караганда,Насос ГУР хороший,Volkswagen,Passat,B5,Насос гидроусилителя руля,2026-10-20
olx_kz,987654,https://olx.kz/d/987654,Генератор Golf 4,30000,KZT,Алматы,Генератор Bosh,Volkswagen,Golf,4,Генератор,2026-10-18
```

#### Import Process

1. Validate CSV format
2. Parse each row
3. Normalize vehicle and part
4. Create `listings` and `listing_snapshots` records
5. Run through Data Quality Gate
6. Create `price_observations` with source=EXTERNAL

---

### 4. Local Fixture Collector (Default)

**Platform**: Local JSON fixtures
**Location**: `tests/fixtures/kazakhstan_market_fixtures.json`
**Use case**: Default fallback when external scraping fails or for testing

#### Fixture Structure
```json
{
  "fixtures": [
    {
      "source": "kolesa_kz",
      "listing_id": "fixture_001",
      "url": "https://kolesa.kz/a/show/999999999",
      "title": "Насос ГУР на Passat B5 1.8T",
      "price_kzt": 25000,
      "currency": "KZT",
      "seller_city": "Караганда",
      "description": "Насос ГУР в хорошем состоянии",
      "vehicle_info": {
        "make": "Volkswagen",
        "model": "Passat",
        "generation": "B5",
        "engine_code": "AEB",
        "year": 1999
      },
      "part_info": {
        "canonical_name": "Насос гидроусилителя руля",
        "category": "Suspension",
        "condition": "GOOD",
        "completeness": "STANDARD"
      },
      "posted_at": "2026-10-20T10:00:00+06:00"
    },
    {
      "source": "olx_kz",
      "listing_id": "fixture_002",
      "url": "https://olx.kz/d/offer/888888888",
      "title": "Генератор VW Golf 4 1.6",
      "price_kzt": 28000,
      "currency": "KZT",
      "seller_city": "Алматы",
      "description": "Генератор Bosch 90A",
      "vehicle_info": {
        "make": "Volkswagen",
        "model": "Golf",
        "generation": "4",
        "engine_code": "BFQ",
        "year": 2002
      },
      "part_info": {
        "canonical_name": "Генератор",
        "category": "Electrical",
        "condition": "GOOD",
        "completeness": "STANDARD"
      },
      "posted_at": "2026-10-18T15:30:00+06:00"
    }
  ]
}
```

#### Fixture Characteristics

- **Realistic prices**: Based on actual Kazakhstan market data
- **Geographic diversity**: Covers major cities (Almaty, Astana, Karaganda, Shymkent)
- **Vehicle diversity**: VW, Audi, Toyota, Mercedes, BMW, Subaru, etc.
- **Part diversity**: Engine, transmission, electrical, suspension, body parts
- **Condition variations**: GOOD, DEFECT, EXCELLENT
- **Completeness variations**: BARE, COMPLETE, STANDARD

#### Advantages

- **Zero dependencies**: No API keys required
- **Instant availability**: No network latency
- **Deterministic**: Same data every time (good for testing)
- **Anti-bot proof**: Not affected by IP blocking

---

## Source Reliability Scoring

Each source in the `sources` table has a `reliability_score` (0-1):

| Source | Base Score | Adjustments |
|--------|-----------|-------------|
| Kolesa.kz | 0.90 | -0.05 if rate-limited frequently |
| OLX.kz | 0.85 | -0.05 if rate-limited frequently |
| WhatsApp | 0.95 | -0.10 if many quarantined observations |
| Call Transcription | 0.80 | -0.20 if low transcription confidence |
| Internal CRM | 1.00 | Trusted source |
| Local Fixtures | 0.70 | For testing/fallback only |

### Score Impact

Reliability score affects:
- Data Quality Gate thresholds (lower score = stricter checks)
- Confidence score calculation (higher score = more weight)
- Deduplication priority (higher score = keep in conflicts)

---

## Data Ingestion Pipeline

### Unified Pipeline

All sources go through the same pipeline:

```
RAW DATA (JSON/CSV/Audio)
  ↓ [Source Adapter]
PARSED DATA (structured)
  ↓ [Entity Extraction]
NORMALIZED DATA (canonical IDs)
  ↓ [Evidence Attachment]
STAGING DATA (pre-quality)
  ↓ [Deduplication Engine]
DEDUPLICATED DATA
  ↓ [Data Quality Gate]
VERIFIED DATA (in pricing)
```

### Source Adapters

Each source has a dedicated adapter in `src/collectors/`:

- `KolesaAdapter`: Kolesa.kz scraping
- `OlxAdapter`: OLX.kz scraping
- `CsvDumpImporter`: CSV bulk import
- `LocalFixtureCollector`: Fixture loader
- `WhatsAppAdapter`: WhatsApp/SendPulse JSON import
- `CallTranscriptionAdapter`: Call transcription import
- `CrmSalesAdapter`: CRM sales import

### Parallel Ingestion

Multiple sources can be ingested in parallel:
- External scraping (Kolesa, OLX) runs in background
- Internal import (WhatsApp, calls) runs on schedule
- No blocking dependencies between sources

---

## Data Freshness Strategy

### External Market Data

- **Refresh frequency**: Daily (configurable)
- **Stale threshold**: 30 days (data older than 30 days is considered stale)
- **Priority**: Recent data gets higher freshness score in confidence calculation

### Internal Sales History

- **Refresh frequency**: Real-time (on new conversation/call)
- **Time-decay**: Weight decays with half-life of 180 days
- **Retention**: Full history preserved indefinitely

### Combined Freshness

The system calculates median age of all observations (external + internal) for the freshness component of confidence score.

---

## Data Privacy and Security

### Phone Number Hashing

- Customer phone numbers are SHA-256 hashed before storage
- Hash is used for deduplication and customer matching
- Original phone numbers are never stored in the database

### Evidence Retention

- Original message text and transcript text are preserved indefinitely
- Evidence is immutable (never deleted)
- Audio files may be archived after 1 year (configurable)

### Access Control

- Admin routes (`/api/v1/admin/*`) require authentication
- Manual review access is restricted to managers
- Audit trail logs all quality decisions

---

## Testing Data Sources

See `tests/fixtures/` for:
- `whatsapp_fixtures.json`: Realistic WhatsApp conversations
- `call_transcription_fixtures.json`: Call transcriptions
- `kazakhstan_market_fixtures.json`: External market fixtures
- `kolesa_fixtures.json`: Kolesa-specific fixtures
- `olx_fixtures.json`: OLX-specific fixtures

Test cases in `tests/test_golden_25_cases.py` use these fixtures to verify end-to-end functionality.
