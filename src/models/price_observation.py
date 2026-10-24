"""Price observation, analysis, and recommendation models."""

from sqlalchemy import String, Integer, DateTime, ForeignKey, Float, Text
from sqlalchemy.orm import Mapped, mapped_column
from datetime import datetime
from ..core.database import Base


class PriceObservation(Base):
    """Central table for all price observations from all sources."""

    __tablename__ = "price_observations"

    observation_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    observation_type: Mapped[str] = mapped_column(String(30), nullable=False)  # MARKET_LISTING, ASKING_PRICE, OFFERED_PRICE, NEGOTIATED_PRICE, FINAL_SALE_PRICE
    source_type: Mapped[str] = mapped_column(String(30), nullable=False)  # EXTERNAL, INTERNAL_WHATSAPP, INTERNAL_CALL, INTERNAL_CRM
    vehicle_id: Mapped[int] = mapped_column(Integer, ForeignKey("vehicles.vehicle_id"), nullable=True, index=True)
    part_id: Mapped[int] = mapped_column(Integer, ForeignKey("parts.part_id"), nullable=True, index=True)
    compatibility_level: Mapped[str] = mapped_column(String(20), nullable=False)  # EXACT, HIGH, MEDIUM, LOW, REJECT
    compatibility_score: Mapped[float] = mapped_column(Float, nullable=False)
    price_kzt: Mapped[int] = mapped_column(Integer, nullable=False)
    condition: Mapped[str] = mapped_column(String(20), default="UNKNOWN")  # GOOD, DEFECT, EXCELLENT, UNKNOWN
    completeness: Mapped[str] = mapped_column(String(20), default="UNKNOWN")  # BARE, COMPLETE, STANDARD, UNKNOWN
    location: Mapped[str] = mapped_column(String(100), nullable=True)
    observed_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, index=True)
    evidence_json: Mapped[str] = mapped_column(Text, nullable=False)  # JSON with source references
    verification_status: Mapped[str] = mapped_column(String(20), default="PROBABLE", index=True)  # VERIFIED, PROBABLE, QUARANTINE, REJECTED
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    def __repr__(self) -> str:
        return f"<PriceObservation {self.observation_id}>"


class PriceAnalysis(Base):
    """Statistical analysis results for market and internal data."""

    __tablename__ = "price_analyses"

    analysis_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    vehicle_id: Mapped[int] = mapped_column(Integer, ForeignKey("vehicles.vehicle_id"), nullable=True, index=True)
    part_id: Mapped[int] = mapped_column(Integer, ForeignKey("parts.part_id"), nullable=True, index=True)
    analysis_timestamp: Mapped[datetime] = mapped_column(DateTime, nullable=False, index=True)
    external_count: Mapped[int] = mapped_column(Integer, default=0)
    external_outliers_removed: Mapped[int] = mapped_column(Integer, default=0)
    external_min_kzt: Mapped[int] = mapped_column(Integer, nullable=True)
    external_q1_kzt: Mapped[int] = mapped_column(Integer, nullable=True)
    external_median_kzt: Mapped[int] = mapped_column(Integer, nullable=True)
    external_q3_kzt: Mapped[int] = mapped_column(Integer, nullable=True)
    external_max_kzt: Mapped[int] = mapped_column(Integer, nullable=True)
    external_iqr_kzt: Mapped[int] = mapped_column(Integer, nullable=True)
    internal_verified_count: Mapped[int] = mapped_column(Integer, default=0)
    internal_weighted_median_kzt: Mapped[int] = mapped_column(Integer, nullable=True)
    internal_last_sale_kzt: Mapped[int] = mapped_column(Integer, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    def __repr__(self) -> str:
        return f"<PriceAnalysis {self.analysis_id}>"


class PriceRecommendation(Base):
    """Final price recommendations with confidence."""

    __tablename__ = "price_recommendations"

    recommendation_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    analysis_id: Mapped[int] = mapped_column(Integer, ForeignKey("price_analyses.analysis_id"), nullable=True)
    request_part_id: Mapped[int] = mapped_column(Integer, ForeignKey("request_parts.request_part_id"), nullable=True, index=True)
    quick_sale_price_kzt: Mapped[int] = mapped_column(Integer, nullable=True)
    recommended_price_kzt: Mapped[int] = mapped_column(Integer, nullable=True)
    upper_market_price_kzt: Mapped[int] = mapped_column(Integer, nullable=True)
    confidence_score: Mapped[int] = mapped_column(Integer, nullable=True)
    confidence_level: Mapped[str] = mapped_column(String(20), nullable=True, index=True)  # HIGH, MEDIUM, LOW
    reasoning_factors: Mapped[str] = mapped_column(Text, nullable=True)  # JSON array
    clarifying_questions: Mapped[str] = mapped_column(Text, nullable=True)  # JSON array
    variant_splits: Mapped[str] = mapped_column(Text, nullable=True)  # JSON array
    status: Mapped[str] = mapped_column(String(30), nullable=False)  # OK, AMBIGUOUS_PART_VARIANT, INSUFFICIENT_DATA
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    def __repr__(self) -> str:
        return f"<PriceRecommendation {self.recommendation_id}>"
