"""Part compatibility rule model."""

from sqlalchemy import String, Integer, DateTime, Text, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column
from datetime import datetime
from ..core.database import Base


class PartCompatibilityRule(Base):
    """Rules for part compatibility and known modification conflicts."""

    __tablename__ = "part_compatibility_rules"

    rule_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    vehicle_id: Mapped[int] = mapped_column(Integer, ForeignKey("vehicles.vehicle_id"), nullable=True)
    part_id: Mapped[int] = mapped_column(Integer, ForeignKey("parts.part_id"), nullable=True)
    rule_type: Mapped[str] = mapped_column(String(30), nullable=False)  # COMPATIBLE, CONFLICT, AMBIGUOUS_VARIANT
    target_vehicle_id: Mapped[int] = mapped_column(Integer, ForeignKey("vehicles.vehicle_id"), nullable=True)
    target_part_id: Mapped[int] = mapped_column(Integer, ForeignKey("parts.part_id"), nullable=True)
    condition_text: Mapped[str] = mapped_column(Text, nullable=True)
    action_text: Mapped[str] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    def __repr__(self) -> str:
        return f"<PartCompatibilityRule {self.rule_type}>"
