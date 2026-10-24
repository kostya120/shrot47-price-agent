"""Part model - canonical reference for auto parts."""

from sqlalchemy import String, Integer, DateTime, Text
from sqlalchemy.orm import Mapped, mapped_column
from datetime import datetime
from ..core.database import Base


class Part(Base):
    """Canonical reference table for all parts and components."""

    __tablename__ = "parts"

    part_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    category: Mapped[str] = mapped_column(String(50), nullable=True, index=True)
    canonical_name: Mapped[str] = mapped_column(String(200), nullable=False, index=True)
    oem_number: Mapped[str] = mapped_column(String(50), nullable=True, index=True)
    side: Mapped[str] = mapped_column(String(20), nullable=True)
    position: Mapped[str] = mapped_column(String(50), nullable=True)
    variant_code: Mapped[str] = mapped_column(String(50), nullable=True)
    variant_description: Mapped[str] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def __repr__(self) -> str:
        return f"<Part {self.canonical_name}>"
