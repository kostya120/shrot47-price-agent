# Контракты данных и интеграция
Нормативное дополнение к MASTER_SPEC.md. Имена новых полей ниже — логическая модель; согласовать с текущими ORM и контрактом до миграции.
## Поток
Запрос → нормализация → проверка обязательных атрибутов → разрешённый Parser/импорт → schema validation → карантин/совместимость → сегментация → дедупликация → статистика → evidence → ответ API/UI. Сбой на любом критическом шаге блокирует подтверждённую рекомендацию.
## Сущности
PartIdentity: id, raw_query, canonical_part, OEM, revision, vehicle attributes, side, position, condition, completeness, field provenance, ambiguity reasons.
CompatibilityEvidence: id, part identity, target vehicle, source, version, effective date, constraints, verdict, citation.
Observation: source, source_listing_id, canonical_url, snapshot_id, job_id, content_hash, observed_at, currency, amount, market, segment, evidence, synthetic flag.
ListingDecision: observation id, verdict, reason codes, cluster id, rule version. Сохранить каноническую схему Parser v1.0.0.
Calculation: id, identity, market, input snapshot ids, algorithm/rules versions, status, quantiles, weights, confidence, timestamps, evidence hash.
RefreshRun: run_id, idempotency key, status, checkpoint, attempts, source statuses, started/finished, error code.
DemandEvent/Sale: event id, pseudonymous request id, SKU, event type, occurred_at, amount/currency, return linkage.
InventorySnapshot: SKU, timestamp, available quantity, received/sold/returned/written-off units, source.
DonorScenario: donor id, scenario, cost categories, part candidates, mutually exclusive groups, sale probabilities, time buckets, projected cash flow.
## API
Сохранить POST /api/v1/price/analyze и GET /api/v1/health. Добавления обратносуместимы либо новый versioned endpoint. Запрос анализируется независимо по рынкам; ответ содержит calculation_id, status, market results, confidence, data_as_of, evidence references, clarification questions. Предлагаемые статусы: OK, NEEDS_CLARIFICATION, INSUFFICIENT_DATA, PARTIAL, SOURCE_UNAVAILABLE; сопоставить с текущими enum, не ломать клиентов. Неподтверждённый результат не содержит confirmed_price. Ошибки HTTP и доменные статусы различать; не раскрывать stack traces. Для повторов — идемпотентность и конфликт payload.
## Parser
Существующий SearchRequest/SearchResult/ListingDecision v1.0.0 — источник истины; проверять schema hash и upstream revision. LIVE Kolesa только при документированном разрешении источника; не включать KOLESA_WRITTEN_PERMISSION по одному разрешению владельца. Owner Access, Durable Object, rate limits, запрет обхода CAPTCHA. РФ/другие источники потребуют согласованной новой версии контракта или адаптера, не подменять enum.
## Миграции
Инвентаризация таблиц и индексов, backup, additive migration, backfill с проверкой количества и хэшей, тест на копии, переключение только после приёмки. Unique(source, listing_id) для логической карточки, unique(snapshot_id) для снимка, unique(event_id) для событий; проверить совместимость с существующими ключами. Не удалять историю. Rollback приложения должен читать прежнюю схему либо иметь проверенный обратный путь.
