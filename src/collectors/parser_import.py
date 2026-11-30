"""Import a Parser result file using the configured Price Agent database."""

import argparse
import asyncio
import json
from pathlib import Path

from sqlalchemy import Column, Index, MetaData, String, Table, Text, func, inspect, select, update
from sqlalchemy.dialects.sqlite import insert

from ..core.database import engine
from ..core.dates import as_utc
from ..normalizers.part_resolver import PartResolver
from ..normalizers.vehicle_resolver import VehicleResolver
from .parser_contract import ParserContractError, clean_evidence, import_live_candidates, redact_contact


snapshots = Table(
    "parser_price_snapshots", MetaData(),
    Column("source", String, primary_key=True),
    Column("listing_id", String, primary_key=True),
    Column("snapshot_id", String, primary_key=True),
    Column("observed_at", String, nullable=False),
    Column("payload", Text, nullable=False),
)
history_index = Index(
    "ix_parser_snapshot_history", snapshots.c.source, snapshots.c.listing_id,
    snapshots.c.observed_at.desc(),
)


def migrate_snapshots(connection):
    snapshots.metadata.create_all(connection)
    history_index.create(connection, checkfirst=True)


async def latest_candidates(session) -> list[dict]:
    has_table = await session.run_sync(
        lambda sync_obj: inspect(
            sync_obj.get_bind() if hasattr(sync_obj, "get_bind") else sync_obj
        ).has_table(snapshots.name)
    )
    if not has_table:
        return []
    newest = select(
        snapshots, func.rank().over(
            partition_by=(snapshots.c.source, snapshots.c.listing_id),
            order_by=func.replace(snapshots.c.observed_at, "+00:00", "").desc(),
        ).label("recency"),
    ).subquery()
    statement = select(newest).where(newest.c.recency == 1).order_by(newest.c.snapshot_id)
    latest = {}
    for record in (await session.execute(statement)).mappings():
        key = record["source"], record["listing_id"]
        group = latest.setdefault(key, [])
        group.append(record)
    result = []
    for group in latest.values():
        rows = [json.loads(record["payload"]) for record in group]
        row = rows[0]
        if any(_capture_data(item) != _capture_data(row) for item in rows[1:]):
            continue
        if row["verification_status"] != "PROBABLE" or row.get("listing_status") in {"INACTIVE", "REMOVED"}:
            continue
        row["title"] = redact_contact(row["title"])
        row["parser_evidence"] = clean_evidence(row["parser_evidence"])
        row["parser_price_quote"] = redact_contact(row["parser_price_quote"])
        result.append(row)
    return result


def _capture_data(row: dict) -> dict:
    return {
        key: value for key, value in row.items()
        if key not in {"parser_snapshot_id", "parser_job_id", "posted_at"}
    }


async def import_result(batch: dict, database=engine) -> dict:
    quarantine = []
    candidates = import_live_candidates(batch, quarantine=quarantine)
    vehicle_resolver, part_resolver = VehicleResolver(), PartResolver()
    for row in candidates:
        make, model, generation, engine_code, year = vehicle_resolver.resolve(row["title"])
        part, side, position, completeness = part_resolver.resolve(row["title"])
        for key, value in dict(make=make, model=model, generation=generation,
                               engine_code=engine_code, year_from=year).items():
            if row["vehicle"].get(key) is None:
                row["vehicle"][key] = value
        row["part_canonical_name"] = row["part_canonical_name"] or part
        row["part_info"]["canonical_name"] = row["part_canonical_name"]
        for key, value in dict(side=side, position=position).items():
            if row["part_info"].get(key) is None:
                row["part_info"][key] = value
        if completeness and completeness != "STANDARD":
            row["part_info"]["completeness"] = completeness
    inserted = 0
    async with database.begin() as connection:
        await connection.run_sync(migrate_snapshots)
        for row in candidates + quarantine:
            statement = insert(snapshots).values(
                source=row["source"], listing_id=row["listing_id"],
                snapshot_id=row["parser_snapshot_id"],
                observed_at=as_utc(row["posted_at"]).isoformat(),
                payload=json.dumps(row, ensure_ascii=False),
            ).on_conflict_do_nothing()
            written = (await connection.execute(statement)).rowcount
            if not written:
                identity = (
                    snapshots.c.source == row["source"],
                    snapshots.c.listing_id == row["listing_id"],
                    snapshots.c.snapshot_id == row["parser_snapshot_id"],
                )
                existing = await connection.scalar(select(snapshots.c.payload).where(*identity))
                stored = json.loads(existing)
                original = json.loads(existing)
                for field in ("region", "market_condition", "listing_status", "non_sale_offer"):
                    if field in row and field not in stored:
                        stored[field] = row[field]
                stored["parser_evidence"] = clean_evidence(stored["parser_evidence"])
                for field in ("title", "parser_price_quote", "raw_price_text"):
                    if field in stored:
                        stored[field] = redact_contact(stored[field] or "")
                if "vehicle" in stored and "listing_status" not in original:
                    # Rebuild derived attributes from the original contract on legacy replay.
                    for field in ("body_type", "engine_volume_l", "fuel_type",
                                  "transmission_type", "transmission_code", "generation"):
                        stored["vehicle"][field] = row["vehicle"][field]
                    if "market_condition" not in original:
                        stored["part_info"]["condition"] = row["part_info"]["condition"]
                if (_capture_data(stored) != _capture_data(row)
                        or as_utc(stored["posted_at"]) != as_utc(row["posted_at"])):
                    raise ParserContractError("Conflicting records for the same Parser snapshot")
                if stored != original:
                    await connection.execute(update(snapshots).where(*identity).values(
                        payload=json.dumps(stored, ensure_ascii=False),
                    ))
            inserted += written
    return {"candidates": len(candidates), "quarantine": len(quarantine), "inserted": inserted}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=Path)
    args = parser.parse_args()
    print(json.dumps(asyncio.run(import_result(json.loads(args.file.read_text(encoding="utf-8"))))))


if __name__ == "__main__":
    main()
