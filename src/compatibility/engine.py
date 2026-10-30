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
                    "Известен ли производитель насоса (ZF или Kayaba)?",
                ],
                "variants": [
                    {
                        "variant": "Passat B4 1.8/2.0 бензин, высокий вылет, ZF",
                        "engine_codes": ["AAM", "AEH"],
                        "pulley_offset": "HIGH",
                        "manufacturer": "ZF",
                    },
                    {
                        "variant": "Passat B4 1.9 TDI, низкий вылет, Kayaba",
                        "engine_codes": ["AHB", "AHH", "AHZ"],
                        "pulley_offset": "LOW",
                        "manufacturer": "Kayaba",
                    },
                ],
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
        # Missing attributes cannot establish compatibility. Part identity is mandatory.
        for field in ("make", "model", "generation"):
            wanted = query_vehicle.get(field)
            actual = obs_vehicle.get(field)
            if not wanted or not actual:
                return CompatibilityLevel.LOW, 0.2
            if str(wanted).casefold() != str(actual).casefold():
                return CompatibilityLevel.REJECT, 0.0
        if not query_part.get("canonical_name") or not obs_part.get("canonical_name"):
            return CompatibilityLevel.LOW, 0.2
        if query_part["canonical_name"].casefold() != obs_part["canonical_name"].casefold():
            return CompatibilityLevel.REJECT, 0.0
        for query_attrs, obs_attrs, fields in (
            (query_vehicle, obs_vehicle, ("engine_code",)),
            (query_part, obs_part, ("side", "position", "completeness")),
        ):
            for field in fields:
                wanted = query_attrs.get(field)
                actual = obs_attrs.get(field)
                if field == "completeness":
                    wanted = "STANDARD" if not wanted or wanted == "UNKNOWN" else wanted
                    actual = "STANDARD" if not actual or actual == "UNKNOWN" else actual
                if wanted and wanted != "UNKNOWN":
                    if not actual or actual == "UNKNOWN":
                        return CompatibilityLevel.LOW, 0.2
                    if str(wanted).casefold() != str(actual).casefold():
                        return CompatibilityLevel.REJECT, 0.0

        return CompatibilityLevel.HIGH, 0.85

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
                # Compatibility rules have no verified market evidence.
                # Preserve variant descriptions, but never fabricate a price corridor.
                return (
                    True,
                    rule["required_clarifications"],
                    [variant.copy() for variant in rule["variants"]],
                )

        # Check for other ambiguous cases
        if (
            vehicle_make == "Volkswagen"
            and vehicle_model == "Passat"
            and not vehicle_generation
            and "двигатель" in part_name_lower
        ):
            questions = [
                "Укажите поколение Passat (B3, B4, B5, B6, B7, B8)",
                "Укажите код двигателя, если известен",
            ]
            return True, questions, []

        return False, [], []
