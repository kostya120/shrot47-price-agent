# Data Model — Price Agent for «Шрот 47»

## Database Schema Overview

The database uses a normalized schema with 20 tables, separating raw data sources from cleaned, verified observations and calculations.

**Default database**: SQLite (`sqlite+aiosqlite:///./shrot47.db`)
**Production database**: PostgreSQL/Supabase (compatible via SQLAlchemy connection string)

## Entity Definitions

### 1. vehicles (Справочник автомобилей)

Canonical reference table for all vehicle makes, models, and variants.

| Column | Type | Description |
|--------|------|-------------|
| vehicle_id | INTEGER PK | Auto-increment |
| make | VARCHAR(50) | Make: Volkswagen, Toyota, Mercedes, etc. |
| model | VARCHAR(50) | Model: Passat, Camry, E-Class, etc. |
| generation | VARCHAR(50) | Generation: B5, B4, XV40, W210, etc. |
| body_type | VARCHAR(30) | Sedan, Wagon, Hatchback, SUV, etc. |
| year_from | INTEGER | First production year |
| year_to | INTEGER | Last production year (NULL if still in production) |
| engine_family | VARCHAR(50) | Engine family: AEB, ADR, 1MZ-FE, M52, etc. |
| engine_code | VARCHAR(20) | Specific engine code (if known) |
| fuel_type | VARCHAR(20) | Petrol, Diesel, Hybrid, Electric |
| transmission_type | VARCHAR(20) | Manual, Automatic, CVT, DSG |
| created_at | TIMESTAMP | Record creation timestamp |
| updated_at | TIMESTAMP | Last update timestamp |

**Indexes**: `(make, model, generation)`, `(engine_code)`

---

### 2. parts (Справочник запчастей)

Canonical reference table for all parts and components.

| Column | Type | Description |
|--------|------|-------------|
| part_id | INTEGER PK | Auto-increment |
| category | VARCHAR(50) | Category: Engine, Transmission, Electrical, Suspension, etc. |
| canonical_name | VARCHAR(200) | Standard Russian name: "Насос гидроусилителя руля" |
| oem_number | VARCHAR(50) | OEM part number (if applicable) |
| side | VARCHAR(20) | Left, Right, Center, None |
| position | VARCHAR(50) | Front, Rear, Upper, Lower, etc. |
| variant_code | VARCHAR(50) | Variant/revision code (e.g., "HIGH_OFFSET", "LOW_OFFSET") |
| variant_description | TEXT | Description of variant differences |
| created_at | TIMESTAMP | Record creation timestamp |
| updated_at | TIMESTAMP | Last update timestamp |

**Indexes**: `(canonical_name)`, `(oem_number)`, `(category)`

---

### 3. part_compatibility_rules (Правила совместимости)

Rules for part compatibility and known modification conflicts.

| Column | Type | Description |
|--------|------|-------------|
| rule_id | INTEGER PK | Auto-increment |
| vehicle_id | INTEGER FK | Vehicle this rule applies to |
| part_id | INTEGER FK | Part this rule applies to |
| rule_type | VARCHAR(30) | COMPATIBLE, CONFLICT, AMBIGUOUS_VARIANT |
| target_vehicle_id | INTEGER FK | Target vehicle (for cross-platform compatibility) |
| target_part_id | INTEGER FK | Target part (for variant conflicts) |
| condition_text | TEXT | Description of when rule applies |
| action_text | TEXT | What to do (e.g., "Ask customer for pulley offset") |
| created_at | TIMESTAMP | Record creation timestamp |

**Special Rule**: Passat B4 → Power Steering Pump → AMBIGUOUS_VARIANT → "Ask for pulley offset and engine code"

---

### 4. customers (Клиенты)

Customer records with hashed phone numbers for privacy.

| Column | Type | Description |
|--------|------|-------------|
| customer_id | INTEGER PK | Auto-increment |
| phone_hash | VARCHAR(64) | SHA-256 hash of phone number |
| name | VARCHAR(100) | Customer name (optional) |
| first_contact_at | TIMESTAMP | First interaction date |
| last_contact_at | TIMESTAMP | Last interaction date |
| total_requests | INTEGER | Number of requests made |
| created_at | TIMESTAMP | Record creation timestamp |

**Indexes**: `(phone_hash)`

---

### 5. conversations (Диалоги)

Chat sessions from WhatsApp/SendPulse.

| Column | Type | Description |
|--------|------|-------------|
| conversation_id | VARCHAR(100) PK | Unique conversation identifier |
| customer_id | INTEGER FK | Customer involved |
| platform | VARCHAR(20) | whatsapp, sendpulse, telegram |
| started_at | TIMESTAMP | Conversation start time |
| ended_at | TIMESTAMP | Conversation end time (NULL if ongoing) |
| message_count | INTEGER | Total messages in conversation |
| status | VARCHAR(20) | ACTIVE, CLOSED, ARCHIVED |
| created_at | TIMESTAMP | Record creation timestamp |

---

### 6. messages (Сообщения)

Individual messages within conversations.

| Column | Type | Description |
|--------|------|-------------|
| message_id | VARCHAR(100) PK | Unique message identifier |
| conversation_id | VARCHAR(100) FK | Parent conversation |
| timestamp | TIMESTAMP | Message timestamp |
| direction | VARCHAR(10) | INBOUND, OUTBOUND |
| sender | VARCHAR(50) | CUSTOMER, MANAGER, SYSTEM |
| raw_text | TEXT | Original message text |
| media_type | VARCHAR(20) | TEXT, IMAGE, AUDIO, VIDEO, DOCUMENT |
| media_ref | VARCHAR(255) | Reference to media file |
| created_at | TIMESTAMP | Record creation timestamp |

**Indexes**: `(conversation_id, timestamp)`

---

### 7. calls (Звонки)

Phone call metadata.

| Column | Type | Description |
|--------|------|-------------|
| call_id | VARCHAR(100) PK | Unique call identifier |
| customer_id | INTEGER FK | Customer involved |
| timestamp | TIMESTAMP | Call timestamp |
| direction | VARCHAR(10) | INBOUND, OUTBOUND |
| duration_sec | INTEGER | Call duration in seconds |
| audio_source | VARCHAR(255) | Path to audio file or URL |
| recording_status | VARCHAR(20) | RECORDED, FAILED, NOT_RECORDED |
| created_at | TIMESTAMP | Record creation timestamp |

**Indexes**: `(customer_id, timestamp)`

---

### 8. transcripts (Транскрипции звонков)

Call transcriptions with speaker segmentation.

| Column | Type | Description |
|--------|------|-------------|
| transcript_id | INTEGER PK | Auto-increment |
| call_id | VARCHAR(100) FK | Parent call |
| raw_transcript | TEXT | Full transcript text (NEVER DELETED) |
| segments_json | JSONB | Segments with speaker, start_time, end_time, text |
| transcription_method | VARCHAR(20) | MANUAL, WHISPER, GOOGLE, AZURE |
| confidence_score | FLOAT | Transcription accuracy (0-1) |
| created_at | TIMESTAMP | Record creation timestamp |

**Important**: `raw_transcript` is immutable and preserved for evidence tracking.

---

### 9. requests (Заявки клиентов)

Customer requests for part search/evaluation.

| Column | Type | Description |
|--------|------|-------------|
| request_id | INTEGER PK | Auto-increment |
| customer_id | INTEGER FK | Customer making request |
| conversation_id | VARCHAR(100) FK | Source conversation (if from chat) |
| call_id | VARCHAR(100) FK | Source call (if from phone) |
| request_type | VARCHAR(30) | SEARCH, EVALUATE, BUY |
| status | VARCHAR(30) | SOLD, RESERVED, AVAILABLE, NOT_AVAILABLE, PRICE_ONLY, CUSTOMER_DECLINED, NO_REPLY, UNKNOWN |
| created_at | TIMESTAMP | Request creation timestamp |
| updated_at | TIMESTAMP | Last status update |

---

### 10. request_parts (Позиции в заявке)

Individual parts within a request.

| Column | Type | Description |
|--------|------|-------------|
| request_part_id | INTEGER PK | Auto-increment |
| request_id | INTEGER FK | Parent request |
| vehicle_id | INTEGER FK | Recognized vehicle (NULL if not resolved) |
| part_id | INTEGER FK | Recognized part (NULL if not resolved) |
| quantity | INTEGER | Quantity requested |
| condition | VARCHAR(20) | GOOD, DEFECT, EXCELLENT, UNKNOWN |
| completeness | VARCHAR(20) | BARE, COMPLETE, STANDARD, UNKNOWN |
| notes | TEXT | Additional notes |
| created_at | TIMESTAMP | Record creation timestamp |

---

### 11. sales (Продажи)

Confirmed historical sales from «Шрот 47».

| Column | Type | Description |
|--------|------|-------------|
| sale_id | INTEGER PK | Auto-increment |
| request_id | INTEGER FK | Source request (if any) |
| request_part_id | INTEGER FK | Source request part |
| customer_id | INTEGER FK | Customer |
| vehicle_id | INTEGER FK | Vehicle |
| part_id | INTEGER FK | Part |
| final_price_kzt | INTEGER | Final sale price in KZT |
| sale_date | DATE | Date of sale |
| payment_method | VARCHAR(20) | CASH, CARD, TRANSFER |
| created_at | TIMESTAMP | Record creation timestamp |

**Indexes**: `(sale_date)`, `(vehicle_id, part_id)`

---

### 12. sources (Источники данных)

Registry of data sources.

| Column | Type | Description |
|--------|------|-------------|
| source_id | INTEGER PK | Auto-increment |
| source_name | VARCHAR(50) | Kolesa.kz, OLX.kz, WhatsApp, Internal CRM |
| base_url | VARCHAR(255) | Base URL (for external sources) |
| search_method | VARCHAR(30) | SCRAPE, API, MANUAL_IMPORT |
| rate_limit_per_hour | INTEGER | Request rate limit |
| reliability_score | FLOAT | Source reliability (0-1) |
| status | VARCHAR(20) | ACTIVE, DISABLED, RATE_LIMITED |
| created_at | TIMESTAMP | Record creation timestamp |

---

### 13. search_queries (Лог поисковых запросов)

Search query log for external sources.

| Column | Type | Description |
|--------|------|-------------|
| query_id | INTEGER PK | Auto-increment |
| source_id | INTEGER FK | Source used |
| query_text | TEXT | Search query |
| timestamp | TIMESTAMP | Query timestamp |
| results_count | INTEGER | Number of results returned |
| status | VARCHAR(20) | SUCCESS, TIMEOUT, ERROR, BLOCKED |
| error_message | TEXT | Error details (if any) |
| created_at | TIMESTAMP | Record creation timestamp |

**Indexes**: `(source_id, timestamp)`

---

### 14. listings (Внешние объявления)

Deduplicated external market listings.

| Column | Type | Description |
|--------|------|-------------|
| listing_id | INTEGER PK | Auto-increment |
| source_id | INTEGER FK | Source platform |
| platform_listing_id | VARCHAR(100) | ID on the platform |
| url | VARCHAR(500) | Full listing URL |
| title | VARCHAR(500) | Listing title |
| seller_phone_hash | VARCHAR(64) | Hashed seller phone |
| description_hash | VARCHAR(64) | Hash of description (for deduplication) |
| vehicle_id | INTEGER FK | Recognized vehicle (NULL if not resolved) |
| part_id | INTEGER FK | Recognized part (NULL if not resolved) |
| first_seen_at | TIMESTAMP | First discovery timestamp |
| last_seen_at | TIMESTAMP | Last seen timestamp |
| is_active | BOOLEAN | Currently active |
| created_at | TIMESTAMP | Record creation timestamp |

**Indexes**: `(url)`, `(platform_listing_id, source_id)`, `(seller_phone_hash)`, `(description_hash)`

---

### 15. listing_snapshots (Исторические слепки цен)

Price snapshots for each listing over time.

| Column | Type | Description |
|--------|------|-------------|
| snapshot_id | INTEGER PK | Auto-increment |
| listing_id | INTEGER FK | Parent listing |
| raw_price | INTEGER | Original price |
| currency | VARCHAR(10) | KZT, USD, EUR, RUB |
| price_kzt | INTEGER | Converted to KZT |
| title | VARCHAR(500) | Title at snapshot time |
| seller_city | VARCHAR(100) | Seller location |
| captured_at | TIMESTAMP | Snapshot timestamp |
| created_at | TIMESTAMP | Record creation timestamp |

**Indexes**: `(listing_id, captured_at)`

---

### 16. price_observations (Центральная таблица ценовых наблюдений)

**Core table** for all price observations from all sources.

| Column | Type | Description |
|--------|------|-------------|
| observation_id | INTEGER PK | Auto-increment |
| observation_type | VARCHAR(30) | MARKET_LISTING, ASKING_PRICE, OFFERED_PRICE, NEGOTIATED_PRICE, FINAL_SALE_PRICE |
| source_type | VARCHAR(30) | EXTERNAL, INTERNAL_WHATSAPP, INTERNAL_CALL, INTERNAL_CRM |
| vehicle_id | INTEGER FK | Vehicle (nullable for unresolved) |
| part_id | INTEGER FK | Part (nullable for unresolved) |
| compatibility_level | VARCHAR(20) | EXACT, HIGH, MEDIUM, LOW, REJECT |
| compatibility_score | FLOAT | Numeric compatibility (0-1) |
| price_kzt | INTEGER | Price in KZT |
| condition | VARCHAR(20) | GOOD, DEFECT, EXCELLENT, UNKNOWN |
| completeness | VARCHAR(20) | BARE, COMPLETE, STANDARD, UNKNOWN |
| location | VARCHAR(100) | Location (for external) |
| observed_at | TIMESTAMP | When price was observed |
| evidence_json | JSONB | **Mandatory** evidence with source references |
| verification_status | VARCHAR(20) | VERIFIED, PROBABLE, QUARANTINE, REJECTED |
| created_at | TIMESTAMP | Record creation timestamp |

**Evidence JSON structure**:
```json
{
  "source": "whatsapp_sendpulse" | "kolesa_kz" | "internal_crm",
  "conversation_id": "conv_8841",           // for WhatsApp
  "message_ids": ["msg_1", "msg_2"],       // for WhatsApp
  "call_id": "call_123",                   // for calls
  "transcript_id": 42,                     // for calls
  "listing_snapshot_id": 567,              // for external
  "evidence_quotes": ["quoted text 1", "quoted text 2"],
  "url": "https://kolesa.kz/a/123456",     // for external
  "timestamp": "2026-09-15T14:22:10+05:00"
}
```

**Indexes**: `(vehicle_id, part_id)`, `(verification_status)`, `(observed_at)`, `(compatibility_level)`

---

### 17. price_analyses (Результаты статистического расчета)

Statistical analysis results for market and internal data.

| Column | Type | Description |
|--------|------|-------------|
| analysis_id | INTEGER PK | Auto-increment |
| vehicle_id | INTEGER FK | Vehicle |
| part_id | INTEGER FK | Part |
| analysis_timestamp | TIMESTAMP | When analysis was run |
| external_count | INTEGER | Number of external observations |
| external_outliers_removed | INTEGER | Number of outliers filtered |
| external_min_kzt | INTEGER | Minimum external price |
| external_q1_kzt | INTEGER | 25th percentile |
| external_median_kzt | INTEGER | Median |
| external_q3_kzt | INTEGER | 75th percentile |
| external_max_kzt | INTEGER | Maximum |
| external_iqr_kzt | INTEGER | Interquartile range |
| internal_verified_count | INTEGER | Number of internal verified observations |
| internal_weighted_median_kzt | INTEGER | Time-decay weighted median |
| internal_last_sale_kzt | INTEGER | Most recent sale price |
| created_at | TIMESTAMP | Record creation timestamp |

**Indexes**: `(vehicle_id, part_id, analysis_timestamp)`

---

### 18. price_recommendations (Финальные рекомендации)

Final price recommendations with confidence.

| Column | Type | Description |
|--------|------|-------------|
| recommendation_id | INTEGER PK | Auto-increment |
| analysis_id | INTEGER FK | Parent analysis |
| request_part_id | INTEGER FK | Source request part (if applicable) |
| quick_sale_price_kzt | INTEGER | Quick sale price |
| recommended_price_kzt | INTEGER | Recommended price |
| upper_market_price_kzt | INTEGER | Upper market price |
| confidence_score | INTEGER | Confidence (0-100) |
| confidence_level | VARCHAR(20) | HIGH, MEDIUM, LOW |
| reasoning_factors | JSONB | Array of factor explanations |
| clarifying_questions | JSONB | Questions for ambiguous parts |
| variant_splits | JSONB | Separate price corridors for variants |
| status | VARCHAR(30) | OK, AMBIGUOUS_PART_VARIANT, INSUFFICIENT_DATA |
| created_at | TIMESTAMP | Record creation timestamp |

**Indexes**: `(request_part_id)`, `(confidence_level)`

---

### 19. data_quality_reviews (Журнал проверок качества)

Log of quality gate decisions.

| Column | Type | Description |
|--------|------|-------------|
| review_id | INTEGER PK | Auto-increment |
| observation_id | INTEGER FK | Reviewed observation |
| review_timestamp | TIMESTAMP | When review occurred |
| previous_status | VARCHAR(20) | Status before review |
| new_status | VARCHAR(20) | Status after review |
| reason_code | VARCHAR(50) | MISSING_VEHICLE, MISSING_PART, ZERO_PRICE, NO_EVIDENCE, CONTRADICTION, OUTLIER, DUPLICATE |
| reason_detail | TEXT | Detailed explanation |
| reviewed_by | VARCHAR(50) | SYSTEM, MANUAL |
| created_at | TIMESTAMP | Record creation timestamp |

**Indexes**: `(observation_id)`, `(reason_code)`

---

### 20. agent_runs (Аудит запусков) & errors (Ошибки)

Audit trail for pipeline runs and errors.

**agent_runs**:
| Column | Type | Description |
|--------|------|-------------|
| run_id | INTEGER PK | Auto-increment |
| run_type | VARCHAR(30) | PRICE_ANALYSIS, DATA_IMPORT, SCRAPE |
| started_at | TIMESTAMP | Start time |
| completed_at | TIMESTAMP | End time |
| status | VARCHAR(20) | SUCCESS, FAILED, PARTIAL |
| records_processed | INTEGER | Number of records |
| duration_ms | INTEGER | Duration in milliseconds |
| created_at | TIMESTAMP | Record creation timestamp |

**errors**:
| Column | Type | Description |
|--------|------|-------------|
| error_id | INTEGER PK | Auto-increment |
| run_id | INTEGER FK | Associated run (nullable) |
| error_type | VARCHAR(50) | DATABASE_ERROR, API_ERROR, VALIDATION_ERROR |
| error_message | TEXT | Error message |
| stack_trace | TEXT | Full stack trace |
| occurred_at | TIMESTAMP | When error occurred |
| created_at | TIMESTAMP | Record creation timestamp |

**Indexes**: `(run_id)`, `(error_type)`, `(occurred_at)`

---

## Key Relationships

```
customers (1) ----< (N) conversations
conversations (1) ----< (N) messages
customers (1) ----< (N) calls
calls (1) ----< (1) transcripts
customers (1) ----< (N) requests
requests (1) ----< (N) request_parts
customers (1) ----< (N) sales
request_parts (1) ----< (1) sales
vehicles (1) ----< (N) request_parts
parts (1) ----< (N) request_parts
listings (1) ----< (N) listing_snapshots
listing_snapshots (1) ----< (1) price_observations
messages (1) ----< (1) price_observations
transcripts (1) ----< (1) price_observations
sales (1) ----< (1) price_observations
vehicles (1) ----< (N) price_observations
parts (1) ----< (N) price_observations
price_observations (1) ----< (1) data_quality_reviews
price_analyses (1) ----< (1) price_recommendations
price_observations (1) ----< (N) price_analyses
agent_runs (1) ----< (N) errors
```

---

## Status Enums

### verification_status
- **VERIFIED**: Passed all quality checks, used in calculations
- **PROBABLE**: Likely valid but missing some minor evidence
- **QUARANTINE**: Suspicious, requires manual review
- **REJECTED**: Invalid, excluded from calculations

### compatibility_level
- **EXACT** (1.0): Full match
- **HIGH** (0.85): Strong match
- **MEDIUM** (0.5): Platform/shared match
- **LOW** (0.2): Weak match
- **REJECT** (0.0): Incompatible

### observation_type
- **MARKET_LISTING**: External market listing
- **ASKING_PRICE**: Manager's asking price (not confirmed)
- **OFFERED_PRICE**: Customer's offer
- **NEGOTIATED_PRICE**: Agreed but not yet paid
- **FINAL_SALE_PRICE**: Confirmed sale

### confidence_level
- **HIGH**: Score ≥ 75
- **MEDIUM**: 45 ≤ Score < 75
- **LOW**: Score < 45
