"""Import a Parser result file using the configured Price Agent database."""

import argparse
import asyncio
from datetime import datetime, timezone
import json
from pathlib import Path

from sqlalchemy import Column, MetaData, String, Table, Text, select
from sqlalchemy.dialects.sqlite import insert

from ..core.database import engine
from ..normalizers.part_resolver import PartResolver
from ..normalizers.vehicle_resolver import VehicleResolver
from .parser_contract import ParserContractError, import_live_candidates


snapshots = Table(
    "parser_price_snapshots", MetaData(),
    Column("source", String, primary_key=True),
    Column("listing_id", String, primary_key=True),
    Column("snapshot_id", String, primary_key=True),
    Column("observed_at", String, nullable=False),
    Column("payload", Text, nullable=False),
)


async def latest_candidates(session) -> list[dict]:
    statement = select(snapshots).order_by(snapshots.c.observed_at.desc(), snapshots.c.snapshot_id)
    latest = {}
    for record in (await session.execute(statement)).mappings():
        key = record["source"], record["listing_id"]
        group = latest.setdefault(key, [])
        if not group or group[0]["observed_at"] == record["observed_at"]:
            group.append(record)
    return [
        row for group in latest.values() if len(group) == 1
        if (row := json.loads(group[0]["payload"]))["verification_status"] == "PROBABLE"
    ]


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
        await connection.run_sync(snapshots.metadata.create_all)
        for row in candidates + quarantine:
            statement = insert(snapshots).values(
                source=row["source"], listing_id=row["listing_id"],
                snapshot_id=row["parser_snapshot_id"],
                observed_at=datetime.fromisoformat(row["posted_at"]).astimezone(timezone.utc).isoformat(),
                payload=json.dumps(row, ensure_ascii=False),
            ).on_conflict_do_nothing()
            written = (await connection.execute(statement)).rowcount
            if not written:
                existing = await connection.scalar(select(snapshots.c.payload).where(
                    snapshots.c.source == row["source"],
                    snapshots.c.listing_id == row["listing_id"],
                    snapshots.c.snapshot_id == row["parser_snapshot_id"],
                ))
                if json.loads(existing) != row:
                    raise ParserContractError("Conflicting records for the same Parser snapshot")
            inserted += written
    return {"candidates": len(candidates), "quarantine": len(quarantine), "inserted": inserted}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=Path)
    args = parser.parse_args()
    print(json.dumps(asyncio.run(import_result(json.loads(args.file.read_text(encoding="utf-8"))))))


if __name__ == "__main__":
    main()
