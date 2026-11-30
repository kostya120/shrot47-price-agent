"""Part resolver with slang detection and fuzzy matching."""

from typing import Optional, Tuple
import re
from rapidfuzz import fuzz, process
from .slang import resolve_slang, SLANG_DICT


class PartResolver:
    """Resolves part names from slang and fuzzy matching."""

    def __init__(self):
        """Initialize part resolver."""
        self.canonical_parts = sorted(set(SLANG_DICT.values()))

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

        completeness = completeness or self._detect_completeness(query) or "STANDARD"
        if completeness == "UNKNOWN":
            completeness = "STANDARD"

        # Try slang dictionary with specific combinations first
        # Check for multi-word slang first (e.g., "насос ГУР" before "насос")
        canonical = resolve_slang(query)
        if canonical:
            return canonical, side, position, completeness

        # Try individual words in query against slang
        query_lower = query.lower()
        for slang_term in sorted(SLANG_DICT, key=len, reverse=True):
            if re.search(r"(?<!\w)" + re.escape(slang_term.lower()) + r"(?!\w)", query_lower):
                canonical = SLANG_DICT[slang_term]
                break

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

        return None, side, position, completeness

    def _detect_side(self, text: str) -> Optional[str]:
        """Detect side from text."""
        text_lower = text.lower()
        if re.search(r"\b(?:лев(?:ая|ый|ое|ую|ого)?|л)\b", text_lower):
            return "LEFT"
        if re.search(r"\b(?:прав(?:ая|ый|ое|ую|ого)?|п)\b", text_lower):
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
        if any(
            word in text_lower for word in ["голый", "столб", "без навесного", "головка отдельно"]
        ):
            return "BARE"
        if any(word in text_lower for word in ["в сборе", "с навесным", "комплект", "с навесными"]):
            return "COMPLETE"
        return None


_NON_SALE = re.compile(
    r"\b(?:ремонт(?:ируем)?|услуг[аи]|диагностика|восстановление|установка|"
    r"repair|installation|service|куплю|выкуп)\b", re.I,
)
_BUNDLE = re.compile(r"\b(?:комплект|набор|лот|bundle|пара)\b", re.I)


def is_non_sale_offer(text: str) -> bool:
    return bool(_NON_SALE.search(text))


def is_bundle(title: str) -> bool:
    if _BUNDLE.search(title):
        return True
    resolver = PartResolver()
    names = {
        resolver.resolve(fragment)[0]
        for fragment in re.split(r"\s+и\s+|[+,;]|\s+/\s+", title, flags=re.I)
    }
    return len(names - {None}) > 1
