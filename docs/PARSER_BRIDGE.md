# Parser → Price Agent bridge (v1.0.0)

`src/collectors/parser_contract.py` imports completed LIVE SearchResult payloads into **unverified** Price Agent candidate records, without network calls or database writes.

## Contract

```python
from src.collectors.parser_contract import import_live_candidates

candidates = import_live_candidates(parser_search_result)
# candidates[*]["verification_status"] == "PROBABLE"
```

Only actual Kolesa.kz origin, non-synthetic KZT prices, nonzero integers, timezone-aware capture timestamps and price evidence are accepted. Fixture payloads, blocked sources and mixed origins raise `ParserContractError`. Invalid items abort the entire batch.

The adapter deliberately does **not** infer missing vehicle details, part variants, condition or completeness. Descriptions and seller contacts are not copied. Phone and email patterns redact candidate titles, evidence quotes and quarantined price text. Upstream privacy controls remain mandatory.

## Pricing safety

The Price Agent's existing `eligible_observations()` filters everything not `VERIFIED`. Therefore raw parser candidates **never** enter automatic price calculations. Independent compatibility, provenance and manual/QA verification must be completed before any candidate could be promoted. Do not add code that automatically sets `VERIFIED` simply because parsing succeeded.

## Remaining integration work

1. Link an authenticated owner review UI, with the candidate and complete evidence trail, to a controlled promotion action.
2. Use a documented and authorized data channel from the Worker to the Price Agent; do not hardcode Cloudflare Access cookies or owner email.
3. Validate both systems against the same v1.0.0 schema and real permitted fixtures, including ambiguity and negative cases.
4. Keep LIVE Kolesa requests disabled until permission required by their published agreement is documented.

Run offline regression tests: `pytest -q tests/test_parser_contract_bridge.py`.
# PA-02 snapshot import

Run `python -m src.collectors.parser_import result.json` against the configured
Price Agent SQLite database. The command creates the snapshot table, stores valid
listings and quarantines listings with an unparsed price. Replaying the same
snapshot is idempotent.

After the table is initialized, `PARSER_SNAPSHOTS_ENABLED=true` lets price
analysis consider the newest snapshot for each source listing through the existing
compatibility gate. Automated tests run the pinned Worker source and mock its network access.
To test a different revision locally, set `PA02_WORKER_SOURCE`
to the path to the Parser Worker's `cloudflare_worker/src/index.mjs` and run
`python -m pytest tests/test_parser_snapshot_import.py -q`.

Opt-in search requires both `PARSER_SNAPSHOTS_ENABLED=true` and
`LIVE_SEARCH_ENABLED=true`. Both default to false. When enabled, analysis can
write search results to the configured SQLite database.

## PA-03 / PA-04

Before first import on an existing SQLite file, create a verified backup with
`python -m src.core.sqlite_backup shrot47.db prices-backup.db`. This uses SQLite's
online backup API and supports WAL. Use the actual SQLite file from
`DATABASE_URL` if configured. To restore, stop writers, run
`python -m src.core.sqlite_backup prices-backup.db shrot47-restored.db`,
and point `DATABASE_URL` at the restored file before restarting. The command
verifies integrity and refuses to overwrite an existing file.

Import applies an additive, repeatable history-index migration (`init_db()` also runs it). Existing tables
and snapshots remain readable; if `parser_price_snapshots` has not been created yet, `latest_candidates()`
returns an empty list instead of failing analysis. The price API accepts optional `oem_number` and
`region`. Parser observations must be no older than 90 days and must match
explicit OEM and region constraints. Region currently matches the listing city.
The Worker uses explicitly labelled OEM values and a city field when available.
Known incompatible conditions are excluded (`DEFECT` listings are also excluded for `GOOD`/`EXCELLENT` requests),
and cross-listing duplicates with identical `parser_content_hash` are collapsed. For legacy snapshots, replay the
original result to backfill city and condition when those fields were present.
