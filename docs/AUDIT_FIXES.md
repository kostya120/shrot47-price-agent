# Pricing validation and operating rules

## Sources and startup

Install dependencies, run `python scripts/init_db.py`, then start the API using the README commands.
The default database and market CSV paths are relative to the installed project directory,
not the shell's current working directory. `DATABASE_URL` and `MARKET_CSV_PATH` can override them;
use absolute paths for predictable deployment. CSV data is loaded at startup; restart workers
after replacing the file. Rows with malformed integer prices are skipped with a warning.

Only CSV rows explicitly marked `verification_status=VERIFIED` are eligible. Missing status
means unverified. URL, listing ID, nonempty quote, valid observation date, positive price and
resolved vehicle/part attributes must also pass the quality gate. The supplied CSV contains
one unverified row, so it intentionally cannot produce a market price.

`DEMO_MODE=false` is the default. If enabled and no CSV rows exist, synthetic fixtures can be
used; responses with prices include an explicit demonstration notice. Never enable it for
customer quotes. Missing or unverified production data does not trigger a synthetic fallback.

## Request and matching

Existing endpoints and response fields are retained. Empty/whitespace queries, queries longer
than 2000 characters, unsupported condition/completeness values and invalid manager overrides
return HTTP 422. Valid but unresolved requests return `INSUFFICIENT_DATA` with questions.
Make, model, generation and part must be resolved before pricing. Attributes specified by the
request must exist and match on each observation, including engine code, side and position.
Matching a title cannot override an attribute conflict. A displacement such as `1.9 TDI`
does not establish a unique engine code. Known ambiguous variants return questions and null
prices, without invented variant corridors.
Generation slang such as `б5` only supplies a missing make/model; an explicit Audi A4
or Volkswagen Golf is never replaced with Passat.

Completeness precedence is explicit request value, query text, then `STANDARD`.
`UNKNOWN` is treated as `STANDARD`; bare and complete assemblies are never pooled.
CSV side/position can be supplied as `part_info_side` and `part_info_position`.
Condition remains a target-price factor: GOOD/UNKNOWN 1.0, DEFECT 0.8, EXCELLENT 1.15.

Duplicates are removed per request, preferring the newest snapshot of a repeated URL.
Internal observations are deduplicated by source event, vehicle, part attributes and price
type, keeping the newest observation. The most specific available reference is used:
`sale_id`, then `crm_record_id`, `call_id`, or `conversation_id`. Different sales in one
conversation and asking/final prices remain separate observations.
Evidence in the response comes from observations used after IQR filtering. Market `count`
is the accepted count before IQR, and `outliers_removed` reports the removed subset.

## History and math

The API reads existing VERIFIED `price_observations` joined to `vehicles` and `parts`, with
source type INTERNAL_WHATSAPP, INTERNAL_CALL or INTERNAL_CRM. Accepted price types are final
sale, negotiated and asking price. Records need source references in `evidence_json`
(`conversation_id`, `call_id`, `sale_id` or `crm_record_id`) and nonempty `evidence_quotes`.
Reading does not promote records, insert sales or update the database. New WhatsApp/CRM
ingestion is outside this change. Empty history contributes zero observations; a missing
schema or unavailable database returns HTTP 503, rather than silently ignoring history.
The health endpoint remains a process liveness check, not database readiness.

Without sufficient internal weight, two accepted market observations are required.
Internal-only prices require total time-decayed weight >= 1 and at least one final sale.
The sale count counts final sales only; asking prices have their own count. Dates without
time zones are interpreted as UTC. Invalid, future and pre-1990 dates are excluded, never
replaced by the current time. Calculations leave caller-owned observations unchanged.

When no external quartile exists, quick sale is 85% of the recommendation. Prices are rounded
to 500 KZT. Manager markup must be finite and greater than -100%; minimum/maximum must be
nonnegative integer KZT values. All three prices are clamped to the limits, with minimum
rounded up and maximum rounded down to 500 KZT. A corridor with no such value is rejected.
Numerically overflowing adjustments return HTTP 422. Limits never manufacture a price when
the underlying data is insufficient.

## Network access

`/api/`, `/docs`, `/redoc` and `/openapi.json` answer a direct connection from
this computer (`127.0.0.1`) without a key. Any other client, including a request
that arrived through a proxy (`X-Forwarded-For` or `Forwarded`), needs
`PRICE_AGENT_API_KEY` in the `X-API-Key` header or as `Authorization: Bearer`.
The manager page stores that key in the browser tab only. Do not commit it.

## Verification and interface

Run `python -m pytest -q` with Python 3.11+ and Node.js 22+. HTTP tests use a temporary SQLite
database; they do not touch the operator's database. CI runs these tests on pull requests.
UI tests execute the actual evidence rendering code with hostile HTML and URL payloads.
Evidence text uses DOM text properties; only HTTP/HTTPS links are created. HTTP errors are
checked before rendering pricing data. Existing manager HTML markup is retained.
