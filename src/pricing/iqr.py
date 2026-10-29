"""IQR outlier filtering using Tukey's method."""

from typing import List, Tuple, Optional


class IQROutlierFilter:
    """Filters outliers using Tukey's IQR method."""

    def filter_outliers(self, prices: List[int]) -> Tuple[
        List[int],
        List[bool],
        Optional[int],
        Optional[int],
        Optional[int],
        Optional[int],
        Optional[int],
        Optional[int],
    ]:
        """
        Filter outliers from price list using IQR method.

        Returns:
            Tuple of (clean_prices, is_outlier_flags, min_kzt, q1_kzt, median_kzt, q3_kzt, max_kzt, iqr_kzt)
        """
        if not prices:
            return [], [], None, None, None, None, None, None

        if len(prices) < 4:
            # Not enough data for IQR, return all as non-outliers
            sorted_prices = sorted(prices)
            n = len(sorted_prices)
            return (
                sorted_prices,
                [False] * n,
                sorted_prices[0],
                self._percentile(sorted_prices, 25),
                self._percentile(sorted_prices, 50),
                self._percentile(sorted_prices, 75),
                sorted_prices[-1],
                self._percentile(sorted_prices, 75) - self._percentile(sorted_prices, 25),
            )

        # Sort prices
        sorted_prices = sorted(prices)
        n = len(sorted_prices)

        # Calculate quartiles
        q1 = self._percentile(sorted_prices, 25)
        median = self._percentile(sorted_prices, 50)
        q3 = self._percentile(sorted_prices, 75)

        # Calculate IQR
        iqr = q3 - q1

        # Calculate bounds
        lower_bound = max(q1 - 1.5 * iqr, int(0.35 * median))
        upper_bound = min(q3 + 1.5 * iqr, int(2.20 * median))

        # Identify outliers
        is_outlier = []
        clean_prices = []

        for price in sorted_prices:
            if price < lower_bound or price > upper_bound:
                is_outlier.append(True)
            else:
                is_outlier.append(False)
                clean_prices.append(price)

        # Recalculate statistics on clean prices
        if clean_prices:
            min_kzt = clean_prices[0]
            q1_kzt = self._percentile(clean_prices, 25)
            median_kzt = self._percentile(clean_prices, 50)
            q3_kzt = self._percentile(clean_prices, 75)
            max_kzt = clean_prices[-1]
            iqr_kzt = q3_kzt - q1_kzt
        else:
            # All were outliers, use original
            min_kzt = sorted_prices[0]
            q1_kzt = q1
            median_kzt = median
            q3_kzt = q3
            max_kzt = sorted_prices[-1]
            iqr_kzt = iqr

        return clean_prices, is_outlier, min_kzt, q1_kzt, median_kzt, q3_kzt, max_kzt, iqr_kzt

    def _percentile(self, data: List[int], p: int) -> int:
        """Calculate percentile using linear interpolation."""
        if not data:
            return 0

        sorted_data = sorted(data)
        n = len(sorted_data)

        if n == 1:
            return sorted_data[0]

        # Calculate position
        pos = (p / 100) * (n - 1)

        # Get integer and fractional parts
        k = int(pos)
        f = pos - k

        # Linear interpolation
        if k + 1 < n:
            value = sorted_data[k] + f * (sorted_data[k + 1] - sorted_data[k])
        else:
            value = sorted_data[k]

        return int(round(value))
