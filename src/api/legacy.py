"""Read-only compatibility facade for the public Sc47 1.2 request shape.

Unsupported technical dimensions fail closed rather than being silently dropped.
This facade does not persist runs or implement feedback.
"""
from datetime import datetime, timezone
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, ConfigDict, Field

from ..schemas.price import PriceAnalysisRequest, PriceAnalysisResponse


class LegacyRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    query: str | None = Field(None, max_length=2000)
    make: str | None = Field(None, max_length=80)
    model: str | None = Field(None, max_length=80)
    generation: str | None = Field(None, max_length=40)
    year: int | None = Field(None, ge=1900, le=2100)
    engine: str | None = Field(None, max_length=80)
    engine_code: str | None = Field(None, max_length=40)
    part: str | None = Field(None, max_length=300)
    side: str | None = Field(None, max_length=30)
    position: str | None = Field(None, max_length=30)
    oem: str | None = Field(None, max_length=100)
    variant: str | None = Field(None, max_length=100)


def create_legacy_router(analyze_price, history_session, vehicle_resolver, part_resolver):
    router = APIRouter()

    async def execute(request, session):
        provided = request.model_dump(exclude_none=True)
        structured = [key for key, value in provided.items() if key != "query" and value != ""]
        if request.query and structured:
            raise HTTPException(422, "Передайте либо свободный запрос, либо отдельные поля, чтобы избежать противоречий")
        query = (request.query or " ".join(str(v) for v in (request.part, request.make, request.model, request.generation, request.engine_code) if v)).strip()
        if not query:
            raise HTTPException(422, "Укажите запрос или автомобиль и деталь")
        unsupported = [key for key in ("year", "engine", "side", "position", "oem", "variant") if key in structured]
        if unsupported:
            # No estimate: the current evidence model cannot validate every legacy constraint.
            result = PriceAnalysisResponse(status="INSUFFICIENT_DATA", normalized_vehicle={}, normalized_part={}, external_market={}, shrot47_history={}, shrot47_recommendation={}, clarifying_questions=["Требуется проверка полей: " + ", ".join(unsupported)])
        else:
            if structured:
                actual = vehicle_resolver.resolve(query)
                requested = (request.make, request.model, request.generation, request.engine_code)
                actual_part = part_resolver.resolve(query)[0]
                requested_part = part_resolver.resolve(request.part or "")[0]
                if any(wanted and (got or "").casefold() != wanted.casefold() for wanted, got in zip(requested, actual)) or not requested_part or requested_part != actual_part:
                    raise HTTPException(422, "Структурированные поля не удалось однозначно нормализовать")
            result = await analyze_price(PriceAnalysisRequest(query=query), session)
        vehicle, part = result.normalized_vehicle, result.normalized_part
        market, history, rec = result.external_market, result.shrot47_history, result.shrot47_recommendation
        evidence = [item.model_dump(mode="json") for item in result.evidence_items]
        status = "RECOMMENDED" if result.status == "OK" else result.status
        confidence = rec.confidence_level if rec.confidence_level in {"LOW", "MEDIUM", "HIGH"} else "INSUFFICIENT_DATA"
        confidence_score = (rec.confidence_score or 0) / 100
        return {
            "status": status, "run_id": str(uuid4()), "run_persisted": False, "query": query,
            "normalized_vehicle": {"make": vehicle.make, "model": vehicle.model, "generation": vehicle.generation, "engine_code": vehicle.engine_code, "year": vehicle.year_from},
            "normalized_part": {"name_raw": request.part or query, "name_normalized": part.canonical_name or "", "side": part.side, "position": part.position},
            "external_market": {"offers_found": market.count, "offers_used": max(0, market.count-market.outliers_removed), "offers_rejected": market.outliers_removed, "min_price": market.min_kzt, "max_price": market.max_kzt, "median_price": market.median_kzt, "q1": market.q1_kzt, "q3": market.q3_kzt, "iqr": market.iqr_kzt},
            "internal_history": {"verified_sales_count": history.verified_sales_count, "last_sale_price": history.last_sale_kzt, "sample_size": history.verified_sales_count + history.asking_count},
            "recommendation": {"status": status, "recommended_price": rec.recommended_price, "quick_sale_price": rec.quick_sale_price, "upper_market_price": rec.upper_market_price, "confidence": confidence, "confidence_score": confidence_score, "reasoning_factors": {"factors": rec.reasoning_factors, "clarifying_questions": result.clarifying_questions}, "evidence_count": len(evidence), "evidence_summary": evidence, "pricing_model_version": "github-v0.1-sc47-bridge"},
            "confidence": confidence, "evidence": evidence, "timestamp": datetime.now(timezone.utc).isoformat(),
        }

    @router.post("/price/analyze")
    async def legacy_price(request: LegacyRequest, session=Depends(history_session)):
        return await execute(request, session)

    @router.get("/price/search")
    async def legacy_search(q: str = Query(..., min_length=1, max_length=2000), session=Depends(history_session)):
        return await execute(LegacyRequest(query=q), session)

    @router.post("/price/feedback")
    async def legacy_feedback():
        raise HTTPException(501, "Обратная связь не сохраняется в тестовом контуре")

    return router
