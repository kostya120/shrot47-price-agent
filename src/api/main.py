"""FastAPI main application."""

from fastapi import Depends, FastAPI
from sqlalchemy.ext.asyncio import AsyncSession
from ..core.database import AsyncSessionLocal
from ..core.config import get_settings
from .analysis import analyze
from fastapi.responses import HTMLResponse

from .guard import NetworkGuardMiddleware

from ..schemas.price import PriceAnalysisRequest, PriceAnalysisResponse
from ..schemas.health import HealthResponse
from ..normalizers.vehicle_resolver import VehicleResolver
from ..normalizers.part_resolver import PartResolver
from ..compatibility.engine import CompatibilityEngine
from ..collectors.fixture_collector import LocalFixtureCollector
from ..collectors.csv_importer import CsvImporter
from ..pricing.calculator import PricingCalculator

app = FastAPI(
    title="Price Agent API",
    description="Price estimation system for «Шрот 47» auto salvage yard",
    version="0.1.0",
)
app.add_middleware(NetworkGuardMiddleware)


# Initialize components
vehicle_resolver = VehicleResolver()
part_resolver = PartResolver()
compatibility_engine = CompatibilityEngine()
fixture_collector = LocalFixtureCollector()
csv_importer = CsvImporter()
pricing_calculator = PricingCalculator()
settings = get_settings()

# Try to load real data from CSV
try:
    real_data = csv_importer.import_from_file(settings.market_csv_path)
    print(f"Loaded {len(real_data)} real market observations from CSV")
except FileNotFoundError:
    real_data = []
    print("No real CSV data found; price analysis will return insufficient data")


@app.get("/api/v1/health", response_model=HealthResponse)
async def health_check():
    """Health check endpoint."""
    return HealthResponse(
        status="OK",
        database="SQLite",
        version="0.1.0",
    )


async def history_session():
    async with AsyncSessionLocal() as session:
        yield session


@app.post("/api/v1/price/analyze", response_model=PriceAnalysisResponse)
async def analyze_price(
    request: PriceAnalysisRequest, session: AsyncSession = Depends(history_session)
):
    listings = real_data
    if settings.demo_mode and not listings:
        listings = [
            {**row, "verification_status": "VERIFIED"} for row in fixture_collector.fixtures
        ]
    return await analyze(
        request,
        session,
        vehicle_resolver=vehicle_resolver,
        part_resolver=part_resolver,
        compatibility_engine=compatibility_engine,
        pricing_calculator=pricing_calculator,
        listings=listings,
        demo_mode=settings.demo_mode,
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
                            <option value="">Из запроса</option>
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
                <div>
                    <label class="block text-sm font-medium text-gray-700 mb-1">Ключ доступа</label>
                    <input
                        type="password"
                        id="apiKey"
                        name="apiKey"
                        autocomplete="off"
                        class="w-full px-3 py-2 border border-gray-300 rounded-md"
                        placeholder="Нужен только если открываете не с этого компьютера"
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
        const storedKey = sessionStorage.getItem('priceAgentKey');
        if (storedKey) document.getElementById('apiKey').value = storedKey;

        document.getElementById('priceForm').addEventListener('submit', async (e) => {
            e.preventDefault();

            const query = document.getElementById('query').value;
            const condition = document.getElementById('condition').value;
            const completeness = document.getElementById('completeness').value;
            const markup = parseInt(document.getElementById('markup').value) || 0;
            const apiKey = document.getElementById('apiKey').value.trim();
            if (apiKey) sessionStorage.setItem('priceAgentKey', apiKey);

            const requestBody = {
                query,
                condition,
                completeness: completeness || null,
                manager_overrides: markup > 0 ? { markup_percent: markup } : null
            };

            try {
                const response = await fetch('/api/v1/price/analyze', {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json',
                        ...(apiKey ? {'X-API-Key': apiKey} : {})
                    },
                    body: JSON.stringify(requestBody)
                });

                const data = await response.json();
                if (response.status === 401) {
                    throw new Error('Нет доступа. Введите ключ доступа сервера.');
                }
                if (!response.ok) {
                    throw new Error(typeof data.detail === 'string' ? data.detail : 'Проверьте параметры запроса');
                }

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
                evidenceList.replaceChildren();
                data.evidence_items.forEach(item => {
                    const div = document.createElement('div');
                    div.className = 'p-3 bg-gray-50 rounded text-sm';
                    const source = document.createElement('div');
                    source.className = 'font-medium';
                    source.textContent = item.source;
                    const quote = document.createElement('div');
                    quote.className = 'text-gray-600';
                    quote.textContent = item.quote;
                    div.append(source, quote);
                    try {
                        const url = new URL(item.url);
                        if (['http:', 'https:'].includes(url.protocol)) {
                            const link = document.createElement('a');
                            link.href = url.href;
                            link.target = '_blank';
                            link.rel = 'noopener noreferrer';
                            link.textContent = item.url;
                            link.className = 'text-blue-600 hover:underline';
                            div.appendChild(link);
                        }
                    } catch (_) { /* Missing or invalid links are omitted. */ }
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
                alert(error.message || 'Ошибка при расчете цены');
            }
        });
    </script>
</body>
</html>
    """
    return HTMLResponse(content=html_content)
