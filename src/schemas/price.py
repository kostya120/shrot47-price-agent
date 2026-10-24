"""Pydantic schemas for price analysis API."""

from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime


class PriceAnalysisRequest(BaseModel):
    """Request schema for price analysis."""

    query: str = Field(..., description="Free-form query in Russian (can include slang)")
    condition: Optional[str] = Field("GOOD", description="Part condition: GOOD, DEFECT, EXCELLENT, UNKNOWN")
    completeness: Optional[str] = Field("STANDARD", description="Part completeness: BARE, COMPLETE, STANDARD, UNKNOWN")
    manager_overrides: Optional[Dict[str, Any]] = Field(
        None,
        description="Manager adjustments: {markup_percent, min_price_kzt, max_price_kzt}"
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
