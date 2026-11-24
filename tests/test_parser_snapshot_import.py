import json
import os
from pathlib import Path
import subprocess

import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import create_async_engine

from src.collectors.parser_import import import_result, latest_candidates, snapshots


@pytest.mark.asyncio
async def test_worker_json_import_history_and_quarantine():
    worker = os.getenv("PA02_WORKER_SOURCE")
    if not worker:
        pytest.skip("PA02_WORKER_SOURCE must point to the Parser Worker source")
    probe = Path(__file__).with_name("parser_worker_result.mjs")
    database = create_async_engine("sqlite+aiosqlite:///:memory:")
    try:
        first, second = [
            json.loads(subprocess.check_output(["node", str(probe), worker, price], encoding="utf-8"))
            for price in ("35000 ₸", "37000 ₸")
        ]
        assert first["counts"]["exact_duplicates_merged"] == 1
        assert await import_result(first, database) == {"candidates": 1, "quarantine": 1, "inserted": 2}
        assert (await import_result(first, database))["inserted"] == 0
        assert (await import_result(second, database))["inserted"] == 2
        async with database.connect() as connection:
            rows = (await connection.execute(select(snapshots))).mappings().all()
            latest = await latest_candidates(connection)
        priced = [json.loads(row["payload"]) for row in rows if row["listing_id"] == "123"]
        assert {row["price_kzt"] for row in priced} == {35000, 37000}
        assert all(row["parser_snapshot_id"] and row["parser_evidence"] for row in priced)
        assert all(row["vehicle"]["make"] and row["part_canonical_name"] for row in priced)
        assert [row["price_kzt"] for row in latest] == [37000]
        assert latest[0]["part_info"]["oem_number"] == "06A903023"
        assert latest[0]["region"] == "Караганда"
        for uncertain in ("06A903023.A", "06A903023/06A903024"):
            result = json.loads(subprocess.check_output(
                ["node", str(probe), worker, "35000 ₸", uncertain], encoding="utf-8"
            ))
            assert "oem_number" not in result["listings"][0]["attributes_normalized"]
    finally:
        await database.dispose()
