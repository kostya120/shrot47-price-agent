# Architecture — Price Agent for «Шрот 47»

## System Overview

The Price Agent is a production-ready MVP system for automated price estimation of auto parts for the salvage yard «Шрот 47» in Karaganda, Kazakhstan. The system combines:

1. **Internal sales history** from WhatsApp/SendPulse conversations and call transcripts
2. **External market data** from Kazakhstan classifieds (Kolesa.kz, OLX.kz)
3. **Mathematical pricing engine** with IQR outlier filtering and time-decay weighting
4. **Compatibility detection** including special rules for ambiguous parts (e.g., VW Passat B4 power steering pump)

## Design Principles

### 1. Zero External Dependencies (Autonomous Operation)
- **Default database**: SQLite with full SQLAlchemy 2.0 compatibility with PostgreSQL/Supabase
- **Fallback strategy**: When external APIs are unavailable or blocked (anti-bot protection), the system uses rich local fixtures from `tests/fixtures/`
- **Deterministic normalization**: Hybrid regex/dictionary-based resolver works without LLM APIs; LLM enhancement is optional via `.env`

### 2. Evidence-First Approach
- Every price observation MUST have a verifiable source:
  - External: `listing_snapshot_id` + URL + listing_id
  - Internal: `conversation_id` + `message_id` / `call_id` + `evidence_quotes`
- Observations without evidence are marked `QUARANTINE` or `REJECTED` and excluded from VERIFIED calculations

### 3. Deterministic Mathematics
- All calculations (IQR filtering, time-decay weighting, confidence scoring) are pure Python functions
- No probabilistic or LLM-based pricing — reproducible and testable

### 4. Anti-CAPTCHA Protection
- Kazakhstan classifieds (Kolesa.kz, OLX.kz) block datacenter IPs
- Default mode: graceful fallback to local fixtures with 5-second timeout
- No scraping retries or browser automation to avoid wasting ACU

## System Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                         Web Layer                                │
│  ┌──────────────────┐         ┌──────────────────┐              │
│  │  Manager Web UI  │         │   FastAPI REST   │              │
│  │  (HTML/HTMX)     │         │   /api/v1/price/ │              │
│  └────────┬─────────┘         └────────┬─────────┘              │
└───────────┼───────────────────────────┼───────────────────────┘
            │                           │
            ▼                           ▼
┌─────────────────────────────────────────────────────────────────┐
│                      Application Layer                          │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐         │
│  │   Normalizer │  │ Compatibility│  │   Pricing    │         │
│  │   Engine     │  │    Engine    │  │   Engine     │         │
│  └──────┬───────┘  └──────┬───────┘  └──────┬───────┘         │
└─────────┼─────────────────┼─────────────────┼──────────────────┘
          │                 │                 │
          ▼                 ▼                 ▼
┌─────────────────────────────────────────────────────────────────┐
│                      Pipeline Layer                             │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐         │
│  │   WhatsApp   │  │  Call Trans- │  │   External   │         │
│  │   Ingestion  │  │   cription   │  │   Collectors │         │
│  └──────┬───────┘  └──────┬───────┘  └──────┬───────┘         │
└─────────┼─────────────────┼─────────────────┼──────────────────┘
          │                 │                 │
          ▼                 ▼                 ▼
┌─────────────────────────────────────────────────────────────────┐
│                      Quality Layer                              │
│  ┌──────────────┐  ┌──────────────┐                              │
│  │  Deduplica-  │  │  Data Quality│                              │
│  │  tion Engine │  │     Gate     │                              │
│  └──────┬───────┘  └──────┬───────┘                              │
└─────────┼─────────────────┼──────────────────────────────────────┘
          │                 │
          ▼                 ▼
┌─────────────────────────────────────────────────────────────────┐
│                      Data Layer                                 │
│  ┌──────────────────────────────────────────────────────────┐   │
│  │                SQLite (default) / PostgreSQL             │   │
│  │        20 tables: vehicles, parts, price_observations,   │   │
│  │        conversations, messages, calls, transcripts,     │   │
│  │        listings, listings_snapshots, sales, etc.         │   │
│  └──────────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────────┘
```

## Data Flow Pipeline

### Internal History Pipeline (WhatsApp/SendPulse/Calls)

```
RAW (messages.json, call_transcripts.json)
  ↓
PARSED (entity extraction: vehicle, part, price_type)
  ↓
NORMALIZED (canonical vehicle_id, part_id, slang resolution)
  ↓
STAGING (pre-quality with evidence attachment)
  ↓
QA (Data Quality Gate: completeness, consistency checks)
  ↓
VERIFIED (price_observations with verification_status)
```

### External Market Pipeline

```
RAW (scraped HTML/JSON from Kolesa/OLX)
  ↓
PARSED (title, price, vehicle info, seller)
  ↓
NORMALIZED (canonical vehicle_id, part_id)
  ↓
DEDUPLICATED (by URL, listing_id, phone_hash, description_hash)
  ↓
STAGING (listings + listing_snapshots)
  ↓
QA (outlier detection, validity checks)
  ↓
VERIFIED (price_observations with source=EXTERNAL)
```

## Module Responsibilities

### `src/core/`
- Configuration management (`.env` loading)
- Database initialization and session management
- Logging setup

### `src/models/`
- 20 SQLAlchemy 2.0 ORM models
- Async/sync compatibility
- Relationships and constraints

### `src/schemas/`
- Pydantic v2 schemas for API DTOs
- Evidence schemas for source tracking
- Request/response models

### `src/normalizers/`
- `VehicleResolver`: fuzzy matching of make/model/generation/engine
- `PartResolver`: slang dictionary + fuzzy matching
- `WhatsAppParser`: entity extraction from chat logs

### `src/compatibility/`
- `CompatibilityEngine`: compatibility level calculation (EXACT/HIGH/MEDIUM/LOW/REJECT)
- Conflict detection rules (e.g., Passat B4 power steering pump variants)

### `src/collectors/`
- `KolesaAdapter`: Kolesa.kz scraper with 5s timeout
- `OlxAdapter`: OLX.kz scraper with 5s timeout
- `CsvDumpImporter`: bulk import from CSV
- `LocalFixtureCollector`: realistic Kazakhstan market fixtures (default)

### `src/ingestion/`
- WhatsApp/SendPulse conversation import
- Call transcript processing
- Entity extraction from conversational context

### `src/quality/`
- `DeduplicationEngine`: URL, phone, description hash deduplication
- `DataQualityGate`: validation rules, quarantine/rejection logic

### `src/pricing/`
- IQR outlier filtering (Tukey's method)
- Time-decay weighted median (half-life 180 days)
- 3-level price calculation (quick, recommended, upper)
- Confidence score calculation (0-100)

### `src/api/`
- FastAPI routes: `POST /api/v1/price/analyze`, `GET /api/v1/health`
- Request validation and response formatting

### `src/ui/`
- Manager web dashboard (HTML + Tailwind CSS)
- Form for price queries with slang support
- Evidence table display

## Database Schema Design

The schema follows a clear separation of concerns:

1. **Canonical References**: `vehicles`, `parts`, `part_compatibility_rules`
2. **Raw Sources**: `conversations`, `messages`, `calls`, `transcripts`, `listings`, `listing_snapshots`
3. **Business Entities**: `customers`, `requests`, `request_parts`, `sales`
4. **Quality Control**: `data_quality_reviews`, `sources`, `search_queries`
5. **Pricing Core**: `price_observations` (central table), `price_analyses`, `price_recommendations`
6. **Audit**: `agent_runs`, `errors`

See `DATA_MODEL.md` for detailed entity definitions.

## Compatibility Detection Rules

### Compatibility Levels

- **EXACT (1.0)**: OEM match OR full attribute match (make+model+generation+engine_code+side+position+variant+completeness)
- **HIGH (0.85)**: Make+model+generation+engine_family+completeness match
- **MEDIUM (0.5)**: Platform-shared parts (e.g., VW Passat B5 & Audi A4 B5 with same engine code)
- **LOW (0.2)**: Unclear completeness or adjacent generation
- **REJECT (0.0)**: Different body, wrong side, new Chinese duplicate instead of OEM B/U, incompatible revision

### Special Rules

#### Passat B4 Power Steering Pump (Критический тест)
- VW Passat B4 (1993-1997) has structurally incompatible power steering pumps with different pulley hub offsets
- Variants: high offset vs low offset, 1.8/2.0 petrol vs 1.9 TDI, ZF vs Kayaba manufacturers
- **Rule**: If query is "Passat B4 — насос ГУР" without engine code/pulley offset → return `AMBIGUOUS_PART_VARIANT`
- **Response**: Include `clarifying_questions` array AND separate `variant_splits` for each variant's price corridor

## Pricing Mathematics

### IQR Outlier Filtering
For sorted prices $X = \{x_1, x_2, \dots, x_n\}$:
- $Q_1 = 25$th percentile, $Q_3 = 75$th percentile
- $\text{IQR} = Q_3 - Q_1$
- $L_{\text{low}} = \max(Q_1 - 1.5 \times \text{IQR}, 0.35 \times M_{\text{ext}})$
- $L_{\text{high}} = \min(Q_3 + 1.5 \times \text{IQR}, 2.20 \times M_{\text{ext}})$
- Exclude $x_i \notin [L_{\text{low}}, L_{\text{high}}]$

### Time-Decay Weighting
For internal observation $y_j$ with age $\Delta d_j$ days:
- $w_j = w_{\text{type}}(y_j) \times \exp(-\lambda \cdot \Delta d_j)$
- $\lambda = \ln(2) / 180 \approx 0.00385$ (half-life 180 days)
- $w_{\text{type}}$: FINAL_SALE_PRICE=1.0, NEGOTIATED_PRICE=0.75, ASKING_PRICE=0.35

### Price Calculation
- $\alpha = \min(0.70, \frac{\sum w_j}{\sum w_j + 2.5})$ (adaptive internal data confidence)
- $P_{\text{base}} = \alpha \cdot M_{\text{int}} + (1 - \alpha) \cdot M_{\text{ext}}$
- Apply condition/completeness modifier $K_{\text{cond}}$ and manager markup $K_{\text{mgr}}$
- Round to nearest 500 KZT

See `PRICE_LOGIC.md` for complete formulas.

## Testing Strategy

### Golden Test Suite (25+ cases)
- Vehicle/part normalization with slang
- Compatibility detection (including Passat B4 ГУР ambiguity)
- IQR outlier rejection
- Deduplication
- WhatsApp price hierarchy (ASKING → OFFERED → FINAL)
- Manager overrides
- Insufficient data handling

### Test Categories
- `test_normalizers.py`: VehicleResolver, PartResolver, slang dictionary
- `test_compatibility_b4.py`: Passat B4 power steering pump rules
- `test_pricing_math.py`: IQR, time-decay, confidence calculations
- `test_golden_25_cases.py`: End-to-end integration tests

## Deployment

### Local Development
```bash
pip install -e ".[dev]"
pytest -v
uvicorn src.api.main:app --reload
```

### Production
```bash
# Set DATABASE_URL and PRICE_AGENT_API_KEY first. Do not publish the port without the key.
uvicorn src.api.main:app --host 0.0.0.0 --port 8000 --workers 4
```

## Security Considerations

- No API keys in code (use `.env` or a secret manager, and never commit `.env`)
- Network clients need `PRICE_AGENT_API_KEY`. Direct loopback access does not.
- Evidence-first prevents data poisoning
- Quarantine/rejection logic excludes invalid observations
- SQL injection protection via SQLAlchemy ORM
- Input validation via Pydantic schemas
