"""Time-decay weighted median calculation."""

from typing import List, Dict, Any
from datetime import datetime
import math
from ..core.dates import as_utc


class TimeDecayWeighter:
    """Calculates time-decay weighted median for internal observations."""

    # Half-life in days
    HALF_LIFE_DAYS = 180

    # Decay constant lambda = ln(2) / half_life
    DECAY_CONSTANT = math.log(2) / HALF_LIFE_DAYS

    # Price type weights
    PRICE_TYPE_WEIGHTS = {
        "FINAL_SALE_PRICE": 1.00,
        "NEGOTIATED_PRICE": 0.75,
        "ASKING_PRICE": 0.35,
    }

    def calculate_weighted_median(
        self, observations: List[Dict[str, Any]], analysis_date: datetime
    ) -> float:
        """
        Calculate time-decay weighted median.

        Args:
            observations: List of observations with price_kzt, observed_at, observation_type
            analysis_date: Date of analysis

        Returns:
            Weighted median price
        """
        if not observations:
            return 0.0
        analysis_date = as_utc(analysis_date)

        # Calculate weights for each observation
        weighted_prices = []
        for obs in observations:
            price = obs.get("price_kzt", 0)
            observed_at = obs.get("observed_at")
            obs_type = obs.get("observation_type", "ASKING_PRICE")

            if price <= 0:
                continue

            # Calculate age in days
            try:
                observed_at = as_utc(observed_at)
            except (ValueError, TypeError):
                continue

            age_days = (analysis_date - observed_at).days
            if age_days < 0:
                continue

            # Get price type weight
            type_weight = self.PRICE_TYPE_WEIGHTS.get(obs_type, 0.35)

            # Calculate decay factor
            decay_factor = math.exp(-self.DECAY_CONSTANT * age_days)

            # Combined weight
            weight = type_weight * decay_factor

            weighted_prices.append((price, weight))

        if not weighted_prices:
            return 0.0

        # Sort by price
        weighted_prices.sort(key=lambda x: x[0])

        # Calculate weighted median
        total_weight = sum(w for _, w in weighted_prices)
        if total_weight == 0:
            return 0.0

        cumulative_weight = 0.0
        for price, weight in weighted_prices:
            cumulative_weight += weight
            if cumulative_weight >= total_weight / 2:
                return float(price)

        # Fallback to last price
        return float(weighted_prices[-1][0])

    def calculate_total_weight(
        self, observations: List[Dict[str, Any]], analysis_date: datetime
    ) -> float:
        """
        Calculate total weight of all observations.

        Used for adaptive internal data confidence calculation.
        """
        total_weight = 0.0
        analysis_date = as_utc(analysis_date)

        for obs in observations:
            if obs.get("price_kzt", 0) <= 0:
                continue
            observed_at = obs.get("observed_at")
            obs_type = obs.get("observation_type", "ASKING_PRICE")

            try:
                observed_at = as_utc(observed_at)
            except (ValueError, TypeError):
                continue

            age_days = (analysis_date - observed_at).days
            if age_days < 0:
                continue

            type_weight = self.PRICE_TYPE_WEIGHTS.get(obs_type, 0.35)
            decay_factor = math.exp(-self.DECAY_CONSTANT * age_days)

            total_weight += type_weight * decay_factor

        return total_weight
