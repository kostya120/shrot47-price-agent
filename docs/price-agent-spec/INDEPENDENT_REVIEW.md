# Независимый статический аудит SHROT47 Price Agent и Parser

## Примечание координатора проверки (Codex), 2026-12-01

**Gemini-аудит состоялся, прежний блокер авторизации снят в интерактивной пользовательской сессии.** Antigravity CLI 1.5.20, Gemini 4 Hydrogen (High), ответ на минимальный запрос `AGY_AUTH_OK` получен. Затем модель прочитала шесть файлов (инструкция и пять материалов) и создала единственный файл `GEMINI_REVIEW.md`. В исходной пользовательской сессии интеграция прошла; служебный запуск CLI из Codex по-прежнему не имел авторизованной сессии, поэтому независимый аудит был выполнен именно через пользовательский Antigravity CLI. SHA-256 исходного отчёта: `8dd05fefb187c031aee2fda6ee6f190737e7ec0cbf2a0c47cd3b0d3b7fba97e0`.

Перед публикацией `gh pr view` подтвердил все три исходных head SHA; проверено наличие всех десяти строк P0–P2 и отдельной строки Parser #5. Issues #5–#14 Price Agent и #5 Parser остаются OPEN. Три PR также OPEN. Снимки исходников не включали реальные клиентские/рыночные данные, конфигурацию с секретами или credentials. Приведённый далее текст — фактический отчёт независимой модели; замечания не исправлялись в коде.

**Уточнения по местным доказательствам (не выводы Gemini):**

- Замечание Gemini о том, что ссылка на условное разрешение владельца отсутствует в README, основано на ограниченном пакете. В корневом `README.md:5–7` ревизии `97fb504` действительно есть условная политика выпуска от 2026-11-30. Этот конкретный пункт следует считать подтверждённым статически, а не документационным FAIL. Разрешение условное; в рамках текущей задачи merge/deploy/production/client outbound запрещены.
- Идентичность схем подтверждена дополнительно по Git blob `28e8292aba5973f230c260ccd7fb950a2b0d8b46` в обоих репозиториях. SHA-256 рабочих копий различаются из-за преобразования окончаний строк и совпадают с двумя соответствующими значениями в `contracts/UPSTREAM.json` Price Agent. Это не доказывает соответствие deployed Worker.
- Прямой путь поиска в коде существует, но `src/core/config.py:18–19` содержит значения по умолчанию `False` для `parser_snapshots_enabled` и `live_search_enabled`. Статическое замечание не означает, что LIVE фактически включён. Runtime не проверялся.
- На исследованных SHA `gh pr checks` показал PASS для [PR #15 pytest](https://github.com/kostya120/shrot47-price-agent/actions/runs/46530838040/job/142243999707), [PR #4 pytest](https://github.com/kostya120/shrot47-price-agent/actions/runs/46297823644/job/141455706093), [Parser #3 contract](https://github.com/kostya120/shrot47-kolesa-parser/actions/runs/46297382616/job/141454324588), [Parser #3 test](https://github.com/kostya120/shrot47-kolesa-parser/actions/runs/46297382197/job/141454322949) и [Parser #3 worker](https://github.com/kostya120/shrot47-kolesa-parser/actions/runs/46297382196/job/141454323292). Devin Review имел зелёный статус, но полное ревью было пропущено. CI не заменяет фактические независимые тесты.

**Итог остаётся FAIL / NO-GO.** Статическая QA Gemini завершена, динамическая/эксплуатационная QA BLOCKED. Код, production, LIVE, merge и клиентские отправки не изменялись. Изменение в PR #15 касается только этого отчёта; SHA документации ниже относится к состоянию до его публикации.

---

## Оригинальный отчёт Gemini

**Модель аудитора:** Gemini 4 Hydrogen High  
**Тип проверки:** Исключительно статический read-only аудит предоставленных обезличенных текстовых снимков (`manifest.json`, `documentation.txt`, `price.txt`, `parser.txt`, `issues.txt`).  
**Ограничения выполнения:** Код, unit/integration/e2e-тесты, линтеры, миграции, сетевые запросы, Cloudflare Workers и FastAPI-приложение **не запускались**. Исторические сведения о CI (например, из `issues.txt`) не приравниваются к независимой QA. Строки `[REDACTED]` и `[URL OMITTED]` в пакете не восстанавливались.  
**Статус допуска:** Настоящий отчёт **не является разрешением на выпуск** (`merge`, `deploy`, `production`, `LIVE` или клиентские отправки).

## Исследуемые ревизии (`manifest.json`)

| Группа | SHA | Файлов | Размер (байт) |
|---|---|---|---|
| `documentation` | `97fb504a68c253c426d4069010faf6af73ae618a` | 5 | 26 576 |
| `price` | `67235b497b12b73d7a21ea823f6506c29d1eea62` | 65 | 377 655 |
| `parser` | `17c51a476c4752487919c2f631681ed44627c544` | 12 | 133 722 |

---

## Сводная таблица соответствия (P0.1–P2.1 и Parser #5)

> Критерии статусов: `PASS` выставляется только для конкретно доказанного статического критерия (не для всего требования без фактического запуска тестов); `FAIL` — при наличии конкретного несоответствующего кода или отсутствии необходимой реализации; `BLOCKED` — при невозможности подтвердить критерий без отсутствующих материалов или реального запуска.

| ID | Issue | Документация | Статическая реализация | Доказательство (`репозиторий:файл:строка`) | Тестовое покрытие | Независимая приёмка | Остаточный риск |
|---|---|---|---|---|---|---|---|
| **P0.1** | `shrot47-price-agent #5` | Описано (`MASTER_SPEC.md:7-8`, `DATA_AND_API.md:6`, `ACCEPTANCE.md:5`) | **FAIL** (частично: есть `VehicleResolver`, `PartResolver`, `SLANG_DICT`; отсутствуют Opel-коды, разбор КПП/кузова/привода/ревизии/OEM/VIN/KK, provenance полей; баги: `"хundai"`, подстрочные `"3"/"6"/"GL"/"ML"`, `"л"`→`LEFT`, неконтрактные `CENTER`/`UPPER`/`LOWER`) | `price:src/normalizers/vehicle_resolver.py:12-83,166-226,365-367,438-456`; `price:src/normalizers/part_resolver.py:16-103`; `price:src/normalizers/slang.py:3-222`; `price:src/compatibility/engine.py:93-144` | Частичное статическое (`price:tests/test_golden_25_cases.py:42-218`; `price:tests/test_audit_regressions.py:299-306,336-343,432-435`; `price:tests/test_review_fixes.py:12-28`; `price:tests/test_pr4_regressions.py:281-288`). Нет кейсов Opel, KK, OEM/ревизии, конфликта КПП/стороны | **FAIL** (плюс `BLOCKED` по runtime-прогону тестов) | Высокий: ложное определение `"2.0 л"` как `LEFT`, ложное сопоставление моделей `"3"/"6"`, потеря модификаций VAG/BMW/Mercedes/Opel |
| **P0.2** | `shrot47-price-agent #6` | Описано (`MASTER_SPEC.md:9-10`, `DATA_AND_API.md:7`, `ACCEPTANCE.md:6`) | **FAIL** (частично: есть `CompatibilityEngine`, неиспользуемая ORM-модель `PartCompatibilityRule`, `decide_parser_candidate`; нет каталога OEM-применяемости с версией/датой/ограничениями/направлением, нет разделения кроссов, `EXACT` никогда не возвращается, рестайлинг не проверяется, gate ставит `VERIFIED_MATCH` при пустых опциональных полях запроса) | `price:src/compatibility/engine.py:7-91`; `price:src/models/compatibility_rule.py:9-25`; `price:src/quality/parser_gate.py:8-55`; `price:src/api/analysis.py:77-126` | Базовые gate/completeness тесты (`price:tests/test_parser_contract_bridge.py:134-186`; `price:tests/test_review_fixes.py:30-48`; `price:tests/test_pr4_regressions.py:26-46`; `price:tests/test_audit_regressions.py:127-152,214-220`). Нет тестов OEM-каталога, суффиксов, рестайлинга, кроссов | **FAIL** | Высокий: выдача цены по несовместимым рестайлингу/суффиксам при неуказанном `engine_code`/`oem_number` |
| **P0.3** | `shrot47-price-agent #7` | Описано (`MASTER_SPEC.md:11-12`, `DATA_AND_API.md:8-9,20`, `ACCEPTANCE.md:7`) | **FAIL** (частично: идемпотентный `import_result`, карантин нечисловых цен и `DeduplicationEngine` есть; но в `_NON_SALE` нет аренды/доставки/целого авто/условной цены, `csv_importer` не фильтрует мусор, `live_search.py` отбрасывает нечисловые цены вместо карантина, `DeduplicationEngine` не кластеризует Parser-листинги между площадками из-за отсутствия `description`/телефона и включения `url` в `content_hash`, нет `duplicate_group_id` и БД-хранения причин) | `price:src/quality/deduplication.py:7-141`; `price:src/quality/pipeline.py:48-88`; `price:src/collectors/parser_contract.py:90-210`; `price:src/collectors/parser_import.py:18-139`; `price:src/normalizers/part_resolver.py:106-125`; `parser:cloudflare_worker/src/index.mjs:101-120` | Есть тесты импорта/истории/дублей (`price:tests/test_parser_snapshot_import.py:15-48`; `price:tests/test_pa03_pa04_e2e.py:149-216`; `price:tests/test_audit_regressions.py:104-125,183-186,271-285`; `price:tests/test_pr4_regressions.py:48-92`). Нет тестов аренды/доставки/целого авто/условной цены/новых аналогов и межплощадочных кластеров | **FAIL** | Средний/Высокий: завышение `N` межплощадочными повторами и попадание неучтённых категорий мусора |
| **P0.4** | `shrot47-price-agent #8` | Описано (`MASTER_SPEC.md:13-14`, `DATA_AND_API.md:8,10,16,18`, `ACCEPTANCE.md:8`) | **FAIL** (не реализовано: поддерживается только `KZT`/`kolesa_kz`; нет РФ/RUB коридора, Drom/Euroauto, FX с датой/источником/курсом, раздельных рыночных структур ответа) | `price:src/schemas/price.py:59-125`; `price:src/collectors/parser_contract.py:99,131-147`; `price:src/pricing/calculator.py:48-164`; `parser:contracts/v1/shrot47-contract-v1.schema.json:274-279,849-855` | Отсутствует для РФ/RUB и FX (есть только отклонение `USD` в `price:tests/test_parser_contract_bridge.py:103`) | **FAIL** | Критический для multi-market: рынок РФ и FX отсутствуют полностью |
| **P0.5** | `shrot47-price-agent #9` | Описано (`MASTER_SPEC.md:15-16`, `DATA_AND_API.md:4,16`, `ACCEPTANCE.md:9`) | **FAIL** (частично: Worker fail-closed на 429/403/timeout/challenge/HTML limit; в Price Agent есть `VERIFIED` gate, защита от `FIXTURE` и `ASKING_PRICE`-only. Но: 90-дневный фильтр свежести в `analysis.py:90` не применяется к CSV и внутренней истории; `live_search.py` глотает 429/403/timeout и не проверяет CAPTCHA/размер HTML; `calculator.py:180` может использовать `ext_median` при 100% выбросов; пороги не версионированы; нет сохранения последней достоверной оценки; нет `PARTIAL`/`SOURCE_UNAVAILABLE` в API) | `price:src/api/analysis.py:73-167`; `price:src/collectors/live_search.py:62-84`; `price:src/quality/gate.py:41-259`; `price:src/pricing/iqr.py:25-88`; `price:src/pricing/calculator.py:78-81,175-193,295-309`; `parser:cloudflare_worker/src/index.mjs:200-236` | Есть мок-тесты Parser на 429/403/timeout/challenge (`parser:cloudflare_worker/test/review.test.mjs:85-133`; `parser:python_client/tests/test_kolesa_client.py:90-133`) и Price Agent на битые даты/малую выборку/unverified (`price:tests/test_audit_regressions.py:154-181`; `price:tests/test_price_evidence.py:70-89`). Нет тестов Price Agent на 429/timeout/stale CSV/100% IQR outliers | **FAIL** | Высокий: устаревший CSV даёт ложную рекомендацию; `live_search.py` скрывает деградацию источника |
| **P0.6** | `shrot47-price-agent #10` | Описано (`MASTER_SPEC.md:17-18`, `DATA_AND_API.md:10,16`, `ACCEPTANCE.md:10`) | **FAIL** (частично: `evidence_items[:5]` в ответе и `parser_price_snapshots` в БД; но `analysis.py` не создаёт `calculation_id`, не пишет `PriceAnalysis`/`PriceRecommendation`/неизменяемую карточку с полными `snapshot_id`, inclusion/exclusion `ListingDecision`, весами и версиями алгоритма; нет `replay`) | `price:src/api/analysis.py:178-197`; `price:src/schemas/price.py:92-125`; `price:src/models/price_observation.py:34-80`; `price:src/collectors/parser_import.py:18-25,98-138` | Есть тесты редукции контактов и `evidence_items` (`price:tests/test_pr4_regressions.py:26-41`; `price:tests/test_audit_regressions.py:383-396`; `price:tests/test_evidence_ui.py:11-49`). Нет тестов карточки расчёта и `replay` | **FAIL** | Высокий: расчёты не воспроизводимы ретроспективно и не привязаны к `calculation_id` |
| **P1.1** | `shrot47-price-agent #11` | Описано (`MASTER_SPEC.md:19-20`, `DATA_AND_API.md:11`, `ACCEPTANCE.md:11`) | **FAIL** (не реализовано: нет планировщика, `RefreshRun`, квот, `STOP`, lock, idempotency key цикла, checkpoint, dry-run; `AgentRun` не используется) | `price:src/models/audit.py:9-24` (неиспользуемая модель) | Отсутствует | **FAIL** | Средний/Высокий: отсутствие управляемого цикла обновления |
| **P1.2** | `shrot47-price-agent #12` | Описано (`MASTER_SPEC.md:21-22`, `DATA_AND_API.md:12`, `ACCEPTANCE.md:12`) | **FAIL** (не реализовано: есть только ORM-модели `Request`/`RequestPart`/`Sale`/`PriceObservation` и чтение `history.py`; нет разделения заявок/офферов/оплат/отмен/возвратов, когортной конверсии, `null` при нулевом знаменателе, `Asia/Almaty` периодизации, импорта `DemandEvent`) | `price:src/models/request.py:9-43`; `price:src/models/sale.py:9-26`; `price:src/collectors/history.py:9-46`; `price:src/core/config.py:33` | Есть только тесты чтения `PriceObservation` и дедупа `sale_id` (`price:tests/test_audit_regressions.py:222-323`; `price:tests/test_review_fixes.py:50-90`). Нет тестов P1.2 | **FAIL** | Средний: нет аналитики спроса, конверсии, отмен и возвратов |
| **P1.3** | `shrot47-price-agent #13` | Описано (`MASTER_SPEC.md:23-24`, `DATA_AND_API.md:13`, `ACCEPTANCE.md:13`) | **FAIL** (не реализовано: нет `InventorySnapshot`, источника остатков, расчёта дней хранения, sell-through, запаса в днях, классификации ликвидности) | Отсутствует в `price:src/` | Отсутствует | **FAIL** | Средний: нет оценки ликвидности склада |
| **P2.1** | `shrot47-price-agent #14` | Описано (`MASTER_SPEC.md:25-26`, `DATA_AND_API.md:14`, `ACCEPTANCE.md:14`) | **FAIL** (не реализовано: нет `DonorScenario`, взаимоисключающих групп агрегата/компонентов, cash flow, безубыточности, max закупочной цены и чувствительности) | Отсутствует в `price:src/` | Отсутствует | **FAIL** | Низкий/Средний (P2): сценарная экономика донора отсутствует |
| **Parser #5** | `shrot47-kolesa-parser #5` | Описано (`KOLESA_PARSER_SPEC.md`, `OWNER_WORKER_RUNBOOK.md`, `PARSER_BRIDGE.md`, `RELEASE_RUNBOOK.md`) | **BLOCKED / PARTIAL** (Worker fail-closed и схема v1.0.0 идентичны в обоих репо; но Price Agent `live_search.py` обходит Worker напрямую, `ctx.access.getIdentity()` и `wrangler.toml`/deployed Worker не подтверждены, реальные селекторы не проверены, cron отсутствует) | `parser:cloudflare_worker/src/index.mjs:1-276`; `parser:contracts/v1/shrot47-contract-v1.schema.json:1-1717`; `price:contracts/shrot47-contract-v1.schema.json:1-1717`; `price:src/collectors/live_search.py:62-84` | Есть мок/офлайн тесты (`parser:tests/owner-worker.test.mjs`, `parser:tests/contract/test_gate_owner.py`, `price:tests/test_parser_contract_bridge.py`, `price:tests/test_parser_snapshot_import.py`). DO и `HTMLRewriter` замоканы; `UPSTREAM.json` sha256 скрыт `[REDACTED]` | **BLOCKED** (плюс `FAIL` по обходу Worker в `live_search.py`) | Критический: расхождение runtime интеграции и непроверенная связка с Cloudflare Access |

---

## Проверка трёх PR и Parser Issue #5

### 1. PR #15 — Документация (`documentation` SHA `97fb504a68c253c426d4069010faf6af73ae618a`)

**Позитивные статические критерии (`PASS`):**
- Полнота охвата P0.1–P2.1 и прослеживаемость к Issues #5–#14 и Parser #5 (`documentation:docs/price-agent-spec/MASTER_SPEC.md:7-26,30`). **PASS** (статически).
- Явное разделение нормативного кандидата и фактической реализации, запрет закрытия по одному зелёному CI (`documentation:docs/price-agent-spec/MASTER_SPEC.md:2,30`; `documentation:docs/price-agent-spec/ACCEPTANCE.md:2,23`; `documentation:docs/price-agent-spec/README.md:6`). **PASS** (статически).
- Продуманная матрица позитивных/негативных тестов и протокол приёмки, включающий owner-only E2E, rollback и kill switch (`documentation:docs/price-agent-spec/ACCEPTANCE.md:5-21`; `documentation:docs/price-agent-spec/RELEASE_RUNBOOK.md:4-12`). **PASS** (статически).

**Конфликты и пробелы (`FAIL` / `BLOCKED`):**
- **Неверная ссылка на разрешение владельца (`FAIL`)**: `documentation:docs/price-agent-spec/MASTER_SPEC.md:6` утверждает «README уже содержит разрешение владельца на условный выпуск», однако в `documentation:docs/price-agent-spec/README.md:1-6` этого разрешения нет — оно находится в `documentation:docs/price-agent-spec/RELEASE_RUNBOOK.md:2`.
- **Конфликт API-контракта с текущим кодом (`FAIL`)**: `documentation:docs/price-agent-spec/DATA_AND_API.md:16` требует в ответе `calculation_id`, `market results`, `confidence`, `data_as_of`, `evidence references`, статусы `OK`, `NEEDS_CLARIFICATION`, `INSUFFICIENT_DATA`, `PARTIAL`, `SOURCE_UNAVAILABLE`. В текущем `price:src/schemas/price.py:114-125` поля другие (`normalized_vehicle`, `external_market`, `shrot47_recommendation`, `evidence_items`), отсутствует `calculation_id` и `data_as_of`, используется `AMBIGUOUS_PART_VARIANT`. Аналогично `GET /api/v1/health` в `price:src/api/main.py:44-51` не соответствует схеме `Health` контракта v1.0.0 (`status: "ok"`, `service`, `time`). ADR для миграции контракта отсутствует.
- **Конфликт уникальных ограничений БД (`FAIL`)**: `documentation:docs/price-agent-spec/DATA_AND_API.md:20` требует `unique(snapshot_id)` для снимков, тогда как `price:src/collectors/parser_import.py:18-22` задаёт составной первичный ключ `(source, listing_id, snapshot_id)`.
- **Выход за текущие границы по клиентскому контуру (`FAIL` по согласованности с Issues)**: `documentation:docs/price-agent-spec/RELEASE_RUNBOOK.md:2,8` описывает клиентский outbound-контур, при этом все текущие Issues (#5–#14 и Parser #5) явно запрещают изменять клиентский WhatsApp/outbound/webhook.
- **Непроверяемая согласованность с базовыми документами (`BLOCKED`)**: `documentation:docs/price-agent-spec/MASTER_SPEC.md:6` ссылается на `ARCHITECTURE`, `DATA_MODEL`, `PRICE_LOGIC`, `MATCHING_AND_SLANG`, `CONFIDENCE_AND_QA`, `DATA_SOURCES`, `AUDIT_FIXES`, которые отсутствуют в данном статическом пакете.
- **Сверка CI с `ACCEPTANCE.md` (`BLOCKED` частично)**: В `price:.github/workflows/test.yml:22-23` запускается `python -m pytest -q` (с `node-version: "22"`), что покрывает pytest, `test_evidence_ui.py` и `test_parser_snapshot_import.py`; однако CI-файл репозитория `parser` в пакете отсутствует.

---

### 2. Price Agent PR #4 (`price` SHA `67235b497b12b73d7a21ea823f6506c29d1eea62`)

**Подтверждённые статические критерии (`PASS` в узких границах):**
- Каноническая JSON-схема `price:contracts/shrot47-contract-v1.schema.json:1-1717` полностью совпадает с `parser:contracts/v1/shrot47-contract-v1.schema.json:1-1717` (v1.0.0). **PASS** (статическая сверка текста; контрольная сумма `contracts/UPSTREAM.json` скрыта `[REDACTED]` — сверка хэша `BLOCKED`).
- `import_live_candidates` (`price:src/collectors/parser_contract.py:156-210`) реализует fail-closed валидацию по Draft 2020-12: отклоняет `FIXTURE`, не-`kolesa_kz`, `is_synthetic=True`, не-`KZT`, нулевую/нецелую цену, отсутствие ценового `evidence`, не-HTTPS/не-Kolesa URL, и присваивает кандидатам статус `PROBABLE` без копирования `description` и контактов продавца. **PASS** (статически; исполнение тестов `BLOCKED`).
- `eligible_observations` (`price:src/quality/pipeline.py:48-88`) пропускает в расчёт только `VERIFIED` наблюдения с валидной датой, положительной ценой, доказательством, совместимостью `EXACT`/`HIGH` и без конфликта цены на последний снимок. **PASS** (статически).
- `PricingCalculator` (`price:src/pricing/calculator.py:79-80,175-192`) не формирует внутреннюю цену по одному `ASKING_PRICE` без внешней выборки или `FINAL_SALE_PRICE`, и требует `>= 2` чистых внешних наблюдений либо `total_internal_weight >= 1.0`. **PASS** (статически).
- `backup` (`price:src/core/sqlite_backup.py:9-22`) использует SQLite online backup API (`mode=ro`, `PRAGMA integrity_check`, отказ перезаписи существующего файла). **PASS** (статически).
- Рендерер `evidenceList` в Web UI (`price:src/api/main.py:269-299`) использует `textContent` вместо `innerHTML` и проверяет `http:`/`https:` через `new URL(...)` с `rel="noopener noreferrer"`. **PASS** (статически).

**Выявленные дефекты (`FAIL`):**
1. **`live_search.py` обходит Parser Worker и защитные ограничения (`price:src/collectors/live_search.py:15-19,62-120`; `price:src/api/analysis.py:105-122`)**: При `LIVE_SEARCH_ENABLED=true` Price Agent напрямую запрашивает `kolesa.kz` с браузерным User-Agent, `follow_redirects=True` (без проверки домена), без проверки `KOLESA_WRITTEN_PERMISSION`, без rate limiter, без `max_html_bytes`, без детектирования CAPTCHA/429/403 (ошибки молча превращаются в `None` → `INSUFFICIENT_DATA`), и отбрасывает нечисловые цены вместо карантина. Кроме того, `analysis.py:117` вызывает `import_result(live_batch, database=engine)` с глобальным `engine` вместо `session.get_bind()`.
2. **Дефекты нормализации и совместимости (`VehicleResolver`, `PartResolver`, `CompatibilityEngine`, `parser_gate.py`)**:
   - Опечатка `"хundai": "Hyundai"` (`price:src/normalizers/vehicle_resolver.py:173`).
   - Поиск модели без границ слов (`price:src/normalizers/vehicle_resolver.py:365-367`): `"3"`, `"6"` (Mazda), `"GL"`, `"ML"` (Mercedes) срабатывают на годы (`2003`, `2006`), объёмы (`1.6`) и прочие подстроки; `"3"`/`"6"` в `model_to_make` (`line 209-211`) выводят `Mazda` из `"3 пина"`.
   - Fuzzy fallback на всю строку запроса (`price:src/normalizers/vehicle_resolver.py:217-224`; `price:src/normalizers/part_resolver.py:58-66`).
   - Corolla 150 определяется как `"C150"` вместо `"E150"` (`price:src/normalizers/vehicle_resolver.py:439` vs `price:src/collectors/fixture_collector.py:342`).
   - `_detect_side` (`price:src/normalizers/part_resolver.py:73`) интерпретирует единицу объёма `"л"` (например, `"2.0 л"`) как `LEFT` и возвращает `"CENTER"` как `side` вместо `position`, а `_detect_position` возвращает `"UPPER"`/`"LOWER"`, которых нет в `NormalizedAttributes.position` контракта.
   - Отсутствуют Opel-коды, проверка рестайлинга, чтение `PartCompatibilityRule`, каталог OEM-применяемости, `EXACT`-статус в `CompatibilityEngine`; `decide_parser_candidate` (`price:src/quality/parser_gate.py:44-48`) ставит `VERIFIED_MATCH`, `relevance_score=100`, `segment="UNKNOWN"`, и для всех отказов пишет один код `NEEDS_REVIEW_LOW_SCORE`.
3. **Пробелы фильтрации свежести, IQR и дедупликации**:
   - 90-дневный фильтр свежести (`price:src/api/analysis.py:90`) не применяется к `real_data` (CSV) и `internal` наблюдениям.
   - `iqr.py:78-85` при 100% выбросов возвращает исходный `ext_median` при пустом `clean_prices`, и `calculator.py:180` (`if external_median and internal_median > 0`) при наличии внутренних продаж смешивает этот `ext_median` в базовую цену, не проверяя `n_external > 0`.
   - `DeduplicationEngine` (`price:src/quality/deduplication.py:28-85`) не канонизирует URL, не может кластеризовать дубли парсера с разных площадок (`description`/`seller_phone` не передаются в `parser_contract.py`, а `content_hash` Worker включает `url`), и не сохраняет `duplicate_group_id`/причины.
   - `_NON_SALE` (`price:src/normalizers/part_resolver.py:106-109`) не покрывает аренду, доставку, целый автомобиль, условную цену и новые аналоги; `csv_importer.py` вообще не вызывает `is_non_sale_offer`/`is_bundle`.
4. **Отсутствие persistence расчётов, старта БД, аутентификации и контракта `/health`**:
   - `analysis.py` не сохраняет `PriceAnalysis`, `PriceRecommendation`, `AgentRun`, `DataQualityReview` и не возвращает `calculation_id`.
   - В `price:src/api/main.py` нет аутентификации/авторизации и нет вызова `init_db()` при старте; `/api/v1/health` не соответствует схеме `Health` v1.0.0; UI в `main.py:256` отображает `confidence_score === 0` как `'—'`, а `<script src="[URL OMITTED]">` (`main.py:92`) зависит от внешнего CDN.
   - В `price:src/core/dates.py:11-12` наивные `datetime` молча принимаются за `UTC`, хотя в `config.py:33` зона указана `Asia/Almaty`.

---

### 3. Parser PR #3 (`parser` SHA `17c51a476c4752487919c2f631681ed44627c544`)

**Подтверждённые статические критерии (`PASS` в узких границах):**
- **Fail-closed owner-only gate (`parser:cloudflare_worker/src/index.mjs:242-248`)**: Worker проверяет наличие `ctx.access`, `env.OWNER_EMAIL`, результат `ctx.access.getIdentity()` и точное (без учёта регистра) совпадение email, возвращая 401/403 при любом нарушении. **PASS** (статически; есть оговорка по совместимости `ctx.access` в runtime — см. ниже).
- **Fail-closed source permission (`parser:cloudflare_worker/src/index.mjs:38-44,263`)**: Без `env.KOLESA_WRITTEN_PERMISSION === 'true'` `/ready` возвращает `503 not_ready` (`SOURCE_DISABLED_BY_POLICY`), а `POST /api/v1/search` возвращает `403` **до** вызова Durable Object и **до** любых исходящих запросов к Kolesa. **PASS** (статически).
- **Строгая валидация контракта v1.0.0 (`parser:cloudflare_worker/src/index.mjs:21-37,255-260`)**: Обязательный заголовок `accept-contract-version: 1.0.0` (406), отклонение лишних полей запроса и фильтров, отклонение ненулевых структурированных фильтров (422), изоляция `LIVE`/`kolesa_kz`, `max_pages=1`, `max_listings<=20`, проверка совпадения `idempotency-key` в заголовке и теле. **PASS** (статически).
- **Идемпотентность, rate limit, `Retry-After`, защита потока и challenge fail-closed (`parser:cloudflare_worker/src/index.mjs:10,59-68,125-157,178-236`)**: Глобальный интервал 5 с и `Retry-After` в транзакции Durable Object, стриминговый лимит `2MB` (`MAX_HTML_BYTES`), привязка `AbortSignal.timeout` к чтению тела, `redirect: 'manual'` (3xx → `SOURCE_BLOCKED`), остановка на `401/403/429` и маркерах CAPTCHA без обхода. **PASS** (статически).
- **`python_client` защитные проверки (`parser:python_client/cli.py:22-24`; `parser:python_client/kolesa_client.py:77-138,185,229-277`)**: Обязательный флаг `--authorized`, whitelist HTTPS-хостов `kolesa.kz`/`www.kolesa.kz`, `trust_env=False`, `follow_redirects=False` с перепроверкой URL на каждом редиректе, `FileRateLimiter` на `flock`, удаление `tel:`/`mailto:` и редакция телефонов/email. **PASS** (статически).

**Выявленные дефекты и пробелы (`FAIL` / `BLOCKED`):**
1. **`ctx.access.getIdentity()` и отсутствие конфигурации деплоя (`BLOCKED`)**: Стандартный runtime Cloudflare Workers передаёт идентификатор Cloudflare Access через заголовки (`Cf-Access-Jwt-Assertion` и др.), а не через `ctx.access.getIdentity()` (`parser:cloudflare_worker/src/index.mjs:242-245`). Без `wrangler.toml`/`wrangler.jsonc` и реальной среды невозможно подтвердить, существует ли внешний wrapper, заполняющий `ctx.access`, или Worker в production будет всегда возвращать `401 ACCESS_REQUIRED`.
2. **Контрактная проба заглушает Durable Object (`FAIL` тестового покрытия)**: В `parser:tests/contract/worker_contract_probe.mjs:6` объект `JOBS` подменён заглушкой с захардкоженными объектами `accepted`, `job`, `result`. Реальный вывод `GlobalKolesaJobs` в тестах репозитория `parser` не валидируется против `shrot47-contract-v1.schema.json`.
3. **Заглушки `HTMLRewriter` и непроверенные селекторы (`BLOCKED`)**: `cloudflare_worker/test/review.test.mjs:16-34` эмулирует `HTMLRewriter` самописным классом; селекторы `.a-card`, `.a-card__title`, `.a-card__price`, `.a-card__city` не проверены на живом/разрешённом HTML Kolesa.kz (`docs/OWNER_WORKER_RUNBOOK.md:31`).
4. **Мелкие дефекты Worker (`FAIL`)**:
   - `redact()` (`index.mjs:51`) маскирует телефоны, но не email-адреса (в отличие от `kolesa_client.py:275` и `parser_contract.py:23`).
   - `validateListingURL` (`index.mjs:47`) отклоняет `/zapchasti/`, но не `/zapchasti` без завершающего слэша.
   - `extractListings` (`index.mjs:105-106`) дедуплицирует по `(id, title, price, city)`, позволяя двум карточкам с одинаковым `source_listing_id` и разной ценой/заголовком попасть в один ответ.
   - В Durable Object `job:` и просроченные `idem:` записи не очищаются (`OWNER_WORKER_RUNBOOK.md:33`).
5. **Расхождение документации и тестов (`FAIL`)**: `parser:docs/OWNER_WORKER_RUNBOOK.md:11` описывает алиас `GET /api/v1/results/:id`, тогда как `index.mjs:266` и `tests/owner-worker.test.mjs:78-82` намеренно возвращают для него `404`.
6. **Разрыв `python_client` (`FAIL` / `BLOCKED`)**: `python_client` производит `kolesa.raw-cards.v1` без адаптера к `SearchResult v1.0.0`, не проверяет переменную `KOLESA_WRITTEN_PERMISSION` (только CLI-флаг `--authorized`), и зависит от `fcntl` (несовместим с Windows).

---

### 4. Проверка Parser Issue #5 (`kostya120/shrot47-kolesa-parser #5`)

- **Сверка контракта (пункт 1):** Каноническая схема v1.0.0 (`contracts/v1/shrot47-contract-v1.schema.json` и `contracts/shrot47-contract-v1.schema.json`) статически идентична в обоих репозиториях. Однако Parser PR #4, Price Agent PR #3 и хэш в `price:contracts/UPSTREAM.json` (`[REDACTED]`) в данном пакете недоступны — **BLOCKED** по полному подтверждению.
- **Deployed Worker vs коммит и owner-only авторизация в среде (пункт 2):** **BLOCKED** — отсутствуют исходники deployed Worker, `wrangler.toml`, настройки Cloudflare Access; проверка среды запрещена рамками статического аудита.
- **Импорт фикстур, реальных разрешённых наблюдений, дедупликация и история (пункт 3):** Импорт JSON-результатов Worker и история снимков в SQLite реализованы и покрыты офлайн-тестами (`price:tests/test_parser_snapshot_import.py`, `price:tests/test_pa03_pa04_e2e.py`), но **FAIL** в части интеграции: Price Agent не имеет HTTP-клиента к Worker (вместо него `live_search.py` ходит на Kolesa.kz напрямую), а реальные разрешённые наблюдения не проверялись (**BLOCKED**).
- **Ограниченный по частоте сбор и контроль ошибок (пункт 4):** Cron/планировщик отсутствует (`issues.txt` Parser #5:170; P1.1 не реализован) — **FAIL / BLOCKED**.

---

## Замечания с приоритетом и безопасные рекомендации по устранению

### P0 — Критические (блокируют интеграцию и выпуск)
1. **Удалить или полностью изолировать прямой скрапинг в `price:src/collectors/live_search.py` и заменить его клиентом к авторизованному Parser Worker:**
   - *Проблема:* `live_search.py` обходит `KOLESA_WRITTEN_PERMISSION`, rate limiter, `redirect: 'manual'`, защиту от CAPTCHA и размерный лимит, использует браузерный `User-Agent`, отбрасывает нечисловые цены и привязан к глобальному `engine` в `analysis.py:117`.
   - *Рекомендация:* Направлять LIVE-поиск исключительно через `shrot47-kolesa-parser` Worker по контракту `POST /api/v1/search` с передачей Access-учётных данных из runtime secret store, обработкой `403 SOURCE_DISABLED_BY_POLICY` / `429` / `SOURCE_BLOCKED` / `PARSER_STRUCTURE_CHANGED`, и передавать `session.get_bind()` или явный engine в `import_result`.
2. **Устранить расхождения API/Health контрактов и реализовать P0.6 (`calculation_id`, persistence, `replay`):**
   - *Проблема:* `/api/v1/price/analyze` и `/api/v1/health` не соответствуют `DATA_AND_API.md:16` и `Health` v1.0.0; `PriceAnalysis`/`PriceRecommendation`/`AgentRun` не заполняются; невозможно воспроизвести расчёт.
   - *Рекомендация:* Оформить ADR по обратной совместимости `/api/v1/price/analyze`, привести `/api/v1/health` к `Health` v1.0.0, сохранять полную карточку расчёта (`calculation_id`, все `snapshot_id`, `ListingDecision` с причинами включения/исключения, версии правил/алгоритма) и добавить детерминированный `replay` тест.
3. **Устранить дефекты идентификации, применяемости и свежести (P0.1, P0.2, P0.5):**
   - *Проблема:* Опечатка `"хundai"`, подстрочный поиск моделей `"3"/"6"/"GL"/"ML"`, `"л"`→`LEFT`, отсутствие Opel-кодов и рестайлинга, игнорирование OEM в `CompatibilityEngine`, пропуск 90-дневного фильтра свежести для CSV/внутренней истории, использование `ext_median` в `calculator.py:180` при `clean_external_prices == []`.
   - *Рекомендация:* Ввести границы слов и контекстные правила при поиске моделей и сторон (`л` только с направлением, не после объёма двигателя); исправить `"хundai"` → `"хендай"/"хундай"/"хюндай"` и Corolla `"E150"`; подключить `PartCompatibilityRule`/версионированный каталог OEM с ограничениями и рестайлингом; распространить контроль свежести на все внешние источники (с версионированными порогами); в `calculator.py` обнулять влияние `ext_median` при `n_external == 0`.
4. **Реализовать независимые рынки КЗ/KZT и РФ/RUB (P0.4) или явно зафиксировать поэтапный релиз через ADR:**
   - *Проблема:* Текущий код полностью KZT-only.
   - *Рекомендация:* Либо реализовать изоляцию рынков KZT/RUB и отдельный FX-контур до закрытия P0.4, либо документально зафиксировать через ADR выделение P0.4/РФ в отдельный этап, не закрывая Issue #8.
5. **Верифицировать `ctx.access.getIdentity()` и `GlobalKolesaJobs` в Parser Worker:**
   - *Проблема:* В стандартном Cloudflare Worker `ctx.access` отсутствует, а `worker_contract_probe.mjs` заглушает DO.
   - *Рекомендация:* Проверить реальную валидацию Cloudflare Access JWT/заголовков (или задокументировать внешний middleware, поставляющий `ctx.access`), убрать заглушку DO из `worker_contract_probe.mjs` и валидировать реальный вывод `GlobalKolesaJobs` по JSON-схеме v1.0.0.

### P1 — Высокие
6. **Закрыть пробелы очистки и дедупликации (P0.3):** Расширить `_NON_SALE` (аренда, доставка, целый авто, условная цена, скупка), прогонять CSV-импорт через фильтр мусора, не включать `url` в `content_hash` для межплощадочной кластеризации (или строить отдельный нормализованный ключ контента/объявления), добавить `unique(snapshot_id)` согласно `DATA_AND_API.md:20` и сохранять `duplicate_group_id`/причины.
7. **Добавить аутентификацию на Price Agent API и `init_db()` при старте:** Защитить FastAPI-эндпоинты (иначе открытый API противоречит `MASTER_SPEC.md:28`), подключить `init_db()` в FastAPI lifespan и убрать зависимость UI от внешнего CDN.
8. **Исправить расхождения и мелкие баги Parser Worker:** Выровнять `OWNER_WORKER_RUNBOOK.md:11` и тесты по `/api/v1/results/:id`, добавить маскирование email в `index.mjs:51`, добавить `/zapchasti` в `validateListingURL`, дедуплицировать в `extractListings` по `source_listing_id` и добавить TTL/очистку старых записей DO.
9. **Реализовать P1.1, P1.2, P1.3** (или не принимать к релизу до их реализации и приёмки).

### P2 — Средние / Низкие
10. **Исправить документацию и гигиену времени:** Поправить ссылку в `MASTER_SPEC.md:6` на `RELEASE_RUNBOOK.md:2`; заменить `datetime.utcnow()` в ORM-моделях на timezone-aware UTC; в UI (`main.py:256`) обрабатывать `confidence_score === 0` через `!== null && !== undefined`; исправить в `src/api/analysis.py:90-143` отображение причин в `ListingDecision` вместо универсального `NEEDS_REVIEW_LOW_SCORE`; реализовать P2.1.

---

## Непроверенные элементы (пробелы статического пакета — `BLOCKED`)

В силу границ статического пакета и запрета на выполнение не проверены следующие критические элементы:
1. Фактическое выполнение `pytest`, `node --test`, `hatchling` сборки wheel и контрактных тестов на указанных SHA.
2. Содержимое скрытых/отсутствующих файлов: `price:contracts/UPSTREAM.json` (`sha256` отредактирован `[REDACTED]`), `price:data/real_market_data.csv`, `price:tests/fixtures/kazakhstan_market_fixtures.json`, `price:tests/fixtures/parser_worker/index.mjs` и `UPSTREAM.json`, `parser:python_client/fixtures/search_sample.html`.
3. Исходные документы, упомянутые в `MASTER_SPEC.md:6` (`ARCHITECTURE`, `DATA_MODEL`, `PRICE_LOGIC`, `MATCHING_AND_SLANG`, `CONFIDENCE_AND_QA`, `DATA_SOURCES`, `AUDIT_FIXES`).
4. Конфигурация деплоя и CI парсера (`wrangler.toml`/`wrangler.jsonc`, `.github/workflows/*` в `parser`, биндинги Cloudflare Access и Durable Objects, соответствие deployed Worker текущему коммиту `17c51a4...`).
5. Реальная вёрстка Kolesa.kz (селекторы `.a-card`, `.a-card__title`, `.a-card__price`, `.a-card__city`) и наличие документированного письменного разрешения источника (`KOLESA_WRITTEN_PERMISSION`).

---

## Итоговый verdict и что проверить перед выпуском

**Итоговый verdict:** **FAIL / NO-GO — выпуск не разрешён.**  
Из 10 требований спецификации (P0.1–P2.1) ни одно не может быть принято на текущих SHA: P0.4, P1.1, P1.2, P1.3, P2.1 не реализованы; P0.1, P0.2, P0.3, P0.5, P0.6 содержат существенные дефекты бизнес-логики, целостности данных и расхождения с контрактом/ТЗ; интеграция Parser #5 имеет критический риск обхода в `live_search.py` и неподтверждённый runtime-механизм `ctx.access`.

**Обязательный перечень проверок до повторной попытки выпуска:**
1. Устранить замечания P0 (включая замену `live_search.py` на клиент к Worker, исправление `VehicleResolver`/`PartResolver`/`CompatibilityEngine`/свежести/IQR, реализацию P0.6 и согласование API/схем через ADR).
2. Получить недостающие артефакты (`wrangler.toml`, CI-конфигурацию `parser`, `UPSTREAM.json` checksum, базовые документы `ARCHITECTURE` и др.) и проверить совместимость `ctx.access` в реальном Cloudflare-окружении.
3. Провести независимую QA в изолированном окружении на новых точных SHA с фиксацией команд, логов и артефактов: полный `pytest -q`, Node 22 UI regression, `node --test` (без заглушки `GlobalKolesaJobs`), проверка backup/restore SQLite и миграций на копии продовой БД.
4. Провести owner-only E2E на разрешённом контуре (при `KOLESA_WRITTEN_PERMISSION=false` подтвердить `403`, затем на разрешённом источнике / фикстурах пройти весь путь от запроса до `calculation_id` и `replay`), проверить kill switch и rollback, и убедиться, что клиентский WhatsApp/outbound по-прежнему отключён.
