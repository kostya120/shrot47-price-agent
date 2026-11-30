"""Analysis orchestration; every price must have compatible, verified evidence."""
from datetime import datetime, timedelta, timezone

from fastapi import HTTPException
from sqlalchemy.exc import SQLAlchemyError

from ..collectors.history import collect_history
from ..collectors.parser_contract import ParserContractError
from ..collectors.parser_import import import_result, latest_candidates
from ..collectors.live_search import search_kolesa_live
from ..core.database import engine
from ..core.dates import as_utc
from ..quality.parser_gate import decide_parser_candidate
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
    parser_snapshots_enabled=False,
    live_search_enabled=False,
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

    try:
        parser_rows = await latest_candidates(session) if parser_snapshots_enabled else []
        internal = eligible_observations(await collect_history(session), vehicle, part)
    except SQLAlchemyError:
        raise HTTPException(503, "История продаж временно недоступна") from None
    parser_part = dict(part)
    parser_part["oem_number"] = request.oem_number
    if completeness == "STANDARD":
        parser_part["completeness"] = None

    def _filter_and_promote(rows):
        now = datetime.now(timezone.utc)
        matched = []
        for row in rows:
            try:
                observed = as_utc(row["posted_at"])
            except (ValueError, TypeError):
                continue
            if not now - timedelta(days=90) <= observed <= now:
                continue
            if request.region and (row.get("region") or "").casefold() != request.region.casefold():
                continue
            observed_condition = row["part_info"].get("condition", "UNKNOWN")
            if row.get("market_condition") in {"NEW_ORIGINAL", "NEW_AFTERMARKET", "REMANUFACTURED", "FOR_PARTS"}:
                continue
            if request.condition != "UNKNOWN" and observed_condition not in ("UNKNOWN", request.condition):
                continue
            decision, candidate = decide_parser_candidate(row, vehicle, parser_part)
            if decision["included_in_calculation"]:
                matched.append(candidate)
        return matched

    promoted = _filter_and_promote(parser_rows)
    if live_search_enabled and parser_snapshots_enabled and len(eligible_observations(
        [from_listing(row) for row in promoted], vehicle, part
    )) < 2:
        pos_word = "передний " if position == "FRONT" else "задний " if position == "REAR" else ""
        short_part = f"{pos_word}{canonical_part.split()[0]}".strip()
        queries = [request.query]
        if short_part.casefold() != request.query.casefold():
            queries.append(short_part)
        for q in queries:
            live_batch = await search_kolesa_live(q, make=make, model=model)
            if live_batch:
                try:
                    await import_result(live_batch, database=engine)
                except ParserContractError:
                    continue
        await session.commit()
        parser_rows = await latest_candidates(session)
        promoted = _filter_and_promote(parser_rows)
    if request.oem_number or request.region:
        # Legacy rows lack independently verified OEM and region evidence.
        listings = []
        internal = []
    external = eligible_observations(
        [from_listing(row) for row in [*listings, *promoted]], vehicle, part
    )
    if request.condition in {"GOOD", "EXCELLENT"}:
        external = [row for row in external if row["condition"] != "DEFECT"]
        internal = [row for row in internal if row["condition"] != "DEFECT"]
    elif request.condition == "DEFECT":
        # Never derive a defective-price recommendation from working parts.
        external = [row for row in external if row["condition"] == "DEFECT"]
        internal = [row for row in internal if row["condition"] == "DEFECT"]
    try:
        result = pricing_calculator.calculate_prices(
            external,
            internal,
            condition=("GOOD" if (external or internal) and all(
                row["condition"] == request.condition for row in [*external, *internal]
            ) else request.condition),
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
            **{key: o["evidence_json"].get(key) for key in (
                "parser_job_id", "parser_snapshot_id", "parser_content_hash", "parser_rules_version",
            )},
        }
        for o in result["used_observations"][:5]
    ]
    return PriceAnalysisResponse(**response)
