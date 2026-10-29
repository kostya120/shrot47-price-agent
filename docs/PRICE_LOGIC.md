# Pricing Logic — Price Agent for «Шрот 47»

## Overview

The pricing engine uses deterministic mathematical formulas to calculate recommended prices based on:

1. **External market data** from Kazakhstan classifieds (Kolesa.kz, OLX.kz)
2. **Internal sales history** from WhatsApp/SendPulse conversations and call transcripts
3. **Quality filtering** via IQR outlier detection
4. **Time-decay weighting** for internal data (recent sales matter more)
5. **Confidence scoring** to indicate reliability of recommendations

## Formula Index

### 1. IQR Outlier Filtering (Tukey's Method)

Filters out extreme prices from external market data to prevent manipulation by error listings, "contract price" (договорная), or whole-car listings.

**Input**: Sorted array of prices $X = \{x_1, x_2, \dots, x_n\}$ in KZT
**Constraint**: Only observations with `compatibility_level ∈ {EXACT, HIGH}` and `verification_status = VERIFIED`

**Calculation**:
1. If $n \ge 4$:
   - $Q_1 = 25$th percentile of $X$
   - $M_{\text{ext}} = 50$th percentile (median) of $X$
   - $Q_3 = 75$th percentile of $X$
   - $\text{IQR} = Q_3 - Q_1$

2. Bounds calculation:
   - $L_{\text{low}} = \max(Q_1 - 1.5 \times \text{IQR},\; 0.35 \times M_{\text{ext}})$
   - $L_{\text{high}} = \min(Q_3 + 1.5 \times \text{IQR},\; 2.20 \times M_{\text{ext}})$

3. Filtering:
   - For each $x_i$: if $x_i \notin [L_{\text{low}}, L_{\text{high}}]$, mark `is_outlier = True`
   - Create filtered array $X_{\text{clean}}$ containing only non-outliers

4. Recalculate statistics on $X_{\text{clean}}$:
   - `market_min` = min($X_{\text{clean}}$)
   - `market_q1` = 25th percentile of $X_{\text{clean}}$
   - `market_median` = $M_{\text{ext}}$ (median of $X_{\text{clean}}$)
   - `market_q3` = 75th percentile of $X_{\text{clean}}$
   - `market_max` = max($X_{\text{clean}}$)
   - `market_iqr` = $\text{IQR}$ of $X_{\text{clean}}$
   - `market_p10`, `market_p25`, `market_p75`, `market_p90` = percentiles

**Example**:
```
Prices: [1000, 25000, 30000, 32000, 35000, 38000, 40000, 500000]
Q1 = 27500, Median = 33500, Q3 = 39000
IQR = 11500
L_low = max(27500 - 17250, 11725) = max(10250, 11725) = 11725
L_high = min(39000 + 17250, 73700) = min(56250, 73700) = 56250

Outliers: 1000 (below L_low), 500000 (above L_high)
Filtered: [25000, 30000, 32000, 35000, 38000, 40000]
```

---

### 2. Time-Decay Weighting for Internal History

Internal observations lose relevance over time. A sale from 6 months ago is less relevant than one from yesterday.

**Input**: Internal verified observations $Y = \{y_1, y_2, \dots, y_m\}$

**For each observation $y_j$**:
- Calculate age $\Delta d_j$ = days between `analysis_date` and `observed_at`
- Calculate base weight from observation type:
  - $w_{\text{type}}(\text{FINAL_SALE_PRICE}) = 1.00$
  - $w_{\text{type}}(\text{NEGOTIATED_PRICE}) = 0.75$
  - $w_{\text{type}}(\text{ASKING_PRICE}) = 0.35$

- Calculate decay factor using exponential decay:
  - Half-life $T_{1/2} = 180$ days
  - Decay constant $\lambda = \frac{\ln(2)}{T_{1/2}} = \frac{\ln(2)}{180} \approx 0.00385$
  - Decay factor = $\exp(-\lambda \cdot \Delta d_j)$

- Combined weight:
  - $w_j = w_{\text{type}}(y_j) \times \exp(-\lambda \cdot \Delta d_j)$

**Weighted median calculation**:
- Sort observations by price with their weights
- Use weighted median algorithm to find $M_{\text{int}}$

**Example**:
```
Today: 2026-10-24
Observation 1: FINAL_SALE_PRICE = 30000, date = 2026-10-20 (4 days ago)
  w_type = 1.00
  decay = exp(-0.00385 * 4) = 0.985
  w_1 = 0.985

Observation 2: ASKING_PRICE = 35000, date = 2026-09-15 (39 days ago)
  w_type = 0.35
  decay = exp(-0.00385 * 39) = 0.860
  w_2 = 0.35 * 0.860 = 0.301

Observation 3: FINAL_SALE_PRICE = 28000, date = 2026-06-01 (145 days ago)
  w_type = 1.00
  decay = exp(-0.00385 * 145) = 0.571
  w_3 = 0.571

Total weight = 0.985 + 0.301 + 0.571 = 1.857
Weighted median calculated from these weighted values
```

---

### 3. Adaptive Internal Data Confidence (α)

The system trusts internal data more when there are more verified sales, but caps confidence to avoid over-reliance on small samples.

**Calculation**:
$$\alpha = \min\left(0.70,\; \frac{\sum w_j}{\sum w_j + 2.5}\right)$$

Where $\sum w_j$ is the sum of all internal observation weights.

**Interpretation**:
- If $\sum w_j = 0$ (no internal data): $\alpha = 0$ (rely entirely on external)
- If $\sum w_j = 2.5$: $\alpha = 0.50$ (equal weight)
- If $\sum w_j \ge 5.83$: $\alpha = 0.70$ (maximum internal confidence)

**Examples**:
```
Sum weights = 0.0 → α = 0.0 (no internal data)
Sum weights = 1.0 → α = 1.0 / 3.5 = 0.286
Sum weights = 2.5 → α = 2.5 / 5.0 = 0.50
Sum weights = 5.0 → α = 5.0 / 7.5 = 0.667
Sum weights = 10.0 → α = 10.0 / 12.5 = 0.70 (capped)
```

---

### 4. Base Price Calculation

Combines internal and external data using adaptive confidence.

**Case 1: Both external and internal data available**:
$$P_{\text{base}} = \alpha \cdot M_{\text{int}} + (1 - \alpha) \cdot M_{\text{ext}}$$

**Case 2: Only external data (no internal)**:
$$P_{\text{base}} = M_{\text{ext}}$$

**Case 3: Only internal data (no external, but verified sales exist)**:
$$P_{\text{base}} = M_{\text{int}}$$
*(Only if $\sum w_j \ge 1.0$ — at least one meaningful observation)*

**Case 4: Insufficient data**:
If $n_{\text{ext\_clean}} + n_{\text{int\_verified}} < 2$ and no `FINAL_SALE_PRICE`:
- Return `status = "INSUFFICIENT_DATA"`
- Return `recommended_price = null`
- No hallucination or guesswork

---

### 5. Final Price Levels

Apply condition/completeness modifier and manager markup to calculate 3 price levels.

**Modifiers**:
- $K_{\text{cond}}$ (condition factor):
  - `GOOD` → 1.0
  - `DEFECT` → 0.80
  - `EXCELLENT` → 1.15
  - `UNKNOWN` → 1.0 (default)

- $K_{\text{mgr}}$ (manager markup):
  - $K_{\text{mgr}} = 1 + \frac{\text{markup\_percent}}{100}$
  - Default: `markup_percent = 0` → $K_{\text{mgr}} = 1.0$

**Calculations**:

1. **Recommended Price**:
   $$P_{\text{rec}} = \text{Round}_{500}\left(P_{\text{base}} \times K_{\text{cond}} \times K_{\text{mgr}}\right)$$

2. **Quick Sale Price** (for urgent sales):
   $$P_{\text{quick}} = \text{Round}_{500}\left(\min\left(Q_1,\; 0.85 \times P_{\text{rec}}\right)\right)$$

3. **Upper Market Price** (maximum acceptable):
   $$P_{\text{upper}} = \text{Round}_{500}\left(\max\left(Q_3,\; 1.15 \times P_{\text{rec}}\right)\right)$$

**Rounding function**:
$$\text{Round}_{500}(x) = 500 \times \text{round}(x / 500)$$

**Manager overrides** (optional):
- `min_price_kzt`: Minimum acceptable price (if provided, $P_{\text{quick}} \ge \text{min\_price\_kzt}$)
- `max_price_kzt`: Maximum acceptable price (if provided, $P_{\text{upper}} \le \text{max\_price\_kzt}$)

**Example**:
```
P_base = 33500
K_cond = 1.0 (GOOD)
K_mgr = 1.0 (no markup)
Q1 = 27500
Q3 = 39000

P_rec = Round_500(33500 * 1.0 * 1.0) = Round_500(33500) = 33500
P_quick = Round_500(min(27500, 0.85 * 33500)) = Round_500(min(27500, 28475)) = Round_500(27500) = 27500
P_upper = Round_500(max(39000, 1.15 * 33500)) = Round_500(max(39000, 38525)) = Round_500(39000) = 39000
```

---

### 6. Confidence Score Formula

Composite score (0-100) from 5 components.

$$C = C_{\text{sample}} + C_{\text{match}} + C_{\text{spread}} + C_{\text{internal}} + C_{\text{freshness}}$$

#### Component 1: Sample Size ($C_{\text{sample}}$, max 30 points)
$$C_{\text{sample}} = \min(30,\; 5 \times n_{\text{clean}})$$

Where $n_{\text{clean}} = n_{\text{ext\_clean}} + n_{\text{int\_verified}}$

| $n_{\text{clean}}$ | $C_{\text{sample}}$ |
|-------------------|-------------------|
| 0 | 0 |
| 1 | 5 |
| 2 | 10 |
| 3 | 15 |
| 4 | 20 |
| 5 | 25 |
| 6+ | 30 |

#### Component 2: Match Quality ($C_{\text{match}}$, max 25 points)
- 25 points: At least one `EXACT` or OEM match
- 15 points: Only `HIGH` matches, no `EXACT`
- 5 points: Only `MEDIUM` matches, no `HIGH`/`EXACT`
- 0 points: Only `LOW` or `REJECT` matches

#### Component 3: Market Spread ($C_{\text{spread}}$, max 20 points)
Calculate relative spread $\delta = \frac{\text{IQR}}{M_{\text{ext}}}$

| $\delta$ | $C_{\text{spread}}$ |
|---------|-------------------|
| $\delta \le 0.25$ | 20 (tight market) |
| $0.25 < \delta \le 0.50$ | 12 (moderate spread) |
| $\delta > 0.50$ | 4 (wide spread) |

#### Component 4: Internal Data ($C_{\text{internal}}$, max 15 points)
- 15 points: $\ge 2$ `FINAL_SALE_PRICE` observations
- 8 points: 1 `FINAL_SALE_PRICE` OR any `ASKING_PRICE`
- 0 points: No internal data

#### Component 5: Freshness ($C_{\text{freshness}}$, max 10 points)
Calculate median age of all observations (external + internal)

| Median Age | $C_{\text{freshness}}$ |
|-----------|----------------------|
| < 30 days | 10 |
| < 90 days | 5 |
| ≥ 90 days | 0 |

#### Confidence Level Classification
- **HIGH**: $C \ge 75$
- **MEDIUM**: $45 \le C < 75$
- **LOW**: $C < 45$

**Example Calculation**:
```
n_clean = 6 → C_sample = 30
Has EXACT match → C_match = 25
IQR = 11500, M_ext = 33500 → δ = 0.34 → C_spread = 12
Has 1 FINAL_SALE_PRICE → C_internal = 8
Median age = 25 days → C_freshness = 10

C = 30 + 25 + 12 + 8 + 10 = 85 → Confidence level: HIGH
```

---

## Edge Cases and Special Handling

### 1. Single Observation
If only 1 observation exists and it's not a `FINAL_SALE_PRICE`:
- Return `INSUFFICIENT_DATA`
- Do not calculate prices

### 2. All Outliers
If IQR filtering removes all observations:
- Return `INSUFFICIENT_DATA`
- Log as quality issue

### 3. Zero or Negative Prices
Observations with `price_kzt <= 0` are automatically `REJECTED` by Data Quality Gate.

### 4. Ambiguous Part Variants
For parts with known variant conflicts (e.g., Passat B4 power steering pump):
- Return `status = "AMBIGUOUS_PART_VARIANT"`
- Include `clarifying_questions` array
- Include `variant_splits` with variant descriptions and null price fields. Compatibility rules do not contain market evidence; they must never emit fixed price corridors.
- Do not return a single unified price

### 5. Missing Condition/Completeness
If `condition` or `completeness` is `UNKNOWN`:
- Default to `GOOD` (1.0) for condition
- Default to `STANDARD` (no modifier) for completeness

---

## Implementation Notes

### Rounding to 500 KZT
```python
def round_to_500(x: int) -> int:
    return 500 * round(x / 500)
```

### Percentile Calculation
Use linear interpolation for percentiles when $n$ is not a multiple of 4.

### Weighted Median
Sort by price, then find the point where cumulative weight reaches 50%.

### Thread Safety
All calculations are pure functions with no side effects — safe for concurrent execution.

---

## Test Cases

See `tests/test_pricing_math.py` for unit tests of each formula.

Golden test case #21 in `tests/test_golden_25_cases.py` specifically tests IQR outlier rejection.


### Evidence gate (2026-10-29)

The HTTP pricing path accepts only CSV observations explicitly marked `verification_status=VERIFIED`. Missing status defaults to `UNVERIFIED`; importing a CSV is not evidence verification. The current one-row OLX CSV stays preserved and unverified. Empty or missing data never falls back to synthetic fixtures. Fixtures remain available to isolated tests only.

Price matching requires known query make, model and part, matching vehicle identity (including generation/engine when specified), and matching canonical part. A title match cannot override vehicle mismatch. Insufficient validated observations return `INSUFFICIENT_DATA` with null recommendation fields. Mark observations VERIFIED only after a separate evidence review; this change does not verify the remaining listing or fix vehicle resolver coverage.

Regression coverage: `tests/test_price_evidence.py` checks the retained one-row CSV, ambiguity corridors, empty-data fixture fallback, unverified rows, vehicle mismatch and a positive verified-data control.
