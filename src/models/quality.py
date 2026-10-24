"""Data quality review model."""

from sqlalchemy import String, Integer, DateTime, ForeignKey, Text
from sqlalchemy.orm import Mapped, mapped_column
from datetime import datetime
from ..core.database import Base


class DataQualityReview(Base):
    """Log of quality gate decisions."""

    __tablename__ = "data_quality_reviews"

    review_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    observation_id: Mapped[int] = mapped_column(Integer, ForeignKey("price_observations.observation_id"), nullable=False, index=True)
    review_timestamp: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    previous_status: Mapped[str] = mapped_column(String(20), nullable=False)
    new_status: Mapped[str] = mapped_column(String(20), nullable=False)
    reason_code: Mapped[str] = mapped_column(String(50), nullable=False, index=True)  # MISSING_VEHICLE, MISSING_PART, ZERO_PRICE, NO_EVIDENCE, CONTRADICTION, OUTLIER, DUPLICATE
    reason_detail: Mapped[str] = mapped_column(Text, nullable=True)
    reviewed_by: Mapped[str] = mapped_column(String(50), default="SYSTEM")  # SYSTEM, MANUAL
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    def __repr__(self) -> str:
        return f"<DataQualityReview {self.review_id}>"
