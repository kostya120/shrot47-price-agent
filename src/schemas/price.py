"""Pydantic schemas for price analysis API."""

from pydantic import BaseModel, Field, ConfigDict, StringConstraints, model_validator
from typing import Optional, List, Literal, Annotated
from datetime import datetime


class ManagerOverrides(BaseModel):
    """Validated adjustments, also usable directly by the calculator."""

    model_config = ConfigDict(extra="forbid")
    markup_percent: float = Field(0, gt=-100, allow_inf_nan=False)
    min_price_kzt: int | None = Field(None, ge=0, strict=True)
    max_price_kzt: int | None = Field(None, ge=0, strict=True)

    @model_validator(mode="after")
    def validate_corridor(self):
        low = ((self.min_price_kzt or 0) + 499) // 500 * 500
        high = self.max_price_kzt
        if high is not None and low > high // 500 * 500:
            raise ValueError("Price limits contain no multiple of 500 KZT")
        return self


class PriceAnalysisRequest(BaseModel):
    """Request schema for price analysis."""

    query: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=2000)]
    condition: Literal["GOOD", "DEFECT", "EXCELLENT", "UNKNOWN"] = "GOOD"
    completeness: Literal["BARE", "COMPLETE", "STANDARD", "UNKNOWN"] | None = None
    oem_number: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)] | None = None
    region: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)] | None = None
    manager_overrides: Optional[ManagerOverrides] = Field(
        None, description="Manager adjustments: {markup_percent, min_price_kzt, max_price_kzt}"
    )


class NormalizedVehicle(BaseModel):
    """Normalized vehicle information."""

    make: Optional[str] = None
    model: Optional[str] = None
    generation: Optional[str] = None
    engine_code: Optional[str] = None
    year_from: Optional[int] = None
    year_to: Optional[int] = None


class NormalizedPart(BaseModel):
    """Normalized part information."""

    canonical_name: Optional[str] = None
    category: Optional[str] = None
    side: Optional[str] = None
    position: Optional[str] = None
    completeness: Optional[str] = None


class ExternalMarketStats(BaseModel):
    """External market statistics."""

    count: int = 0
    outliers_removed: int = 0
    min_kzt: Optional[int] = None
    q1_kzt: Optional[int] = None
    median_kzt: Optional[int] = None
    q3_kzt: Optional[int] = None
    max_kzt: Optional[int] = None
    iqr_kzt: Optional[int] = None


class Shrot47HistoryStats(BaseModel):
    """Internal sales history statistics."""

    verified_sales_count: int = 0
    asking_count: int = 0
    last_sale_kzt: Optional[int] = None
    weighted_median_kzt: Optional[int] = None


class Shrot47Recommendation(BaseModel):
    """Price recommendation from Shrot 47."""

    quick_sale_price: Optional[int] = None
    recommended_price: Optional[int] = None
    upper_market_price: Optional[int] = None
    confidence_score: Optional[int] = None
    confidence_level: Optional[str] = None
    reasoning_factors: List[str] = []


class EvidenceItem(BaseModel):
    parser_job_id: str | None = None
    parser_snapshot_id: str | None = None
    parser_content_hash: str | None = None
    parser_rules_version: str | None = None
    """Evidence item with source reference."""

    source: str
    url: Optional[str] = None
    quote: str
    timestamp: Optional[datetime] = None


class VariantSplit(BaseModel):
    """Price corridor for a specific variant."""

    variant: str
    quick_sale_price: Optional[int] = None
    recommended_price: Optional[int] = None
    upper_market_price: Optional[int] = None


class PriceAnalysisResponse(BaseModel):
    """Response schema for price analysis."""

    status: str = Field(..., description="OK, AMBIGUOUS_PART_VARIANT, INSUFFICIENT_DATA")
    normalized_vehicle: NormalizedVehicle
    normalized_part: NormalizedPart
    external_market: ExternalMarketStats
    shrot47_history: Shrot47HistoryStats
    shrot47_recommendation: Shrot47Recommendation
    clarifying_questions: List[str] = []
    variant_splits: List[VariantSplit] = []
    evidence_items: List[EvidenceItem] = []
