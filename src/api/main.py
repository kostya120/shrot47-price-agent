"""FastAPI main application."""

from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from datetime import datetime
from typing import Dict, Any

from ..schemas.price import PriceAnalysisRequest, PriceAnalysisResponse
from ..schemas.health import HealthResponse
from ..normalizers.vehicle_resolver import VehicleResolver
from ..normalizers.part_resolver import PartResolver
from ..compatibility.engine import CompatibilityEngine
from ..collectors.fixture_collector import LocalFixtureCollector
from ..collectors.csv_importer import CsvImporter
from ..pricing.calculator import PricingCalculator
from ..quality.gate import DataQualityGate, VerificationStatus


app = FastAPI(
    title="Price Agent API",
    description="Price estimation system for «Шрот 47» auto salvage yard",
    version="0.1.0",
)


# Initialize components
vehicle_resolver = VehicleResolver()
part_resolver = PartResolver()
compatibility_engine = CompatibilityEngine()
fixture_collector = LocalFixtureCollector()
csv_importer = CsvImporter()
pricing_calculator = PricingCalculator()
quality_gate = DataQualityGate()

# Try to load real data from CSV
try:
    real_data = csv_importer.import_from_file("data/real_market_data.csv")
    print(f"Loaded {len(real_data)} real market observations from CSV")
except FileNotFoundError:
    real_data = []
    print("No real CSV data found, using fixtures")


@app.get("/api/v1/health", response_model=HealthResponse)
async def health_check():
    """Health check endpoint."""
    return HealthResponse(
        status="OK",
        database="SQLite",
        version="0.1.0",
    )


@app.post("/api/v1/price/analyze", response_model=PriceAnalysisResponse)
async def analyze_price(request: PriceAnalysisRequest):
    """
    Analyze price for a vehicle part.

    This endpoint:
    1. Normalizes the query to extract vehicle and part information
    2. Checks for ambiguous variants (e.g., Passat B4 power steering pump)
    3. Collects external market data
    4. Collects internal sales history
    5. Calculates recommended prices using IQR filtering and time-decay weighting
    6. Returns confidence score and evidence
    """
    query = request.query
    condition = request.condition
    completeness = request.completeness
    manager_overrides = request.manager_overrides

    # Step 1: Normalize query
    make, model, generation, engine_code, year = vehicle_resolver.resolve(query)
    canonical_part, side, position, detected_completeness = part_resolver.resolve(
        query, completeness=completeness
    )

    # Update completeness if detected
    if detected_completeness and not completeness:
        completeness = detected_completeness

    # Step 2: Check for ambiguity
    is_ambiguous, clarifying_questions, variant_splits = compatibility_engine.check_ambiguity(
        make, model, generation, canonical_part, engine_code
    )

    if is_ambiguous:
        # Return ambiguous status with clarifying questions
        from ..schemas.price import VariantSplit
        variant_splits_dto = [
            VariantSplit(
                variant=v["variant"],
                quick_sale_price=v.get("quick_sale_price"),
                recommended_price=v.get("recommended_price"),
                upper_market_price=v.get("upper_market_price"),
            )
            for v in variant_splits
        ]

        return PriceAnalysisResponse(
            status="AMBIGUOUS_PART_VARIANT",
            normalized_vehicle={
                "make": make,
                "model": model,
                "generation": generation,
                "engine_code": engine_code,
                "year_from": year,
                "year_to": None,
            },
            normalized_part={
                "canonical_name": canonical_part,
                "category": None,
                "side": side,
                "position": position,
                "completeness": completeness,
            },
            external_market={
                "count": 0,
                "outliers_removed": 0,
                "min_kzt": None,
                "q1_kzt": None,
                "median_kzt": None,
                "q3_kzt": None,
                "max_kzt": None,
                "iqr_kzt": None,
            },
            shrot47_history={
                "verified_sales_count": 0,
                "asking_count": 0,
                "last_sale_kzt": None,
                "weighted_median_kzt": None,
            },
            shrot47_recommendation={
                "quick_sale_price": None,
                "recommended_price": None,
                "upper_market_price": None,
                "confidence_score": None,
                "confidence_level": None,
                "reasoning_factors": [],
            },
            clarifying_questions=clarifying_questions,
            variant_splits=variant_splits_dto,
            evidence_items=[],
        )

    # Step 3: Collect external market data
    # Use real CSV data if available, otherwise fall back to fixtures
    if real_data:
        # Filter real data by query
        filtered_data = []
        query_lower = query.lower()

        for obs in real_data:
            # Match by vehicle info
            vehicle_match = True
            if make and obs.get("vehicle", {}).get("make"):
                if make.lower() != obs["vehicle"]["make"].lower():
                    vehicle_match = False
            if model and obs.get("vehicle", {}).get("model"):
                if model.lower() != obs["vehicle"]["model"].lower():
                    vehicle_match = False
            if generation and obs.get("vehicle", {}).get("generation"):
                if generation.lower() != obs["vehicle"]["generation"].lower():
                    vehicle_match = False

            # Match by part name
            part_match = True
            if canonical_part and obs.get("part_canonical_name"):
                if canonical_part.lower() != obs["part_canonical_name"].lower():
                    part_match = False

            # Also check title for part name
            title_match = False
            if canonical_part:
                title_lower = obs.get("title", "").lower()
                if canonical_part.lower() in title_lower:
                    title_match = True

            if (vehicle_match and part_match) or title_match:
                filtered_data.append(obs)

        observations = filtered_data
    else:
        # Fall back to fixtures
        observations = fixture_collector.collect(query)

    # Convert to observation format
    external_observations = []
    for obs in observations:
        obs_data = obs if real_data else obs
        external_obs = {
            "price_kzt": obs_data.get("price_kzt", 0),
            "observed_at": obs_data.get("posted_at", datetime.utcnow().isoformat()),
            "observation_type": "MARKET_LISTING",
            "source_type": "EXTERNAL",
            "vehicle_id": None,
            "part_id": None,
            "compatibility_level": "HIGH",
            "compatibility_score": 0.85,
            "condition": obs_data.get("part_info", {}).get("condition", "GOOD"),
            "completeness": obs_data.get("part_info", {}).get("completeness", "STANDARD"),
            "location": obs_data.get("seller_city"),
            "evidence_json": {
                "source": obs_data.get("source"),
                "url": obs_data.get("url"),
                "listing_snapshot_id": obs_data.get("listing_id"),
                "evidence_quotes": [obs_data.get("title", "")],
                "timestamp": obs_data.get("posted_at"),
            },
            "verification_status": "VERIFIED",
        }
        external_observations.append(external_obs)

    # Step 4: Internal sales history (empty for now - would come from database)
    internal_observations = []

    # Step 5: Calculate prices
    pricing_result = pricing_calculator.calculate_prices(
        external_observations=external_observations,
        internal_observations=internal_observations,
        condition=condition,
        completeness=completeness,
        manager_overrides=manager_overrides,
    )

    # Check for insufficient data
    if pricing_result["recommended_price_kzt"] == 0:
        return PriceAnalysisResponse(
            status="INSUFFICIENT_DATA",
            normalized_vehicle={
                "make": make,
                "model": model,
                "generation": generation,
                "engine_code": engine_code,
                "year_from": year,
                "year_to": None,
            },
            normalized_part={
                "canonical_name": canonical_part,
                "category": None,
                "side": side,
                "position": position,
                "completeness": completeness,
            },
            external_market={
                "count": pricing_result["external_count"],
                "outliers_removed": pricing_result["external_outliers_removed"],
                "min_kzt": pricing_result["external_min_kzt"],
                "q1_kzt": pricing_result["external_q1_kzt"],
                "median_kzt": pricing_result["external_median_kzt"],
                "q3_kzt": pricing_result["external_q3_kzt"],
                "max_kzt": pricing_result["external_max_kzt"],
                "iqr_kzt": pricing_result["external_iqr_kzt"],
            },
            shrot47_history={
                "verified_sales_count": pricing_result["internal_verified_count"],
                "asking_count": 0,
                "last_sale_kzt": pricing_result["internal_last_sale_kzt"],
                "weighted_median_kzt": pricing_result["internal_weighted_median_kzt"],
            },
            shrot47_recommendation={
                "quick_sale_price": None,
                "recommended_price": None,
                "upper_market_price": None,
                "confidence_score": None,
                "confidence_level": None,
                "reasoning_factors": ["Недостаточно данных для расчета"],
            },
            clarifying_questions=[],
            variant_splits=[],
            evidence_items=[],
        )

    # Step 6: Build response
    reasoning_factors = []
    if pricing_result["external_count"] > 0:
        reasoning_factors.append(f"Анализ {pricing_result['external_count']} объявлений с рынка РК")
    if pricing_result["internal_verified_count"] > 0:
        reasoning_factors.append(f"Учтено {pricing_result['internal_verified_count']} внутренних продаж")
    if pricing_result["external_outliers_removed"] > 0:
        reasoning_factors.append(f"Отфильтровано {pricing_result['external_outliers_removed']} выбросов")

    # Build evidence items
    evidence_items = []
    for obs in external_observations[:5]:  # Limit to top 5
        evidence = obs.get("evidence_json", {})
        evidence_items.append({
            "source": evidence.get("source", ""),
            "url": evidence.get("url"),
            "quote": evidence.get("evidence_quotes", [""])[0] if evidence.get("evidence_quotes") else "",
            "timestamp": evidence.get("timestamp"),
        })

    return PriceAnalysisResponse(
        status="OK",
        normalized_vehicle={
            "make": make,
            "model": model,
            "generation": generation,
            "engine_code": engine_code,
            "year_from": year,
            "year_to": None,
        },
        normalized_part={
            "canonical_name": canonical_part,
            "category": None,
            "side": side,
            "position": position,
            "completeness": completeness,
        },
        external_market={
            "count": pricing_result["external_count"],
            "outliers_removed": pricing_result["external_outliers_removed"],
            "min_kzt": pricing_result["external_min_kzt"],
            "q1_kzt": pricing_result["external_q1_kzt"],
            "median_kzt": pricing_result["external_median_kzt"],
            "q3_kzt": pricing_result["external_q3_kzt"],
            "max_kzt": pricing_result["external_max_kzt"],
            "iqr_kzt": pricing_result["external_iqr_kzt"],
        },
        shrot47_history={
            "verified_sales_count": pricing_result["internal_verified_count"],
            "asking_count": 0,
            "last_sale_kzt": pricing_result["internal_last_sale_kzt"],
            "weighted_median_kzt": pricing_result["internal_weighted_median_kzt"],
        },
        shrot47_recommendation={
            "quick_sale_price": pricing_result["quick_sale_price_kzt"],
            "recommended_price": pricing_result["recommended_price_kzt"],
            "upper_market_price": pricing_result["upper_market_price_kzt"],
            "confidence_score": pricing_result["confidence_score"],
            "confidence_level": pricing_result["confidence_level"],
            "reasoning_factors": reasoning_factors,
        },
        clarifying_questions=[],
        variant_splits=[],
        evidence_items=evidence_items,
    )


@app.get("/", response_class=HTMLResponse)
async def web_ui():
    """Manager web UI."""
    html_content = """
<!DOCTYPE html>
<html lang="ru">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Price Agent — Шрот 47</title>
    <script src="https://cdn.tailwindcss.com"></script>
</head>
<body class="bg-gray-100 min-h-screen">
    <div class="container mx-auto px-4 py-8">
        <h1 class="text-3xl font-bold text-gray-800 mb-6">Price Agent — Шрот 47</h1>

        <div class="bg-white rounded-lg shadow-md p-6 mb-6">
            <h2 class="text-xl font-semibold mb-4">Оценка цены запчасти</h2>
            <form id="priceForm" class="space-y-4">
                <div>
                    <label class="block text-sm font-medium text-gray-700 mb-1">Запрос (можно использовать сленг)</label>
                    <input
                        type="text"
                        id="query"
                        name="query"
                        class="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
                        placeholder="Например: гена на пассат б5 1.8"
                        required
                    >
                </div>
                <div class="grid grid-cols-1 md:grid-cols-2 gap-4">
                    <div>
                        <label class="block text-sm font-medium text-gray-700 mb-1">Состояние</label>
                        <select id="condition" name="condition" class="w-full px-3 py-2 border border-gray-300 rounded-md">
                            <option value="GOOD">Хорошее</option>
                            <option value="DEFECT">С дефектом</option>
                            <option value="EXCELLENT">Отличное</option>
                            <option value="UNKNOWN">Неизвестно</option>
                        </select>
                    </div>
                    <div>
                        <label class="block text-sm font-medium text-gray-700 mb-1">Комплектность</label>
                        <select id="completeness" name="completeness" class="w-full px-3 py-2 border border-gray-300 rounded-md">
                            <option value="STANDARD">Стандарт</option>
                            <option value="BARE">Голый столб</option>
                            <option value="COMPLETE">В сборе</option>
                            <option value="UNKNOWN">Неизвестно</option>
                        </select>
                    </div>
                </div>
                <div>
                    <label class="block text-sm font-medium text-gray-700 mb-1">Наценка менеджера (%)</label>
                    <input
                        type="number"
                        id="markup"
                        name="markup"
                        class="w-full px-3 py-2 border border-gray-300 rounded-md"
                        placeholder="0"
                        value="0"
                    >
                </div>
                <button
                    type="submit"
                    class="w-full bg-blue-600 text-white py-2 px-4 rounded-md hover:bg-blue-700 transition"
                >
                    Рассчитать цену
                </button>
            </form>
        </div>

        <div id="results" class="hidden space-y-6">
            <div class="bg-white rounded-lg shadow-md p-6">
                <h2 class="text-xl font-semibold mb-4">Рекомендация Шрот 47</h2>
                <div class="grid grid-cols-1 md:grid-cols-3 gap-4">
                    <div class="bg-green-50 p-4 rounded-lg">
                        <div class="text-sm text-gray-600">Быстрая продажа</div>
                        <div id="quickPrice" class="text-2xl font-bold text-green-700">— ₸</div>
                    </div>
                    <div class="bg-blue-50 p-4 rounded-lg">
                        <div class="text-sm text-gray-600">Рекомендованная цена</div>
                        <div id="recommendedPrice" class="text-2xl font-bold text-blue-700">— ₸</div>
                    </div>
                    <div class="bg-purple-50 p-4 rounded-lg">
                        <div class="text-sm text-gray-600">Верх рынка</div>
                        <div id="upperPrice" class="text-2xl font-bold text-purple-700">— ₸</div>
                    </div>
                </div>
                <div class="mt-4">
                    <div class="text-sm text-gray-600">Уровень достоверности</div>
                    <div id="confidenceLevel" class="text-lg font-semibold">—</div>
                    <div id="confidenceScore" class="text-sm text-gray-500">Оценка: —</div>
                </div>
            </div>

            <div class="bg-white rounded-lg shadow-md p-6">
                <h2 class="text-xl font-semibold mb-4">Рынок РК</h2>
                <div class="grid grid-cols-2 md:grid-cols-4 gap-4 text-sm">
                    <div>
                        <div class="text-gray-600">Количество</div>
                        <div id="marketCount" class="font-semibold">—</div>
                    </div>
                    <div>
                        <div class="text-gray-600">Минимум</div>
                        <div id="marketMin" class="font-semibold">— ₸</div>
                    </div>
                    <div>
                        <div class="text-gray-600">Медиана</div>
                        <div id="marketMedian" class="font-semibold">— ₸</div>
                    </div>
                    <div>
                        <div class="text-gray-600">Максимум</div>
                        <div id="marketMax" class="font-semibold">— ₸</div>
                    </div>
                </div>
            </div>

            <div class="bg-white rounded-lg shadow-md p-6">
                <h2 class="text-xl font-semibold mb-4">История Шрот 47</h2>
                <div class="grid grid-cols-2 md:grid-cols-2 gap-4 text-sm">
                    <div>
                        <div class="text-gray-600">Подтвержденные продажи</div>
                        <div id="salesCount" class="font-semibold">—</div>
                    </div>
                    <div>
                        <div class="text-gray-600">Последняя продажа</div>
                        <div id="lastSale" class="font-semibold">— ₸</div>
                    </div>
                </div>
            </div>

            <div class="bg-white rounded-lg shadow-md p-6">
                <h2 class="text-xl font-semibold mb-4">Доказательства</h2>
                <div id="evidenceList" class="space-y-2">
                    <!-- Evidence items will be inserted here -->
                </div>
            </div>
        </div>
    </div>

    <script>
        document.getElementById('priceForm').addEventListener('submit', async (e) => {
            e.preventDefault();

            const query = document.getElementById('query').value;
            const condition = document.getElementById('condition').value;
            const completeness = document.getElementById('completeness').value;
            const markup = parseInt(document.getElementById('markup').value) || 0;

            const requestBody = {
                query,
                condition,
                completeness,
                manager_overrides: markup > 0 ? { markup_percent: markup } : null
            };

            try {
                const response = await fetch('/api/v1/price/analyze', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify(requestBody)
                });

                const data = await response.json();

                document.getElementById('results').classList.remove('hidden');

                // Update recommendation
                document.getElementById('quickPrice').textContent = data.shrot47_recommendation.quick_sale_price ? data.shrot47_recommendation.quick_sale_price.toLocaleString() + ' ₸' : '— ₸';
                document.getElementById('recommendedPrice').textContent = data.shrot47_recommendation.recommended_price ? data.shrot47_recommendation.recommended_price.toLocaleString() + ' ₸' : '— ₸';
                document.getElementById('upperPrice').textContent = data.shrot47_recommendation.upper_market_price ? data.shrot47_recommendation.upper_market_price.toLocaleString() + ' ₸' : '— ₸';

                // Update confidence
                const confidenceEl = document.getElementById('confidenceLevel');
                confidenceEl.textContent = data.shrot47_recommendation.confidence_level || '—';
                confidenceEl.className = 'text-lg font-semibold ' + (data.shrot47_recommendation.confidence_level === 'HIGH' ? 'text-green-600' : data.shrot47_recommendation.confidence_level === 'MEDIUM' ? 'text-yellow-600' : 'text-red-600');
                document.getElementById('confidenceScore').textContent = data.shrot47_recommendation.confidence_score ? `Оценка: ${data.shrot47_recommendation.confidence_score}/100` : 'Оценка: —';

                // Update market stats
                document.getElementById('marketCount').textContent = data.external_market.count;
                document.getElementById('marketMin').textContent = data.external_market.min_kzt ? data.external_market.min_kzt.toLocaleString() + ' ₸' : '— ₸';
                document.getElementById('marketMedian').textContent = data.external_market.median_kzt ? data.external_market.median_kzt.toLocaleString() + ' ₸' : '— ₸';
                document.getElementById('marketMax').textContent = data.external_market.max_kzt ? data.external_market.max_kzt.toLocaleString() + ' ₸' : '— ₸';

                // Update history
                document.getElementById('salesCount').textContent = data.shrot47_history.verified_sales_count;
                document.getElementById('lastSale').textContent = data.shrot47_history.last_sale_kzt ? data.shrot47_history.last_sale_kzt.toLocaleString() + ' ₸' : '— ₸';

                // Update evidence
                const evidenceList = document.getElementById('evidenceList');
                evidenceList.innerHTML = '';
                data.evidence_items.forEach(item => {
                    const div = document.createElement('div');
                    div.className = 'p-3 bg-gray-50 rounded text-sm';
                    div.innerHTML = `
                        <div class="font-medium">${item.source}</div>
                        <div class="text-gray-600">${item.quote}</div>
                        ${item.url ? `<a href="${item.url}" target="_blank" class="text-blue-600 hover:underline">${item.url}</a>` : ''}
                    `;
                    evidenceList.appendChild(div);
                });

                // Handle ambiguous variants
                if (data.status === 'AMBIGUOUS_PART_VARIANT') {
                    alert('Требуется уточнение: ' + data.clarifying_questions.join(', '));
                }

                // Handle insufficient data
                if (data.status === 'INSUFFICIENT_DATA') {
                    alert('Недостаточно данных для расчета цены');
                }

            } catch (error) {
                console.error('Error:', error);
                alert('Ошибка при расчете цены');
            }
        });
    </script>
</body>
</html>
    """
    return HTMLResponse(content=html_content)
