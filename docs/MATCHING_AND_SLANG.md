# Matching and Slang — Price Agent for «Шрот 47»

## Overview

The normalization system uses deterministic matching algorithms to convert free-form Russian queries (including slang) into canonical vehicle and part identifiers. The system works entirely with regex, dictionaries, and fuzzy matching — no LLM required.

## Vehicle Resolution (VehicleResolver)

### Matching Strategy

1. **Exact match** on make + model + generation
2. **Fuzzy match** using `rapidfuzz` for typos and variations
3. **Engine code extraction** from text (e.g., "AEB", "ADR", "1MZ-FE")
4. **Year range validation** based on generation production years

### Supported Makes (Non-exhaustive)

- Volkswagen: Passat, Golf, Jetta, Polo, Tiguan, Touareg
- Audi: A4, A6, A8, Q3, Q5, Q7
- Toyota: Camry, Corolla, RAV4, Land Cruiser, Hilux
- Mercedes: A-Class, C-Class, E-Class, S-Class, G-Class
- BMW: 3-Series, 5-Series, 7-Series, X3, X5
- Subaru: Forester, Impreza, Legacy, Outback
- Hyundai: Solaris, Sonata, Tucson, Santa Fe
- Kia: Rio, Cerato, Sportage, Sorento
- Chevrolet: Aveo, Lacetti, Captiva, Tahoe
- Renault: Logan, Duster, Megane, Koleos
- Nissan: Almera, Qashqai, X-Trail, Patrol
- Mazda: 3, 6, CX-5, CX-9
- Ford: Focus, Mondeo, Explorer, Transit
- Honda: Civic, Accord, CR-V, Pilot
- Peugeot: 206, 308, 408, 3008
- Citroën: C4, C5, Berlingo
- Opel: Astra, Corsa, Insignia
- Skoda: Octavia, Fabia, Superb, Yeti
- And others common in Kazakhstan market

### Generation Identification

Generations are identified by:
- Model years (e.g., "Passat B5" = 1996-2005)
- Body style changes
- Platform codes

**Example mappings**:
- Volkswagen Passat:
  - B3: 1988-1993
  - B4: 1993-1997
  - B5: 1996-2005
  - B5.5: 2001-2005 (facelift)
  - B6: 2005-2010
  - B7: 2010-2014
  - B8: 2014-2017

- Toyota Camry:
  - V10: 1983-1986
  - V20: 1986-1991
  - V30: 1990-1994
  - XV10: 1991-1996
  - XV20: 1996-2001
  - XV30: 2001-2006
  - XV40: 2006-2011
  - XV50: 2011-2017
  - XV60: 2017-2021
  - XV70: 2021-present

### Engine Code Extraction

Engine codes are extracted using regex patterns:
- Volkswagen: `AEB`, `ADR`, `AQM`, `AFN`, `AHF`, etc.
- Toyota: `1ZZ-FE`, `2AZ-FE`, `1MZ-FE`, `2GR-FE`, etc.
- BMW: `M52`, `M54`, `N52`, `N54`, etc.
- Mercedes: `M111`, `M112`, `M113`, `OM611`, etc.

**Pattern examples**:
```python
r"\b(AEB|ADR|AQM|AFN|AHF|ALH|ASV|AWM|AVH)\b"  # VW
r"\b(1ZZ-FE|2AZ-FE|1MZ-FE|2GR-FE|1VD-FTV)\b"  # Toyota
r"\b(M52|M54|N52|N54|N55|B48|B58)\b"  # BMW
```

---

## Part Resolution (PartResolver)

### Slang Dictionary

The system maintains a comprehensive Russian auto slang dictionary mapping to canonical part names.

| Slang | Canonical Name |
|-------|----------------|
| гур / гидрач / насос гидрача | Насос гидроусилителя руля |
| рейка / рулевая | Рулевая рейка |
| гена / геныч | Генератор |
| коробас / коробка / КПП | Коробка переключения передач |
| телевизор / монтажная панель | Панель передняя (рамка радиатора) |
| граната наружная / внутренняя | ШРУС наружный / внутренний |
| валюметр / расходомер / ДМРВ | Датчик массового расхода воздуха |
| мотор / движок / ДВС / столб | Двигатель |
| стартер / стартерок | Стартер |
| бензонасос / топливный насос | Топливный насос |
| компрессор / кондиционер | Компрессор кондиционера |
| катушка / катушка зажигания | Катушка зажигания |
| инжектор / форсунка | Форсунка |
| тормозуха / ГТЦ | Главный тормозной цилиндр |
| суппорт / супорт | Суппорт тормозной |
| шкив | Шкив |
| патрубок / трубочка | Патрубок |
| радиатор | Радиатор (охлаждения/отопителя) |
| термостат | Термостат |
| помпа / водяной насос | Водяной насос |
| сцепление / корзина | Корзина сцепления |
| маховик / махик | Маховик |
| бабина / ресивер | Впускной коллектор |
| головка / ГБЦ | Головка блока цилиндров |
| поршень | Поршень |
| коленвал / коленчатый вал | Коленчатый вал |
| прокладка ГБЦ | Прокладка головки блока |
| амортизатор / аморт | Амортизатор |
| стойка / стойка стабилизатора | Стойка стабилизатора |
| рычаг | Рычаг подвески |
| шарнир / шарова | Шаровая опора |
| ступица / ступица подшипник | Ступица колеса |
| подшипник | Подшипник |
| фара / фонарь | Фара / Фонарь |
| зеркало / зеркало боковое | Зеркало боковое |
| бампер | Бампер |
| крыло | Крыло |
| дверь | Д дверь |
| капот | Капот |
| багажник / крышка багажника | Крышка багажника |
| дворник / щетка стеклоочистителя | Щетка стеклоочистителя |
| моторчик дворника / моторчик омывателя | Моторчик стеклоочистителя |
| электропакет / блок комфорта | Блок комфорта |
| блок управления / ЭБУ / компьютер | Электронный блок управления |
| лямбда-зонд / кислородный датчик | Лямбда-зонд |
| датчик кислорода | Лямбда-зонд |
| датчик коленвала | Датчик положения коленчатого вала |
| датчик распредвала | Датчик положения распределительного вала |
| датчик скорости | Датчик скорости |
| датчик ABS | Датчик АБС |
| механизм натяжения ремня | Натяжитель ремня |
| ролик | Ролик |
| ремень ГРМ | Ремень ГРМ |
| цепь ГРМ | Цепь ГРМ |
| масляный фильтр | Масляный фильтр |
| воздушный фильтр | Воздушный фильтр |
| топливный фильтр | Топливный фильтр |
| салонный фильтр | Салонный фильтр |

### Side and Position Detection

Parts often have side-specific variants (left/right) or position-specific variants (front/rear).

**Side keywords**:
- `левая / лев / л` → LEFT
- `правая / прав / п` → RIGHT
- `центральная / центр` → CENTER

**Position keywords**:
- `передняя / перед / спереди` → FRONT
- `задняя / зад / сзади` → REAR
- `верхняя / верх / сверху` → UPPER
- `нижняя / низ / снизу` → LOWER

**Example parsing**:
- "передняя левая фара" → `side=LEFT`, `position=FRONT`
- "правое крыло" → `side=RIGHT`, `position=None`
- "нижний рычаг" → `side=None`, `position=LOWER`

### Completeness Detection

The system detects part completeness from context.

**Completeness levels**:
- `BARE` (голый столб): Core component only, no accessories
  - Keywords: `голый`, `столб`, `без навесного`, `головка отдельно`
- `COMPLETE` (в сборе): Full assembly with all accessories
  - Keywords: `в сборе`, `с навесным`, `комплект`, `с навесными`
- `STANDARD`: Normal configuration (default)

**Examples**:
- "двигатель голый столб" → `completeness=BARE`
- "двигатель в сборе с навесным" → `completeness=COMPLETE`
- "двигатель AEB" → `completeness=STANDARD` (default)

---

## Compatibility Engine

### Compatibility Levels

The engine calculates a compatibility score between a query and an observation.

| Level | Score | Criteria |
|-------|-------|----------|
| EXACT | 1.0 | OEM match OR full attribute match (make+model+generation+engine_code+side+position+variant+completeness) |
| HIGH | 0.85 | Make+model+generation+engine_family+completeness match (no conflicting revisions) |
| MEDIUM | 0.5 | Platform-shared parts (e.g., VW Passat B5 & Audi A4 B5 with same engine code) OR same engine volume without code |
| LOW | 0.2 | Unclear completeness or adjacent generation |
| REJECT | 0.0 | Different body, wrong side, new Chinese duplicate instead of OEM B/U, incompatible revision |

### Cross-Platform Compatibility

Some parts are shared across different models on the same platform.

**Examples**:
- VW Passat B5 (AEB engine) ↔ Audi A4 B5 (AEB engine) → MEDIUM/HIGH
- Toyota Camry XV40 (2AZ-FE) ↔ Lexus ES350 (2GR-FE) → MEDIUM (related engines)
- BMW E39 (M52) ↔ BMW E46 (M52) → MEDIUM

### Conflict Detection

Certain parts have known incompatibilities that must be detected.

#### Passat B4 Power Steering Pump (Critical Rule)

**Background**: VW Passat B4 (1993-1997) has structurally incompatible power steering pumps with different pulley hub offsets. Variants include:
- High offset vs low offset
- 1.8/2.0 petrol vs 1.9 TDI
- ZF vs Kayaba manufacturers

**Rule Implementation**:
1. If query matches "Passat B4" + "насос ГУР" (or slang "гур")
2. AND query does NOT specify:
   - Engine code (e.g., "AAM", "AEH", "AAZ")
   - Pulley offset (e.g., "высокий вылет", "низкий вылет")
   - Manufacturer (e.g., "ZF", "Kayaba")
3. THEN return `status = "AMBIGUOUS_PART_VARIANT"`

**Response includes**:
```json
{
  "status": "AMBIGUOUS_PART_VARIANT",
  "clarifying_questions": [
    "Укажите код двигателя (AAM/AEH/AAZ для бензин, AHB/AHH/AHZ для TDI)",
    "Укажите вылет шкива (высокий или низкий)",
    "Известен ли производитель насоса (ZF или Kayaba)?"
  ],
  "variant_splits": [
    {
      "variant": "Passat B4 1.8/2.0 бензин, высокий вылет, ZF",
      "quick_sale_price": 25000,
      "recommended_price": 30000,
      "upper_market_price": 35000
    },
    {
      "variant": "Passat B4 1.9 TDI, низкий вылет, Kayaba",
      "quick_sale_price": 28000,
      "recommended_price": 33000,
      "upper_market_price": 38000
    }
  ]
}
```

#### Other Conflict Rules

**Engine variants without specification**:
- "мотор пассат 1.8" → Could be B3 (ADR), B4 (ADR), or B5 (AEB/AWN) → `AMBIGUOUS_PART_VARIANT`

**Generation ambiguity**:
- "двигатель Passat" without generation → Ask for B3/B4/B5/B6/etc.

**Transmission type**:
- "КПП Passat B5" without manual/auto specification → Ask for МКПП/АКПП

---

## Fuzzy Matching Algorithm

The system uses `rapidfuzz` for fuzzy matching when exact matches fail.

### Configuration
- **Cutoff score**: 85 (out of 100) for vehicle matching
- **Cutoff score**: 80 (out of 100) for part matching
- **Scorer**: `fuzz.WRatio` (weighted ratio, handles case, length, reorderings)

### Example Usage
```python
from rapidfuzz import fuzz, process

# Vehicle matching
query = "пассат б5 1.8т"
candidates = ["Volkswagen Passat B5", "Volkswagen Passat B6", "Audi A4 B5"]
match = process.extractOne(query, candidates, scorer=fuzz.WRatio, score_cutoff=85)
# Result: ("Volkswagen Passat B5", 92)

# Part matching
query = "гена"
candidates = ["Генератор", "Стартер", "Насос ГУР"]
match = process.extractOne(query, candidates, scorer=fuzz.WRatio, score_cutoff=80)
# Result: ("Генератор", 90)
```

---

## Query Parsing Pipeline

### Step 1: Tokenization
Split query into tokens, normalize case, remove punctuation.

### Step 2: Entity Extraction
Extract potential entities using regex patterns:
- Make + Model + Generation
- Part name (including slang)
- Engine code
- Side/Position keywords
- Completeness keywords

### Step 3: Vehicle Resolution
1. Try exact match on make+model+generation
2. If failed, try fuzzy match
3. Extract engine code if present
4. Validate year range if year mentioned

### Step 4: Part Resolution
1. Look up slang dictionary
2. If not found, try fuzzy match on canonical names
3. Extract side/position/completeness

### Step 5: Compatibility Check
1. Query compatibility rules database
2. Check for known conflicts (e.g., Passat B4 ГУР)
3. If conflict without specification → return AMBIGUOUS_PART_VARIANT

### Step 6: Return Normalized Query
```json
{
  "normalized_vehicle": {
    "make": "Volkswagen",
    "model": "Passat",
    "generation": "B5",
    "engine_code": "AEB",
    "year_from": 1996,
    "year_to": 2005
  },
  "normalized_part": {
    "canonical_name": "Двигатель",
    "category": "Engine",
    "completeness": "BARE",
    "side": null,
    "position": null
  },
  "compatibility_level": "EXACT",
  "clarifying_questions": null,
  "variant_splits": null
}
```

---

## Test Cases

See `tests/test_normalizers.py` for:
- Slang resolution tests
- Side/position detection
- Completeness detection
- Vehicle fuzzy matching
- Engine code extraction

See `tests/test_compatibility_b4.py` for:
- Passat B4 power steering pump ambiguity detection
- Variant splitting logic
- Clarifying question generation

Golden test cases #3-6, #12-16 in `tests/test_golden_25_cases.py` test various slang and ambiguity scenarios.
