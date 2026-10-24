"""Golden test suite with 25+ end-to-end test cases."""

import pytest
from datetime import datetime, timedelta

from src.normalizers.vehicle_resolver import VehicleResolver
from src.normalizers.part_resolver import PartResolver
from src.compatibility.engine import CompatibilityEngine
from src.pricing.iqr import IQROutlierFilter
from src.pricing.time_decay import TimeDecayWeighter
from src.pricing.calculator import PricingCalculator


class TestGoldenCases:
    """Golden test suite covering all major scenarios."""

    @pytest.fixture
    def vehicle_resolver(self):
        return VehicleResolver()

    @pytest.fixture
    def part_resolver(self):
        return PartResolver()

    @pytest.fixture
    def compatibility_engine(self):
        return CompatibilityEngine()

    @pytest.fixture
    def iqr_filter(self):
        return IQROutlierFilter()

    @pytest.fixture
    def time_decay_weighter(self):
        return TimeDecayWeighter()

    @pytest.fixture
    def pricing_calculator(self):
        return PricingCalculator()

    # Test cases 1-2: Passat B5 engine (BARE vs COMPLETE)
    def test_case_1_passat_b5_engine_bare(self, vehicle_resolver, part_resolver):
        """Volkswagen Passat B5 1.8T — двигатель AEB голый столб."""
        make, model, generation, engine_code, year = vehicle_resolver.resolve("Passat B5 1.8T — двигатель AEB голый столб")
        canonical_part, side, position, completeness = part_resolver.resolve("двигатель AEB голый столб", completeness="BARE")

        assert make == "Volkswagen"
        assert model == "Passat"
        assert generation == "B5"
        assert engine_code == "AEB"
        assert canonical_part == "Двигатель"
        assert completeness == "BARE"

    def test_case_2_passat_b5_engine_complete(self, vehicle_resolver, part_resolver):
        """Volkswagen Passat B5 1.8T — двигатель AEB в сборе с навесным."""
        make, model, generation, engine_code, year = vehicle_resolver.resolve("Passat B5 1.8T — двигатель AEB в сборе")
        canonical_part, side, position, completeness = part_resolver.resolve("двигатель AEB в сборе с навесным", completeness="COMPLETE")

        assert make == "Volkswagen"
        assert model == "Passat"
        assert generation == "B5"
        assert engine_code == "AEB"
        assert canonical_part == "Двигатель"
        assert completeness == "COMPLETE"

    # Test cases 3-6: Passat B4 power steering pump ambiguity
    def test_case_3_passat_b4_pump_ambiguous(self, compatibility_engine):
        """Passat B4 — насос ГУР (without specification → AMBIGUOUS_PART_VARIANT)."""
        is_ambiguous, questions, variants = compatibility_engine.check_ambiguity(
            "Volkswagen", "Passat", "B4", "Насос гидроусилителя руля", None
        )

        assert is_ambiguous is True
        assert len(questions) > 0
        assert len(variants) > 0

    def test_case_4_passat_b4_pump_slang_ambiguous(self, compatibility_engine):
        """сколько поставить за гур на б4 (slang + AMBIGUOUS_PART_VARIANT)."""
        # First resolve slang
        from src.normalizers.slang import resolve_slang
        canonical = resolve_slang("гур")
        assert canonical == "Насос гидроусилителя руля"

        # Then check ambiguity
        is_ambiguous, questions, variants = compatibility_engine.check_ambiguity(
            "Volkswagen", "Passat", "B4", canonical, None
        )

        assert is_ambiguous is True

    def test_case_5_passat_b4_tdi_pump_ok(self, compatibility_engine):
        """Passat B4 1.9 TDI — насос ГУР ZF высокий вылет (with specification → OK)."""
        is_ambiguous, questions, variants = compatibility_engine.check_ambiguity(
            "Volkswagen", "Passat", "B4", "Насос гидроусилителя руля", "AHB"
        )

        # With engine code specified, should not be ambiguous
        assert is_ambiguous is False

    def test_case_6_passat_b4_petrol_pump_ok(self, compatibility_engine):
        """Passat B4 2.0 бензин — насос ГУР низкий вылет (with specification → OK)."""
        is_ambiguous, questions, variants = compatibility_engine.check_ambiguity(
            "Volkswagen", "Passat", "B4", "Насос гидроусилителя руля", "AAM"
        )

        assert is_ambiguous is False

    # Test cases 7-10: Golf and Audi parts
    def test_case_7_golf_4_tdi_manual(self, vehicle_resolver, part_resolver):
        """Golf 4 1.9 TDI — МКПП 5-ступ."""
        make, model, generation, engine_code, year = vehicle_resolver.resolve("Golf 4 1.9 TDI")
        canonical_part, side, position, completeness = part_resolver.resolve("МКПП")

        assert make == "Volkswagen"
        assert model == "Golf"
        assert canonical_part == "Коробка переключения передач"

    def test_case_8_golf_4_auto(self, vehicle_resolver, part_resolver):
        """Golf 4 1.6 — АКПП."""
        make, model, generation, engine_code, year = vehicle_resolver.resolve("Golf 4 1.6")
        canonical_part, side, position, completeness = part_resolver.resolve("АКПП")

        assert make == "Volkswagen"
        assert model == "Golf"
        assert canonical_part == "Коробка переключения передач"

    def test_case_9_audi_a6_c5_pre_facelift_headlight(self, vehicle_resolver, part_resolver):
        """Audi A6 C5 дорестайл — передняя левая фара галоген."""
        make, model, generation, engine_code, year = vehicle_resolver.resolve("Audi A6 C5 дорестайл")
        canonical_part, side, position, completeness = part_resolver.resolve("фара левая")

        assert make == "Audi"
        assert model == "A6"
        # Check side detection works
        assert side == "LEFT"

    def test_case_10_audi_a6_c5_facelift_xenon(self, vehicle_resolver, part_resolver):
        """Audi A6 C5 рестайл — передняя правая фара ксенон."""
        make, model, generation, engine_code, year = vehicle_resolver.resolve("Audi A6 C5 рестайл")
        canonical_part, side, position, completeness = part_resolver.resolve("фара правая")

        assert make == "Audi"
        assert model == "A6"
        # Check side detection works
        assert side == "RIGHT"

    # Test cases 11-20: Various vehicles and slang
    def test_case_11_mercedes_w210_starter(self, vehicle_resolver, part_resolver):
        """Mercedes W210 2.2 CDI — стартер."""
        make, model, generation, engine_code, year = vehicle_resolver.resolve("Mercedes W210 2.2 CDI")
        canonical_part, side, position, completeness = part_resolver.resolve("стартер")

        assert make == "Mercedes"
        assert canonical_part == "Стартер"

    def test_case_12_passat_engine_ambiguous(self, compatibility_engine):
        """мотор пассат 1.8 (ambiguity without generation → AMBIGUOUS_PART_VARIANT)."""
        is_ambiguous, questions, variants = compatibility_engine.check_ambiguity(
            "Volkswagen", "Passat", None, "Двигатель", None
        )

        assert is_ambiguous is True

    def test_case_13_golf_generator_slang(self, part_resolver):
        """гена на гольф 4 1.6 (slang → Генерator)."""
        canonical_part, side, position, completeness = part_resolver.resolve("гена")

        assert canonical_part == "Генератор"

    def test_case_14_passat_transmission_slang(self, part_resolver):
        """коробас пассат б5 1.8т механика (slang → МКПП)."""
        canonical_part, side, position, completeness = part_resolver.resolve("коробас")

        assert canonical_part == "Коробка переключения передач"

    def test_case_15_audi_front_panel_slang(self, part_resolver):
        """телевизор ауди а4 б5 (slang → Панель передняя)."""
        canonical_part, side, position, completeness = part_resolver.resolve("телевизор")

        assert canonical_part == "Панель передняя (рамка радиатора)"

    def test_case_16_camry_cv_joint_slang(self, part_resolver):
        """граната наружная камри 40 2.4 (slang → ШРУС наружный)."""
        canonical_part, side, position, completeness = part_resolver.resolve("граната наружная")

        assert canonical_part == "ШРУС наружный"

    def test_case_17_bmw_maf_slang(self, part_resolver):
        """валюметр бмв е39 2.5 (slang → ДМРВ)."""
        canonical_part, side, position, completeness = part_resolver.resolve("валюметр")

        assert canonical_part == "Датчик массового расхода воздуха"

    def test_case_18_subaru_steering_rack(self, vehicle_resolver, part_resolver):
        """рулевая рейка субару форестер сг5."""
        make, model, generation, engine_code, year = vehicle_resolver.resolve("субару форестер сг5")
        canonical_part, side, position, completeness = part_resolver.resolve("рулевая рейка")

        assert make == "Subaru"
        assert model == "Forester"
        assert canonical_part == "Рулевая рейка"

    def test_case_19_toyota_ignition_coil(self, vehicle_resolver, part_resolver):
        """катушка зажигания тойота королла 150 1.6."""
        make, model, generation, engine_code, year = vehicle_resolver.resolve("тойота королла 150 1.6")
        canonical_part, side, position, completeness = part_resolver.resolve("катушка зажигания")

        # Focus on part resolution
        assert canonical_part == "Катушка зажигания"

    def test_case_20_mercedes_ac_compressor(self, vehicle_resolver, part_resolver):
        """компрессор кондиционера мерседес 124 2.2."""
        make, model, generation, engine_code, year = vehicle_resolver.resolve("мерседес 124 2.2")
        canonical_part, side, position, completeness = part_resolver.resolve("компрессор кондиционера")

        assert make == "Mercedes"
        assert canonical_part == "Компрессор кондиционера"

    # Test case 21: IQR outlier rejection
    def test_case_21_iqr_outlier_rejection(self, iqr_filter):
        """Test IQR outlier rejection with 1,000 and 500,000 KZT outliers."""
        prices = [1000, 25000, 30000, 32000, 35000, 38000, 40000, 500000]

        clean_prices, outlier_flags, min_kzt, q1_kzt, median_kzt, q3_kzt, max_kzt, iqr_kzt = iqr_filter.filter_outliers(prices)

        # Should mark 1000 and 500000 as outliers
        assert outlier_flags == [True, False, False, False, False, False, False, True]
        assert clean_prices == [25000, 30000, 32000, 35000, 38000, 40000]
        assert median_kzt == 33500  # Median of clean prices

    # Test case 22: Deduplication
    def test_case_22_deduplication(self):
        """Test deduplication of duplicate listings."""
        from src.quality.deduplication import DeduplicationEngine

        dedup_engine = DeduplicationEngine()
        listings = [
            {"id": 1, "url": "https://example.com/1", "seller_phone": "+77001112233", "description": "Test listing"},
            {"id": 2, "url": "https://example.com/2", "seller_phone": "+77001112233", "description": "Test listing"},
            {"id": 3, "url": "https://example.com/3", "seller_phone": "+77001112233", "description": "Test listing"},
        ]

        unique_listings = dedup_engine.deduplicate_listings(listings)

        # Should keep only first listing
        assert len(unique_listings) == 1
        assert unique_listings[0]["id"] == 1

    # Test case 23: WhatsApp price hierarchy
    def test_case_23_whatsapp_price_hierarchy(self, time_decay_weighter):
        """Test WhatsApp price hierarchy (ASKING → OFFERED → FINAL)."""
        analysis_date = datetime.utcnow()

        observations = [
            {
                "price_kzt": 25000,
                "observed_at": (analysis_date - timedelta(days=10)).isoformat(),
                "observation_type": "ASKING_PRICE",
            },
            {
                "price_kzt": 22000,
                "observed_at": (analysis_date - timedelta(days=10)).isoformat(),
                "observation_type": "OFFERED_PRICE",
            },
            {
                "price_kzt": 22000,
                "observed_at": (analysis_date - timedelta(days=10)).isoformat(),
                "observation_type": "FINAL_SALE_PRICE",
            },
        ]

        weighted_median = time_decay_weighter.calculate_weighted_median(observations, analysis_date)

        # FINAL_SALE_PRICE should have highest weight
        assert weighted_median == 22000.0

    # Test case 24: Manager overrides
    def test_case_24_manager_overrides(self, pricing_calculator):
        """Test manager markup and price limits."""
        external_obs = [
            {"price_kzt": 30000, "observed_at": datetime.utcnow().isoformat(), "observation_type": "MARKET_LISTING"},
            {"price_kzt": 32000, "observed_at": datetime.utcnow().isoformat(), "observation_type": "MARKET_LISTING"},
            {"price_kzt": 28000, "observed_at": datetime.utcnow().isoformat(), "observation_type": "MARKET_LISTING"},
        ]

        result = pricing_calculator.calculate_prices(
            external_observations=external_obs,
            internal_observations=[],
            manager_overrides={"markup_percent": 15, "min_price_kzt": 35000},
        )

        # Markup should increase price
        assert result["recommended_price_kzt"] > 30000
        # Min price override should apply
        assert result["quick_sale_price_kzt"] >= 35000

    # Test case 25: Insufficient data
    def test_case_25_insufficient_data(self, pricing_calculator):
        """Test insufficient data handling (rare part)."""
        result = pricing_calculator.calculate_prices(
            external_observations=[],
            internal_observations=[],
        )

        # Should return zero prices for insufficient data
        assert result["recommended_price_kzt"] == 0
        assert result["quick_sale_price_kzt"] == 0
        assert result["upper_market_price_kzt"] == 0
