"""Local fixture collector with realistic Kazakhstan market data."""

import json
from typing import List, Dict, Any, Optional
from pathlib import Path


class LocalFixtureCollector:
    """Collects market data from local fixtures."""

    def __init__(self, fixture_path: Optional[str] = None):
        """Initialize fixture collector."""
        if fixture_path is None:
            fixture_path = Path(__file__).parent.parent.parent / "tests" / "fixtures" / "kazakhstan_market_fixtures.json"
        self.fixture_path = Path(fixture_path)
        self.fixtures = self._load_fixtures()

    def _load_fixtures(self) -> List[Dict[str, Any]]:
        """Load fixtures from JSON file."""
        if not self.fixture_path.exists():
            # Create default fixtures if file doesn't exist
            return self._create_default_fixtures()

        with open(self.fixture_path, "r", encoding="utf-8") as f:
            data = json.load(f)
            return data.get("fixtures", [])

    def _create_default_fixtures(self) -> List[Dict[str, Any]]:
        """Create default realistic fixtures for Kazakhstan market."""
        return [
            # Passat B5 engine
            {
                "source": "kolesa_kz",
                "listing_id": "fixture_001",
                "url": "https://kolesa.kz/a/show/999999999",
                "title": "Двигатель Passat B5 1.8T AEB",
                "price_kzt": 85000,
                "currency": "KZT",
                "seller_city": "Караганда",
                "description": "Двигатель 1.8T AEB, пробег 150 тыс, работает отлично",
                "vehicle_info": {
                    "make": "Volkswagen",
                    "model": "Passat",
                    "generation": "B5",
                    "engine_code": "AEB",
                    "year": 1999
                },
                "part_info": {
                    "canonical_name": "Двигатель",
                    "category": "Engine",
                    "condition": "GOOD",
                    "completeness": "COMPLETE"
                },
                "posted_at": "2026-10-20T10:00:00+06:00"
            },
            {
                "source": "kolesa_kz",
                "listing_id": "fixture_002",
                "url": "https://kolesa.kz/a/show/999999998",
                "title": "Двигатель Passat B5 1.8T голый столб",
                "price_kzt": 65000,
                "currency": "KZT",
                "seller_city": "Алматы",
                "description": "Двигатель AEB голый столб, без навесного",
                "vehicle_info": {
                    "make": "Volkswagen",
                    "model": "Passat",
                    "generation": "B5",
                    "engine_code": "AEB",
                    "year": 2000
                },
                "part_info": {
                    "canonical_name": "Двигатель",
                    "category": "Engine",
                    "condition": "GOOD",
                    "completeness": "BARE"
                },
                "posted_at": "2026-10-18T15:30:00+06:00"
            },
            # Passat B4 power steering pump (various variants)
            {
                "source": "kolesa_kz",
                "listing_id": "fixture_003",
                "url": "https://kolesa.kz/a/show/999999997",
                "title": "Насос ГУР Passat B4 1.8 бензин",
                "price_kzt": 28000,
                "currency": "KZT",
                "seller_city": "Караганда",
                "description": "Насос ГУР Passat B4, высокий вылет, ZF",
                "vehicle_info": {
                    "make": "Volkswagen",
                    "model": "Passat",
                    "generation": "B4",
                    "engine_code": "AAM",
                    "year": 1995
                },
                "part_info": {
                    "canonical_name": "Насос гидроусилителя руля",
                    "category": "Suspension",
                    "condition": "GOOD",
                    "completeness": "STANDARD"
                },
                "posted_at": "2026-10-19T12:00:00+06:00"
            },
            {
                "source": "olx_kz",
                "listing_id": "fixture_004",
                "url": "https://olx.kz/d/offer/888888888",
                "title": "Насос ГУР Passat B4 1.9 TDI",
                "price_kzt": 32000,
                "currency": "KZT",
                "seller_city": "Алматы",
                "description": "Насос ГУР Passat B4 TDI, низкий вылет, Kayaba",
                "vehicle_info": {
                    "make": "Volkswagen",
                    "model": "Passat",
                    "generation": "B4",
                    "engine_code": "AHB",
                    "year": 1996
                },
                "part_info": {
                    "canonical_name": "Насос гидроусилителя руля",
                    "category": "Suspension",
                    "condition": "GOOD",
                    "completeness": "STANDARD"
                },
                "posted_at": "2026-10-17T14:20:00+06:00"
            },
            # Golf 4 generator
            {
                "source": "kolesa_kz",
                "listing_id": "fixture_005",
                "url": "https://kolesa.kz/a/show/999999996",
                "title": "Генератор VW Golf 4 1.6",
                "price_kzt": 28000,
                "currency": "KZT",
                "seller_city": "Астана",
                "description": "Генератор Bosch 90A, отличный состояние",
                "vehicle_info": {
                    "make": "Volkswagen",
                    "model": "Golf",
                    "generation": "4",
                    "engine_code": "BFQ",
                    "year": 2002
                },
                "part_info": {
                    "canonical_name": "Генератор",
                    "category": "Electrical",
                    "condition": "GOOD",
                    "completeness": "STANDARD"
                },
                "posted_at": "2026-10-15T09:00:00+06:00"
            },
            # Golf 4 transmission
            {
                "source": "olx_kz",
                "listing_id": "fixture_006",
                "url": "https://olx.kz/d/offer/888888887",
                "title": "МКПП Golf 4 1.9 TDI",
                "price_kzt": 85000,
                "currency": "KZT",
                "seller_city": "Шымкент",
                "description": "Механика 5-ступ, хорошее состояние",
                "vehicle_info": {
                    "make": "Volkswagen",
                    "model": "Golf",
                    "generation": "4",
                    "engine_code": "AHF",
                    "year": 2001
                },
                "part_info": {
                    "canonical_name": "Коробка переключения передач",
                    "category": "Transmission",
                    "condition": "GOOD",
                    "completeness": "STANDARD"
                },
                "posted_at": "2026-10-14T16:45:00+06:00"
            },
            # Audi A6 C5 headlight
            {
                "source": "kolesa_kz",
                "listing_id": "fixture_007",
                "url": "https://kolesa.kz/a/show/999999995",
                "title": "Фара Audi A6 C5 дорестайл левая",
                "price_kzt": 35000,
                "currency": "KZT",
                "seller_city": "Караганда",
                "description": "Фара галоген, левая, без повреждений",
                "vehicle_info": {
                    "make": "Audi",
                    "model": "A6",
                    "generation": "C5",
                    "year": 1998
                },
                "part_info": {
                    "canonical_name": "Фара",
                    "category": "Body",
                    "side": "LEFT",
                    "position": "FRONT",
                    "condition": "GOOD",
                    "completeness": "STANDARD"
                },
                "posted_at": "2026-10-13T11:30:00+06:00"
            },
            {
                "source": "olx_kz",
                "listing_id": "fixture_008",
                "url": "https://olx.kz/d/offer/888888886",
                "title": "Фара Audi A6 C5 рестайл правая ксенон",
                "price_kzt": 55000,
                "currency": "KZT",
                "seller_city": "Алматы",
                "description": "Фара ксенон, правая, рестайл",
                "vehicle_info": {
                    "make": "Audi",
                    "model": "A6",
                    "generation": "C5",
                    "year": 2001
                },
                "part_info": {
                    "canonical_name": "Фара",
                    "category": "Body",
                    "side": "RIGHT",
                    "position": "FRONT",
                    "condition": "GOOD",
                    "completeness": "STANDARD"
                },
                "posted_at": "2026-10-12T13:15:00+06:00"
            },
            # Mercedes W210 starter
            {
                "source": "kolesa_kz",
                "listing_id": "fixture_009",
                "url": "https://kolesa.kz/a/show/999999994",
                "title": "Стартер Mercedes W210 2.2 CDI",
                "price_kzt": 45000,
                "currency": "KZT",
                "seller_city": "Астана",
                "description": "Стартер в хорошем рабочем состоянии",
                "vehicle_info": {
                    "make": "Mercedes",
                    "model": "E-Class",
                    "generation": "W210",
                    "engine_code": "OM611",
                    "year": 2000
                },
                "part_info": {
                    "canonical_name": "Стартер",
                    "category": "Electrical",
                    "condition": "GOOD",
                    "completeness": "STANDARD"
                },
                "posted_at": "2026-10-11T10:00:00+06:00"
            },
            # Toyota Camry 40 CV joint
            {
                "source": "olx_kz",
                "listing_id": "fixture_010",
                "url": "https://olx.kz/d/offer/888888885",
                "title": "Граната наружная Camry 40 2.4",
                "price_kzt": 15000,
                "currency": "KZT",
                "seller_city": "Алматы",
                "description": "ШРУС наружный Toyota Camry XV40",
                "vehicle_info": {
                    "make": "Toyota",
                    "model": "Camry",
                    "generation": "XV40",
                    "engine_code": "2AZ-FE",
                    "year": 2008
                },
                "part_info": {
                    "canonical_name": "ШРУС наружный",
                    "category": "Suspension",
                    "condition": "GOOD",
                    "completeness": "STANDARD"
                },
                "posted_at": "2026-10-10T15:00:00+06:00"
            },
            # BMW E39 MAF sensor
            {
                "source": "kolesa_kz",
                "listing_id": "fixture_011",
                "url": "https://kolesa.kz/a/show/999999993",
                "title": "ДМРВ BMW E39 2.5",
                "price_kzt": 12000,
                "currency": "KZT",
                "seller_city": "Караганда",
                "description": "Датчик массового расхода воздуха BMW E39 M52",
                "vehicle_info": {
                    "make": "BMW",
                    "model": "5-Series",
                    "generation": "E39",
                    "engine_code": "M52",
                    "year": 1999
                },
                "part_info": {
                    "canonical_name": "Датчик массового расхода воздуха",
                    "category": "Electrical",
                    "condition": "GOOD",
                    "completeness": "STANDARD"
                },
                "posted_at": "2026-10-09T12:30:00+06:00"
            },
            # Subaru Forester steering rack
            {
                "source": "olx_kz",
                "listing_id": "fixture_012",
                "url": "https://olx.kz/d/offer/888888884",
                "title": "Рулевая рейка Subaru Forester SG5",
                "price_kzt": 55000,
                "currency": "KZT",
                "seller_city": "Алматы",
                "description": "Рейка в хорошем состоянии",
                "vehicle_info": {
                    "make": "Subaru",
                    "model": "Forester",
                    "generation": "SG",
                    "year": 2006
                },
                "part_info": {
                    "canonical_name": "Рулевая рейка",
                    "category": "Suspension",
                    "condition": "GOOD",
                    "completeness": "STANDARD"
                },
                "posted_at": "2026-10-08T14:00:00+06:00"
            },
            # Additional realistic fixtures for testing
            {
                "source": "kolesa_kz",
                "listing_id": "fixture_013",
                "url": "https://kolesa.kz/a/show/999999992",
                "title": "Катушка зажигания Toyota Corolla 150 1.6",
                "price_kzt": 8000,
                "currency": "KZT",
                "seller_city": "Шымкент",
                "description": "Катушка зажигания оригинал",
                "vehicle_info": {
                    "make": "Toyota",
                    "model": "Corolla",
                    "generation": "E150",
                    "year": 2010
                },
                "part_info": {
                    "canonical_name": "Катушка зажигания",
                    "category": "Electrical",
                    "condition": "GOOD",
                    "completeness": "STANDARD"
                },
                "posted_at": "2026-10-07T10:00:00+06:00"
            },
            {
                "source": "olx_kz",
                "listing_id": "fixture_014",
                "url": "https://olx.kz/d/offer/888888883",
                "title": "Компрессор кондиционера Mercedes 124 2.2",
                "price_kzt": 35000,
                "currency": "KZT",
                "seller_city": "Астана",
                "description": "Компрессор кондиц Mercedes W124",
                "vehicle_info": {
                    "make": "Mercedes",
                    "model": "E-Class",
                    "generation": "W124",
                    "engine_code": "M111",
                    "year": 1995
                },
                "part_info": {
                    "canonical_name": "Компрессор кондиционера",
                    "category": "Engine",
                    "condition": "GOOD",
                    "completeness": "STANDARD"
                },
                "posted_at": "2026-10-06T11:00:00+06:00"
            },
        ]

    def collect(self, query: str) -> List[Dict[str, Any]]:
        """
        Collect market data from fixtures based on query.

        Returns:
            List of matching fixtures
        """
        # For now, return all fixtures
        # In a real implementation, this would filter based on query
        return self.fixtures

    def save_fixtures(self):
        """Save fixtures to JSON file."""
        self.fixture_path.parent.mkdir(parents=True, exist_ok=True)
        with open(self.fixture_path, "w", encoding="utf-8") as f:
            json.dump({"fixtures": self.fixtures}, f, ensure_ascii=False, indent=2)
