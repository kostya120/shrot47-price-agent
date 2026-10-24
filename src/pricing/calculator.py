"""Main pricing calculator combining IQR, time-decay, and confidence scoring."""

from typing import List, Dict, Any, Optional, Tuple
from datetime import datetime, timezone
import math

from .iqr import IQROutlierFilter
from .time_decay import TimeDecayWeighter


class PricingCalculator:
    """Calculates prices using IQR filtering, time-decay weighting, and confidence scoring."""

    def __init__(self):
        """Initialize pricing calculator."""
        self.iqr_filter = IQROutlierFilter()
        self.time_decay_weighter = TimeDecayWeighter()

    def calculate_prices(
        self,
        external_observations: List[Dict[str, Any]],
        internal_observations: List[Dict[str, Any]],
        condition: str = "GOOD",
        completeness: str = "STANDARD",
        manager_overrides: Optional[Dict[str, Any]] = None,
        analysis_date: Optional[datetime] = None,
    ) -> Dict[str, Any]:
        """
        Calculate recommended prices.

        Returns:
            Dictionary with all pricing information
        """
        if analysis_date is None:
            analysis_date = datetime.now(timezone.utc)

        # Normalize observation dates to UTC if they're timezone-aware
        for obs in external_observations + internal_observations:
            observed_at = obs.get("observed_at")
            if isinstance(observed_at, str):
                try:
                    parsed = datetime.fromisoformat(observed_at)
                    if parsed.tzinfo is None:
                        parsed = parsed.replace(tzinfo=timezone.utc)
                    obs["observed_at"] = parsed
                except ValueError:
                    obs["observed_at"] = analysis_date

        # Process external data
        external_prices = [obs["price_kzt"] for obs in external_observations if obs.get("price_kzt", 0) > 0]
        (
            clean_external_prices,
            outlier_flags,
            ext_min,
            ext_q1,
            ext_median,
            ext_q3,
            ext_max,
            ext_iqr,
        ) = self.iqr_filter.filter_outliers(external_prices)

        # Process internal data
        internal_weighted_median = self.time_decay_weighter.calculate_weighted_median(
            internal_observations, analysis_date
        )
        total_internal_weight = self.time_decay_weighter.calculate_total_weight(
            internal_observations, analysis_date
        )

        # Calculate adaptive internal confidence
        alpha = min(0.70, total_internal_weight / (total_internal_weight + 2.5))

        # Calculate base price
        base_price = self._calculate_base_price(
            ext_median,
            internal_weighted_median,
            alpha,
            len(clean_external_prices),
            total_internal_weight,
        )

        # Apply condition and completeness modifiers
        k_cond = self._get_condition_modifier(condition)
        k_mgr = self._get_manager_modifier(manager_overrides)

        # Calculate final prices
        recommended_price = self._round_to_500(base_price * k_cond * k_mgr)
        quick_sale_price = self._round_to_500(min(ext_q1 if ext_q1 else 0, 0.85 * recommended_price))
        upper_market_price = self._round_to_500(max(ext_q3 if ext_q3 else 0, 1.15 * recommended_price))

        # Apply manager overrides
        if manager_overrides:
            min_price = manager_overrides.get("min_price_kzt")
            max_price = manager_overrides.get("max_price_kzt")

            if min_price and quick_sale_price < min_price:
                quick_sale_price = self._round_to_500(min_price)
            if max_price and upper_market_price > max_price:
                upper_market_price = self._round_to_500(max_price)

        # Calculate confidence score
        confidence_score = self._calculate_confidence_score(
            len(clean_external_prices),
            ext_median,
            ext_iqr,
            internal_observations,
            external_observations + internal_observations,
            analysis_date,
        )

        confidence_level = self._get_confidence_level(confidence_score)

        # Get last sale price
        last_sale_kzt = self._get_last_sale_price(internal_observations)

        return {
            "external_count": len(external_observations),
            "external_outliers_removed": len(outlier_flags) - len(clean_external_prices),
            "external_min_kzt": ext_min,
            "external_q1_kzt": ext_q1,
            "external_median_kzt": ext_median,
            "external_q3_kzt": ext_q3,
            "external_max_kzt": ext_max,
            "external_iqr_kzt": ext_iqr,
            "internal_verified_count": len(internal_observations),
            "internal_weighted_median_kzt": int(internal_weighted_median) if internal_weighted_median > 0 else None,
            "internal_last_sale_kzt": last_sale_kzt,
            "quick_sale_price_kzt": quick_sale_price,
            "recommended_price_kzt": recommended_price,
            "upper_market_price_kzt": upper_market_price,
            "confidence_score": confidence_score,
            "confidence_level": confidence_level,
            "alpha": alpha,
        }

    def _calculate_base_price(
        self,
        external_median: Optional[int],
        internal_median: float,
        alpha: float,
        n_external: int,
        total_internal_weight: float,
    ) -> float:
        """Calculate base price combining external and internal data."""
        # Check for insufficient data
        if n_external + (1 if total_internal_weight >= 1.0 else 0) < 2:
            return 0.0

        # Case 1: Both external and internal data
        if external_median and internal_median > 0:
            return alpha * internal_median + (1 - alpha) * external_median

        # Case 2: Only external data
        if external_median:
            return float(external_median)

        # Case 3: Only internal data (with verified sales)
        if internal_median > 0 and total_internal_weight >= 1.0:
            return internal_median

        # Case 4: Insufficient data
        return 0.0

    def _get_condition_modifier(self, condition: str) -> float:
        """Get condition modifier."""
        modifiers = {
            "EXCELLENT": 1.15,
            "GOOD": 1.0,
            "DEFECT": 0.80,
            "UNKNOWN": 1.0,
        }
        return modifiers.get(condition, 1.0)

    def _get_manager_modifier(self, manager_overrides: Optional[Dict[str, Any]]) -> float:
        """Get manager markup modifier."""
        if not manager_overrides:
            return 1.0

        markup_percent = manager_overrides.get("markup_percent", 0)
        return 1.0 + markup_percent / 100.0

    def _round_to_500(self, value: float) -> int:
        """Round to nearest 500."""
        return int(500 * round(value / 500))

    def _calculate_confidence_score(
        self,
        n_clean: int,
        external_median: Optional[int],
        external_iqr: Optional[int],
        internal_observations: List[Dict[str, Any]],
        all_observations: List[Dict[str, Any]],
        analysis_date: datetime,
    ) -> int:
        """Calculate confidence score (0-100)."""
        score = 0

        # Component 1: Sample size (max 30)
        c_sample = min(30, 5 * n_clean)
        score += c_sample

        # Component 2: Match quality (max 25)
        # For now, assume HIGH match if we have both vehicle and part
        # In real implementation, this would check compatibility levels
        c_match = 15  # Default to HIGH
        score += c_match

        # Component 3: Market spread (max 20)
        if external_median and external_iqr:
            delta = external_iqr / external_median if external_median > 0 else 0
            if delta <= 0.25:
                c_spread = 20
            elif delta <= 0.50:
                c_spread = 12
            else:
                c_spread = 4
            score += c_spread

        # Component 4: Internal data (max 15)
        final_sales = [obs for obs in internal_observations if obs.get("observation_type") == "FINAL_SALE_PRICE"]
        asking_prices = [obs for obs in internal_observations if obs.get("observation_type") == "ASKING_PRICE"]

        if len(final_sales) >= 2:
            c_internal = 15
        elif len(final_sales) >= 1 or len(asking_prices) >= 1:
            c_internal = 8
        else:
            c_internal = 0
        score += c_internal

        # Component 5: Freshness (max 10)
        if all_observations:
            ages = []
            for obs in all_observations:
                observed_at = obs.get("observed_at")
                if isinstance(observed_at, str):
                    observed_at = datetime.fromisoformat(observed_at)
                age_days = (analysis_date - observed_at).days
                ages.append(age_days)

            if ages:
                median_age = sorted(ages)[len(ages) // 2]
                if median_age < 30:
                    c_freshness = 10
                elif median_age < 90:
                    c_freshness = 5
                else:
                    c_freshness = 0
                score += c_freshness

        return min(100, score)

    def _get_confidence_level(self, score: int) -> str:
        """Get confidence level from score."""
        if score >= 75:
            return "HIGH"
        elif score >= 45:
            return "MEDIUM"
        else:
            return "LOW"

    def _get_last_sale_price(self, internal_observations: List[Dict[str, Any]]) -> Optional[int]:
        """Get most recent final sale price."""
        final_sales = [
            obs for obs in internal_observations
            if obs.get("observation_type") == "FINAL_SALE_PRICE"
        ]

        if not final_sales:
            return None

        # Sort by observed_at descending
        final_sales.sort(
            key=lambda x: x.get("observed_at", ""),
            reverse=True
        )

        return final_sales[0].get("price_kzt")
