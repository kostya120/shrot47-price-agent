"""Read existing verified history without changing observations or their provenance."""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..models import Part, PriceObservation, Vehicle


async def collect_history(session: AsyncSession) -> list[dict]:
    statement = (
        select(PriceObservation, Vehicle, Part)
        .join(Vehicle, PriceObservation.vehicle_id == Vehicle.vehicle_id)
        .join(Part, PriceObservation.part_id == Part.part_id)
        .where(
            PriceObservation.verification_status == "VERIFIED",
            PriceObservation.source_type.in_(
                ["INTERNAL_WHATSAPP", "INTERNAL_CALL", "INTERNAL_CRM"]
            ),
            PriceObservation.observation_type.in_(
                ["FINAL_SALE_PRICE", "NEGOTIATED_PRICE", "ASKING_PRICE"]
            ),
        )
    )
    rows = (await session.execute(statement)).all()
    result = []
    for observation, vehicle, part in rows:
        result.append(
            {
                **{
                    column.name: getattr(observation, column.name)
                    for column in observation.__table__.columns
                },
                "vehicle": {
                    field: getattr(vehicle, field)
                    for field in ("make", "model", "generation", "engine_code")
                },
                "part_name": part.canonical_name,
                "part": {
                    "canonical_name": part.canonical_name,
                    "side": part.side,
                    "position": part.position,
                    "completeness": observation.completeness,
                },
            }
        )
    return result
