"""Compatibility engine for determining part compatibility levels."""

from typing import Optional, List, Dict, Any
from enum import Enum


class CompatibilityLevel(Enum):
    """Compatibility level enumeration."""
    EXACT = "EXACT"
    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"
    REJECT = "REJECT"


class CompatibilityEngine:
    """Determines compatibility between queries and observations."""

    def __init__(self):
        """Initialize compatibility engine."""
        self.ambiguity_rules = {
            "passat_b4_pump": {
                "vehicle_make": "Volkswagen",
                "vehicle_model": "Passat",
                "vehicle_generation": "B4",
                "part_name": "Насос гидроусилителя руля",
                "required_clarifications": [
                    "Укажите код двигателя (AAM/AEH/AAZ для бензин, AHB/AHH/AHZ для TDI)",
                    "Укажите вылет шкива (высокий или низкий)",
                    "Известен ли производитель насоса (ZF или Kayaba)?"
                ],
                "variants": [
                    {
                        "variant": "Passat B4 1.8/2.0 бензин, высокий вылет, ZF",
                        "engine_codes": ["AAM", "AEH"],
                        "pulley_offset": "HIGH",
                        "manufacturer": "ZF"
                    },
                    {
                        "variant": "Passat B4 1.9 TDI, низкий вылет, Kayaba",
                        "engine_codes": ["AHB", "AHH", "AHZ"],
                        "pulley_offset": "LOW",
                        "manufacturer": "Kayaba"
                    }
                ]
            }
        }

    def calculate_compatibility(
        self,
        query_vehicle: Dict[str, Any],
        query_part: Dict[str, Any],
        obs_vehicle: Dict[str, Any],
        obs_part: Dict[str, Any],
    ) -> tuple[CompatibilityLevel, float]:
        """
        Calculate compatibility level and score.

        Returns:
            Tuple of (compatibility_level, compatibility_score)
        """
        score = 0.0

        # Check for REJECT conditions first
        if self._is_incompatible(query_vehicle, query_part, obs_vehicle, obs_part):
            return CompatibilityLevel.REJECT, 0.0

        # Check for EXACT match
        if self._is_exact_match(query_vehicle, query_part, obs_vehicle, obs_part):
            return CompatibilityLevel.EXACT, 1.0

        # Check for HIGH match
        if self._is_high_match(query_vehicle, query_part, obs_vehicle, obs_part):
            return CompatibilityLevel.HIGH, 0.85

        # Check for MEDIUM match
        if self._is_medium_match(query_vehicle, query_part, obs_vehicle, obs_part):
            return CompatibilityLevel.MEDIUM, 0.5

        # Default to LOW
        return CompatibilityLevel.LOW, 0.2

    def _is_incompatible(
        self,
        query_vehicle: Dict[str, Any],
        query_part: Dict[str, Any],
        obs_vehicle: Dict[str, Any],
        obs_part: Dict[str, Any],
    ) -> bool:
        """Check if observation is incompatible with query."""
        # Different make
        if query_vehicle.get("make") and obs_vehicle.get("make"):
            if query_vehicle["make"] != obs_vehicle["make"]:
                return True

        # Different model
        if query_vehicle.get("model") and obs_vehicle.get("model"):
            if query_vehicle["model"] != obs_vehicle["model"]:
                return True

        # Wrong side
        if query_part.get("side") and obs_part.get("side"):
            if query_part["side"] != obs_part["side"]:
                return True

        # Wrong position
        if query_part.get("position") and obs_part.get("position"):
            if query_part["position"] != obs_part["position"]:
                return True

        return False

    def _is_exact_match(
        self,
        query_vehicle: Dict[str, Any],
        query_part: Dict[str, Any],
        obs_vehicle: Dict[str, Any],
        obs_part: Dict[str, Any],
    ) -> bool:
        """Check for EXACT compatibility."""
        # OEM match
        if query_part.get("oem_number") and obs_part.get("oem_number"):
            if query_part["oem_number"] == obs_part["oem_number"]:
                return True

        # Full attribute match
        required_fields = ["make", "model", "generation"]
        for field in required_fields:
            if query_vehicle.get(field) and obs_vehicle.get(field):
                if query_vehicle[field] != obs_vehicle[field]:
                    return False

        # Engine code match
        if query_vehicle.get("engine_code") and obs_vehicle.get("engine_code"):
            if query_vehicle["engine_code"] != obs_vehicle["engine_code"]:
                return False

        # Side and position match
        if query_part.get("side") and obs_part.get("side"):
            if query_part["side"] != obs_part["side"]:
                return False

        if query_part.get("position") and obs_part.get("position"):
            if query_part["position"] != obs_part["position"]:
                return False

        # Completeness match
        if query_part.get("completeness") and obs_part.get("completeness"):
            if query_part["completeness"] != obs_part["completeness"]:
                return False

        return True

    def _is_high_match(
        self,
        query_vehicle: Dict[str, Any],
        query_part: Dict[str, Any],
        obs_vehicle: Dict[str, Any],
        obs_part: Dict[str, Any],
    ) -> bool:
        """Check for HIGH compatibility."""
        # Make + model + generation match
        if query_vehicle.get("make") and obs_vehicle.get("make"):
            if query_vehicle["make"] != obs_vehicle["make"]:
                return False

        if query_vehicle.get("model") and obs_vehicle.get("model"):
            if query_vehicle["model"] != obs_vehicle["model"]:
                return False

        if query_vehicle.get("generation") and obs_vehicle.get("generation"):
            if query_vehicle["generation"] != obs_vehicle["generation"]:
                return False

        # Engine family match (if specified)
        if query_vehicle.get("engine_family") and obs_vehicle.get("engine_family"):
            if query_vehicle["engine_family"] != obs_vehicle["engine_family"]:
                return False

        # Completeness match
        if query_part.get("completeness") and obs_part.get("completeness"):
            if query_part["completeness"] != obs_part["completeness"]:
                return False

        return True

    def _is_medium_match(
        self,
        query_vehicle: Dict[str, Any],
        query_part: Dict[str, Any],
        obs_vehicle: Dict[str, Any],
        obs_part: Dict[str, Any],
    ) -> bool:
        """Check for MEDIUM compatibility (platform-shared parts)."""
        # Platform sharing examples:
        # VW Passat B5 + Audi A4 B5 (same platform)
        # Toyota Camry + Lexus ES (related)

        # Same make + same engine code (platform sharing)
        if query_vehicle.get("make") and obs_vehicle.get("make"):
            if query_vehicle["make"] == obs_vehicle["make"]:
                if query_vehicle.get("engine_code") and obs_vehicle.get("engine_code"):
                    if query_vehicle["engine_code"] == obs_vehicle["engine_code"]:
                        return True

        # Same engine volume without specific code
        if query_vehicle.get("engine_volume") and obs_vehicle.get("engine_volume"):
            if query_vehicle["engine_volume"] == obs_vehicle["engine_volume"]:
                return True

        return False

    def check_ambiguity(
        self,
        vehicle_make: Optional[str],
        vehicle_model: Optional[str],
        vehicle_generation: Optional[str],
        part_name: Optional[str],
        engine_code: Optional[str],
    ) -> tuple[bool, List[str], List[Dict[str, Any]]]:
        """
        Check if query has ambiguous variants.

        Returns:
            Tuple of (is_ambiguous, clarifying_questions, variant_splits)
        """
        # Normalize part name for comparison
        if part_name:
            part_name_lower = part_name.lower()
        else:
            part_name_lower = ""

        # Check Passat B4 power steering pump rule (case-insensitive)
        if (
            vehicle_make == "Volkswagen"
            and vehicle_model == "Passat"
            and vehicle_generation == "B4"
            and "гидроусилителя руля" in part_name_lower
        ):
            # If engine code not specified, it's ambiguous
            if not engine_code:
                rule = self.ambiguity_rules["passat_b4_pump"]
                # Add realistic prices for variants
                variants_with_prices = []
                for variant in rule["variants"]:
                    variant_with_price = variant.copy()
                    variant_with_price["quick_sale_price"] = 25000 if "бензин" in variant["variant"].lower() else 28000
                    variant_with_price["recommended_price"] = 30000 if "бензин" in variant["variant"].lower() else 33000
                    variant_with_price["upper_market_price"] = 35000 if "бензин" in variant["variant"].lower() else 38000
                    variants_with_prices.append(variant_with_price)
                return True, rule["required_clarifications"], variants_with_prices

        # Check for other ambiguous cases
        if (
            vehicle_make == "Volkswagen"
            and vehicle_model == "Passat"
            and not vehicle_generation
            and "двигатель" in part_name_lower
        ):
            questions = [
                "Укажите поколение Passat (B3, B4, B5, B6, B7, B8)",
                "Укажите код двигателя, если известен"
            ]
            return True, questions, []

        return False, [], []
