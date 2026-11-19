"""Vercel-only isolated preview of the audited GitHub pricing engine.

This entrypoint intentionally has no connection to business data, live sources,
or the running Price Agent 1.2.0. It cannot produce real price estimates.
"""

import os
from pathlib import Path

# Set before the shared application imports its database configuration.
os.environ["DATABASE_URL"] = "sqlite+aiosqlite:///:memory:"
os.environ["DEMO_MODE"] = "false"
os.environ["MARKET_CSV_PATH"] = str(Path(__file__).with_name("preview_no_market_data.csv"))

from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from fastapi import Depends, HTTPException
from src.api import main
from src.core.database import Base
from src.schemas.price import PriceAnalysisRequest
import src.models  # Register all ORM models.

app = main.app
# Defense in depth: never permit observations in this preview.
main.real_data = []


async def isolated_preview_history():
    """Create an empty, request-local data store; never use a live database."""
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    try:
        async with engine.begin() as connection:
            await connection.run_sync(Base.metadata.create_all)
        async with AsyncSession(engine) as session:
            yield session
    finally:
        await engine.dispose()


app.dependency_overrides[main.history_session] = isolated_preview_history


@app.get("/preview/status")
async def preview_status():
    return {
        "version": "0.1.0-sc47-bridge",
        "upstream_base_commit": "0a98445e45ca38aeb8d5805b537ed1f0cf5ad013",
        "environment": "isolated_preview",
        "demo_mode": False,
        "observations": 0,
        "live_sources": [],
        "customer_outbound": False,
        "ready_for_customer_quotes": False,
        "legacy_contract": "v1.2 read-only bridge",
    }


@app.get("/health")
async def legacy_health():
    return {"status": "healthy", "service": "Price Agent", "business": "Шрот 47 Караганда",
            "version": "0.1-sc47-bridge", "database": "isolated_in_memory",
            "live_sources": [], "customer_quotes_enabled": False}


@app.get("/preview/smoke")
async def preview_smoke(session: AsyncSession = Depends(isolated_preview_history)):
    """Verify the deployed shared engine with fixed inputs and zero observations."""
    cases = (
        ("resolved_without_data", "Volkswagen Passat B5 1.8T двигатель AEB голый столб", "INSUFFICIENT_DATA"),
        ("ambiguous_variant", "Passat B4 насос ГУР", "AMBIGUOUS_PART_VARIANT"),
        ("audi_abs_variant", "Audi A6 C5 блок ABS", "AMBIGUOUS_PART_VARIANT"),
    )
    results = []
    for name, query, expected in cases:
        result = await main.analyze_price(PriceAnalysisRequest(query=query), session)
        no_price = result.shrot47_recommendation.recommended_price is None
        results.append({"case": name, "status": result.status, "no_price": no_price,
                        "passed": result.status == expected and no_price})
    if not all(item["passed"] for item in results):
        raise HTTPException(500, "Isolated preview smoke checks failed")
    return {"passed": True, "cases": results, "live_sources": []}
