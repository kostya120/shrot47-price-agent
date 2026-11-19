"""Analysis orchestration; every price must have compatible, verified evidence."""

from fastapi import HTTPException
from sqlalchemy.exc import SQLAlchemyError
import re

from ..collectors.history import collect_history
from ..quality.pipeline import eligible_observations, from_listing
from ..schemas.price import PriceAnalysisResponse


async def analyze(
    request,
    session,
    *,
    vehicle_resolver,
    part_resolver,
    compatibility_engine,
    pricing_calculator,
    listings,
    demo_mode=False,
):
    make, model, generation, engine_code, year = vehicle_resolver.resolve(request.query)
    canonical_part, side, position, completeness = part_resolver.resolve(
        request.query, completeness=request.completeness
    )
    completeness = completeness or "STANDARD"
    vehicle = dict(
        make=make,
        model=model,
        generation=generation,
        engine_code=engine_code,
        year_from=year,
        year_to=None,
    )
    part = dict(
        canonical_name=canonical_part, side=side, position=position, completeness=completeness
    )
    response = dict(
        status="INSUFFICIENT_DATA",
        normalized_vehicle=vehicle,
        normalized_part=part,
        external_market={},
        shrot47_history={},
        shrot47_recommendation={},
    )
    # Sc47 v1.2 variant protection. Until the evidence model stores and
    # validates ABS hardware/OEM or pump pulley type, do not mix those parts.
    if make == "Audi" and model == "A6" and generation == "C5" and re.search(
        r"\b(?:abs|абс)\b", request.query, re.IGNORECASE
    ) and re.search(r"\b(?:блок|насос|модуль|гидроблок)\w*\b", request.query, re.IGNORECASE):
        response.update(status="AMBIGUOUS_PART_VARIANT", clarifying_questions=[
            "Уточните номер OEM и поколение блока ABS (Bosch 5.3 или 5.7).",
            "Цена возможна только после подтверждения совпадения варианта в источниках.",
        ])
        return PriceAnalysisResponse(**response)
    if make == "Volkswagen" and model == "Passat" and generation == "B4" and canonical_part == "Насос гидроусилителя руля" and engine_code:
        response.update(status="AMBIGUOUS_PART_VARIANT", clarifying_questions=[
            "Уточните OEM, производителя насоса и тип шкива.",
            "Код двигателя сам по себе не подтверждает совместимость насоса.",
        ])
        return PriceAnalysisResponse(**response)
    ambiguous, questions, variants = compatibility_engine.check_ambiguity(
        make, model, generation, canonical_part, engine_code
    )
    if ambiguous:
        response.update(
            status="AMBIGUOUS_PART_VARIANT",
            clarifying_questions=questions,
            variant_splits=[{"variant": v["variant"]} for v in variants],
        )
        return PriceAnalysisResponse(**response)
    if not canonical_part or not all((make, model, generation)):
        questions = ["Укажите название детали"] if not canonical_part else []
        if not all((make, model, generation)):
            questions.append("Укажите марку, модель и поколение автомобиля")
        response["clarifying_questions"] = questions
        return PriceAnalysisResponse(**response)

    external = eligible_observations([from_listing(row) for row in listings], vehicle, part)
    try:
        internal = eligible_observations(await collect_history(session), vehicle, part)
    except SQLAlchemyError:
        raise HTTPException(503, "История продаж временно недоступна") from None
    try:
        result = pricing_calculator.calculate_prices(
            external,
            internal,
            condition=request.condition,
            completeness=completeness,
            manager_overrides=request.manager_overrides,
        )
    except (ValueError, OverflowError):
        raise HTTPException(422, "Поправки выходят за допустимый числовой диапазон") from None
    response["external_market"] = {
        "count": result["external_count"],
        "outliers_removed": result["external_outliers_removed"],
        **{
            field + "_kzt": result["external_" + field + "_kzt"]
            for field in ("min", "q1", "median", "q3", "max", "iqr")
        },
    }
    response["shrot47_history"] = {
        "verified_sales_count": result["internal_final_sales_count"],
        "asking_count": result["internal_asking_count"],
        "last_sale_kzt": result["internal_last_sale_kzt"],
        "weighted_median_kzt": result["internal_weighted_median_kzt"],
    }
    if not result["recommended_price_kzt"]:
        response["shrot47_recommendation"] = {
            "reasoning_factors": ["Недостаточно данных для расчета"]
        }
        return PriceAnalysisResponse(**response)
    response["status"] = "OK"
    factors = [f"Анализ {result['external_clean_count']} проверенных объявлений"]
    if internal:
        factors.append(f"Учтено {len(internal)} внутренних наблюдений")
    if demo_mode:
        factors.append("Демонстрационный режим: возможны синтетические данные")
    response["shrot47_recommendation"] = {
        **{
            field: result[field + "_kzt"]
            for field in ("quick_sale_price", "recommended_price", "upper_market_price")
        },
        "confidence_score": result["confidence_score"],
        "confidence_level": result["confidence_level"],
        "reasoning_factors": factors,
    }
    response["evidence_items"] = [
        {
            "source": o["evidence_json"].get("source") or o["source_type"],
            "url": o.get("url"),
            "quote": next(
                q for q in o["evidence_json"]["evidence_quotes"] if isinstance(q, str) and q.strip()
            ),
            "timestamp": o["observed_at"],
        }
        for o in result["used_observations"][:5]
    ]
    return PriceAnalysisResponse(**response)
