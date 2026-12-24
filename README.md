# Price Agent for «Шрот 47»

Automated price estimation system for auto parts at the salvage yard «Шрот 47» in Karaganda, Kazakhstan.

## Owner-approved release policy (2026-11-30)

Merge, deploy, production operation and client outbound are authorized for Price Agent and its integration after passing release gates. Authorization is not evidence of runtime activation. Require passing CI, independent QA, verified pricing and compatibility, owner-only end-to-end validation, rollback and kill switch. Client outbound must respect consent, channel rules and human handoff. Never send unverified estimates as confirmed prices.

### Target requirements (implementation status must be verified)

- P0: precise part identity; evidence-backed compatibility; cleaning and deduplication; separate KZ and RU market estimates; fail-closed handling of unreliable estimates and source outages; reproducible calculation evidence.
- P1: autonomous price refresh; demand and actual sales analysis; inventory liquidity.
- P2: whole donor vehicle profitability.

Preserve existing implementation and API contracts; reconcile existing PRs and issues before adding work. Platform similarity alone is not proof of compatibility. No fabricated prices or evidence.

## Features

- **Intelligent normalization**: Converts Russian slang (e.g., "гена", "коробас") to canonical part names
- **Multi-source data**: Combines internal sales history (WhatsApp, calls) with external market data (Kolesa.kz, OLX.kz)
- **Mathematical pricing**: IQR outlier filtering, time-decay weighted median, confidence scoring
- **Compatibility detection**: Special rules for ambiguous parts (e.g., VW Passat B4 power steering pump variants)
- **Evidence-first**: Every price observation has verifiable source tracking
- **Autonomous operation**: Reads verified CSV observations and existing SQLite history without API keys. Synthetic fixtures require explicit `DEMO_MODE=true`.

## Quick Start

### Installation

```bash
# Clone repository
cd shrot47-price-agent

# Install dependencies
pip install -e ".[dev]"

# Copy environment configuration
cp .env.example .env

# Create the history tables (does not add sales or market data)
python scripts/init_db.py
# Default database: shrot47.db in the project directory
```

### Running Tests

```bash
# Run all tests
pytest -v

# HTTP, SQLite and pricing regression tests
pytest tests/test_audit_regressions.py -v

# Run golden test suite
pytest tests/test_golden_25_cases.py -v
```

The complete suite also requires Node.js 22+ to execute the UI security regression test.
See [pricing validation and operating rules](docs/AUDIT_FIXES.md) for evidence requirements,
API validation, data loading, demo mode and history availability.

### Starting the Server

```bash
# This computer only. No API key is required.
uvicorn src.api.main:app --reload --host 127.0.0.1 --port 8000

# Local network or a reverse proxy: set PRICE_AGENT_API_KEY in .env first.
# uvicorn src.api.main:app --host 0.0.0.0 --port 8000 --workers 4
```

Requests that do not come directly from this machine are rejected with HTTP 401
unless they send header `X-API-Key` (or `Authorization: Bearer`) matching
`PRICE_AGENT_API_KEY`. A proxy's `X-Forwarded-For` does not count as local access.
`/docs`, `/redoc` and `/openapi.json` use the same rule. The manager page asks
for the key and keeps it in the browser tab, not in the repository.

### Using the API

```bash
# Analyze price
curl -X POST http://localhost:8000/api/v1/price/analyze \
  -H "Content-Type: application/json" \
  -d '{
    "query": "Passat B5 1.8T — двигатель AEB голый столб",
    "condition": "GOOD",
    "completeness": "BARE"
  }'

# Health check
curl http://localhost:8000/api/v1/health
```

### Web UI

Open http://localhost:8000/ in your browser to access the manager dashboard.

## Project Structure

```
shrot47-price-agent/
├── docs/                       # Documentation
│   ├── ARCHITECTURE.md         # System architecture
│   ├── DATA_MODEL.md           # Database schema (20 tables)
│   ├── PRICE_LOGIC.md          # Pricing mathematics
│   ├── MATCHING_AND_SLANG.md   # Normalization and slang
│   ├── CONFIDENCE_AND_QA.md    # Quality assurance
│   ├── DATA_SOURCES.md         # Data ingestion
│   └── CHANGELOG.md            # Version history
├── src/
│   ├── core/                   # Configuration, database
│   ├── models/                 # SQLAlchemy ORM models
│   ├── schemas/                # Pydantic schemas
│   ├── normalizers/            # Vehicle/part resolution
│   ├── compatibility/          # Compatibility engine
│   ├── collectors/             # External market adapters
│   ├── ingestion/              # Internal data pipeline
│   ├── quality/                # Data quality gate
│   ├── pricing/                # Pricing mathematics
│   ├── api/                    # FastAPI routes
│   └── ui/                     # Web interface
├── tests/
│   ├── fixtures/               # Test data
│   ├── test_normalizers.py
│   ├── test_compatibility_b4.py
│   ├── test_pricing_math.py
│   └── test_golden_25_cases.py
├── .env.example
├── pyproject.toml
└── README.md
```

## Key Concepts

### Compatibility Levels

- **EXACT (1.0)**: OEM match or full attribute match
- **HIGH (0.85)**: Make+model+generation+engine match
- **MEDIUM (0.5)**: Platform-shared parts
- **LOW (0.2)**: Weak match
- **REJECT (0.0)**: Incompatible

### Confidence Score

Composite score (0-100) from:
- Sample size (max 30)
- Match quality (max 25)
- Market spread (max 20)
- Internal data (max 15)
- Freshness (max 10)

Levels: HIGH (≥75), MEDIUM (45-74), LOW (<45)

### Special Rule: Passat B4 Power Steering Pump

If query is "Passat B4 — насос ГУР" without engine code or pulley offset:
- Returns `AMBIGUOUS_PART_VARIANT`
- Provides clarifying questions
- Shows separate price corridors for each variant

## Documentation

- [Architecture](docs/ARCHITECTURE.md) — System design and data flow
- [Data Model](docs/DATA_MODEL.md) — Database schema (20 tables)
- [Pricing Logic](docs/PRICE_LOGIC.md) — Mathematical formulas
- [Matching and Slang](docs/MATCHING_AND_SLANG.md) — Normalization details
- [Confidence and QA](docs/CONFIDENCE_AND_QA.md) — Quality assurance
- [Data Sources](docs/DATA_SOURCES.md) — Data ingestion pipeline

## Self-Verification

Before deployment, run:

```bash
# 1. Run all tests
pytest -v --tb=short

# 2. Start server
uvicorn src.api.main:app --host 0.0.0.0 --port 8000 &
sleep 3

# 3. Test Passat B4 ambiguity (should return AMBIGUOUS_PART_VARIANT)
curl -s -X POST http://localhost:8000/api/v1/price/analyze \
  -H "Content-Type: application/json" \
  -d '{"query": "сколько поставить за гур на б4"}' | python3 -m json.tool

# 4. Test full price calculation
curl -s -X POST http://localhost:8000/api/v1/price/analyze \
  -H "Content-Type: application/json" \
  -d '{"query": "Passat B5 1.8T — двигатель AEB голый столб", "condition": "GOOD", "completeness": "BARE"}' | python3 -m json.tool
```

## License

Proprietary — «Шрот 47» (Karaganda, Kazakhstan)

## Contact

For inquiries: info@shrot47.kz
