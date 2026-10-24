"""Part resolver with slang detection and fuzzy matching."""

from typing import Optional, Tuple
from rapidfuzz import fuzz, process
from .slang import resolve_slang, SLANG_DICT


class PartResolver:
    """Resolves part names from slang and fuzzy matching."""

    def __init__(self):
        """Initialize part resolver."""
        self.canonical_parts = list(set(SLANG_DICT.values()))  # Unique canonical names

    def resolve(
        self,
        query: str,
        side: Optional[str] = None,
        position: Optional[str] = None,
        completeness: Optional[str] = None,
    ) -> Tuple[Optional[str], Optional[str], Optional[str], Optional[str]]:
        """
        Resolve part from query.

        Returns:
            Tuple of (canonical_name, side, position, completeness)
        """
        # Detect side and position FIRST before slang resolution
        detected_side = self._detect_side(query)
        if detected_side and not side:
            side = detected_side

        detected_position = self._detect_position(query)
        if detected_position and not position:
            position = detected_position

        # Try slang dictionary with specific combinations first
        # Check for multi-word slang first (e.g., "насос ГУР" before "насос")
        canonical = resolve_slang(query)
        if canonical:
            return canonical, side, position, completeness

        # Try individual words in query against slang
        query_lower = query.lower()
        for slang_term, canonical_name in SLANG_DICT.items():
            if slang_term.lower() in query_lower:
                # If we found a match, check if it's more specific than a shorter match
                if canonical:
                    # Keep the longer/more specific match
                    if len(slang_term) > len(canonical):
                        canonical = canonical_name
                else:
                    canonical = canonical_name

        if canonical:
            return canonical, side, position, completeness

        # Try fuzzy matching against canonical names
        match = process.extractOne(
            query,
            self.canonical_parts,
            scorer=fuzz.WRatio,
            score_cutoff=80,
        )
        if match:
            return match[0], side, position, completeness

        # Detect completeness from query
        detected_completeness = self._detect_completeness(query)
        if detected_completeness and not completeness:
            completeness = detected_completeness

        return None, side, position, completeness

    def _detect_side(self, text: str) -> Optional[str]:
        """Detect side from text."""
        text_lower = text.lower()
        if any(word in text_lower for word in ["левая", "лев", " л"]):
            return "LEFT"
        if any(word in text_lower for word in ["правая", "прав", " п"]):
            return "RIGHT"
        if any(word in text_lower for word in ["центральная", "центр"]):
            return "CENTER"
        return None

    def _detect_position(self, text: str) -> Optional[str]:
        """Detect position from text."""
        text_lower = text.lower()
        if any(word in text_lower for word in ["передняя", "перед", "спереди"]):
            return "FRONT"
        if any(word in text_lower for word in ["задняя", "зад", "сзади"]):
            return "REAR"
        if any(word in text_lower for word in ["верхняя", "верх", "сверху"]):
            return "UPPER"
        if any(word in text_lower for word in ["нижняя", "низ", "снизу"]):
            return "LOWER"
        return None

    def _detect_completeness(self, text: str) -> Optional[str]:
        """Detect completeness from text."""
        text_lower = text.lower()
        if any(word in text_lower for word in ["голый", "столб", "без навесного", "головка отдельно"]):
            return "BARE"
        if any(word in text_lower for word in ["в сборе", "с навесным", "комплект", "с навесными"]):
            return "COMPLETE"
        return None
