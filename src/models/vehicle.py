"""Vehicle model - canonical reference for automobiles."""

from sqlalchemy import String, Integer, DateTime
from sqlalchemy.orm import Mapped, mapped_column
from datetime import datetime
from ..core.database import Base


class Vehicle(Base):
    """Canonical reference table for all vehicle makes, models, and variants."""

    __tablename__ = "vehicles"

    vehicle_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    make: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    model: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    generation: Mapped[str] = mapped_column(String(50), nullable=True, index=True)
    body_type: Mapped[str] = mapped_column(String(30), nullable=True)
    year_from: Mapped[int] = mapped_column(Integer, nullable=True)
    year_to: Mapped[int] = mapped_column(Integer, nullable=True)
    engine_family: Mapped[str] = mapped_column(String(50), nullable=True)
    engine_code: Mapped[str] = mapped_column(String(20), nullable=True, index=True)
    fuel_type: Mapped[str] = mapped_column(String(20), nullable=True)
    transmission_type: Mapped[str] = mapped_column(String(20), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def __repr__(self) -> str:
        return f"<Vehicle {self.make} {self.model} {self.generation}>"
