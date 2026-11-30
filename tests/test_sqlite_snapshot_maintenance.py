from contextlib import closing
import sqlite3

import pytest
from sqlalchemy import create_engine

from src.collectors.parser_import import migrate_snapshots
from src.core.sqlite_backup import backup


def test_existing_database_migration_and_wal_backup(tmp_path):
    source = tmp_path / "prices.db"
    target = tmp_path / "backup.db"
    with closing(sqlite3.connect(source)) as connection:
        connection.execute("PRAGMA journal_mode=WAL")
        connection.execute("CREATE TABLE legacy_prices (price INTEGER)")
        connection.execute("INSERT INTO legacy_prices VALUES (35000)")
        connection.execute(
            "CREATE TABLE parser_price_snapshots (source TEXT, listing_id TEXT, "
            "snapshot_id TEXT, observed_at TEXT, payload TEXT, "
            "PRIMARY KEY (source, listing_id, snapshot_id))"
        )
        connection.execute(
            "INSERT INTO parser_price_snapshots VALUES "
            "('kolesa_kz', '123', 'snapshot', '2026-11-22T04:00:00+00:00', '{}')"
        )
        connection.commit()
        engine = create_engine(f"sqlite:///{source.as_posix()}")
        try:
            with engine.begin() as migration:
                migrate_snapshots(migration)
                migrate_snapshots(migration)
            assert any(row[1] == "ix_parser_snapshot_history" for row in connection.execute(
                "PRAGMA index_list(parser_price_snapshots)"
            ))
            backup(source, target)
            restored_path = tmp_path / "restored.db"
            backup(target, restored_path)
            with closing(sqlite3.connect(restored_path)) as restored:
                assert restored.execute("SELECT price FROM legacy_prices").fetchone() == (35000,)
                assert restored.execute("SELECT listing_id FROM parser_price_snapshots").fetchone() == ("123",)
            with pytest.raises(FileExistsError):
                backup(source, target)
        finally:
            engine.dispose()
