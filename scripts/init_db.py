"""Initialize database tables."""

import asyncio
import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.core.database import init_db, engine, Base

# Import all models to register them with Base.metadata
import src.models  # noqa: F401


async def main():
    """Initialize database."""
    print("Initializing database...")
    print(f"Database URL: {engine.url}")
    print(f"Models to create: {len(Base.metadata.tables)}")
    for table_name in Base.metadata.tables.keys():
        print(f"  - {table_name}")
    await init_db()
    print("Database initialized successfully!")


if __name__ == "__main__":
    asyncio.run(main())
