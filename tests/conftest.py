"""API tests use isolated SQLite history, never the operator's database."""

import pytest
from sqlalchemy import create_engine
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool

from src.api import main
from src.core.database import Base
import src.models  # noqa: F401


@pytest.fixture(autouse=True)
def history_database(tmp_path):
    path = tmp_path / "history.db"
    sync_engine = create_engine(f"sqlite:///{path}")
    Base.metadata.create_all(sync_engine)
    sync_engine.dispose()
    engine = create_async_engine(f"sqlite+aiosqlite:///{path}", poolclass=NullPool)
    factory = async_sessionmaker(engine, expire_on_commit=False)

    async def session_dependency():
        async with factory() as session:
            yield session

    previous = dict(main.app.dependency_overrides)
    main.app.dependency_overrides[main.history_session] = session_dependency
    yield path
    main.app.dependency_overrides.clear()
    main.app.dependency_overrides.update(previous)
