"""Vehicle resolver with fuzzy matching and engine code extraction."""

import re
from typing import Optional, Tuple
from rapidfuzz import fuzz, process


class VehicleResolver:
    """Resolves vehicle information from queries."""

    # Common makes in Kazakhstan
    MAKES = [
        "Volkswagen",
        "VW",
        "Audi",
        "Toyota",
        "Mercedes",
        "Mercedes-Benz",
        "BMW",
        "Subaru",
        "Hyundai",
        "Kia",
        "Chevrolet",
        "Chevy",
        "Renault",
        "Nissan",
        "Mazda",
        "Ford",
        "Honda",
        "Peugeot",
        "Citroën",
        "Citroen",
        "Opel",
        "Skoda",
        "Suzuki",
        "Mitsubishi",
        "Lexus",
        "Infiniti",
        "Volvo",
        "Land Rover",
        "Jaguar",
    ]

    # Engine code patterns
    VW_ENGINE_CODES = r"\b(AAM|AEH|AAZ|AHB|AHH|AHZ|AEB|ADR|AQM|AFN|AHF|ALH|ASV|AWM|AVH|AQP|ARG|ARY|APK|ATK|AQL|AJA|AVB|AXQ|APX|AYM|BFF|BFB|BKY|BSE|BSF|BLY|BMY|BNU|BNA|BWF|BWT|CAXA|CAYB|CAYC|CBFA|CBDB|CCFA|CCZA|CDNC|CDNB)\b"
    TOYOTA_ENGINE_CODES = r"\b(1ZZ-FE|2ZZ-GE|4A-FE|4A-GE|5A-FE|7A-FE|1AZ-FE|2AZ-FE|1MZ-FE|2MZ-FE|3MZ-FE|1GR-FE|2GR-FE|3GR-FE|4GR-FE|5GR-FE|1VD-FTV|2KD-FTV|1KD-FTV|2AD-FHV|AD-FHV|2AR-FXE|2AR-FE|8AR-FTS|A25A-FXS)\b"
    BMW_ENGINE_CODES = r"\b(M10|M20|M30|M40|M42|M44|M50|M52|M54|M62|M67|N42|N46|N52|N54|N55|N62|N63|N73|N74|B38|B44|B46|B48|B58|S14|S38|S50|S52|S54|S62|S65|S85)\b"
    MERCEDES_ENGINE_CODES = r"\b(M102|M103|M104|M111|M112|M113|M133|M156|M157|M176|M177|M256|M257|M259|OM601|OM602|OM603|OM604|OM605|OM606|OM611|OM612|OM613|OM642|OM646|OM651|OM654)\b"

    def __init__(self):
        """Initialize vehicle resolver."""
        pass

    def resolve(
        self, query: str
    ) -> Tuple[Optional[str], Optional[str], Optional[str], Optional[str], Optional[int]]:
        """
        Resolve vehicle from query.

        Returns:
            Tuple of (make, model, generation, engine_code, year)
        """
        # Extract make
        make = self._extract_make(query)
        if not make:
            return None, None, None, None, None

        # Extract model
        model = self._extract_model(query, make)
        if not model:
            return make, None, None, None, None

        # Extract generation
        generation = self._extract_generation(query, model)

        # Extract engine code
        engine_code = self._extract_engine_code(query)

        # Extract year (if present)
        year = self._extract_year(query)

        return make, model, generation, engine_code, year

    def _extract_make(self, text: str) -> Optional[str]:
        """Extract vehicle make from text."""
        text_lower = text.lower()

        # Model-to-make mapping (when model strongly indicates make)
        # Longer model names should be checked first to avoid false matches
        model_to_make = {
            "land cruiser": "Toyota",
            "santa fe": "Hyundai",
            "x-trail": "Nissan",
            "3-series": "BMW",
            "5-series": "BMW",
            "7-series": "BMW",
            "e-class": "Mercedes",
            "c-class": "Mercedes",
            "s-class": "Mercedes",
            "g-class": "Mercedes",
            "passat": "Volkswagen",
            "golf": "Volkswagen",
            "гольф": "Volkswagen",
            "jetta": "Volkswagen",
            "polo": "Volkswagen",
            "tiguan": "Volkswagen",
            "touareg": "Volkswagen",
            "a4": "Audi",
            "a6": "Audi",
            "a8": "Audi",
            "a3": "Audi",
            "а4": "Audi",
            "а6": "Audi",
            "а8": "Audi",
            "а3": "Audi",
            "camry": "Toyota",
            "corolla": "Toyota",
            "rav4": "Toyota",
            "hilux": "Toyota",
            "prado": "Toyota",
            "forester": "Subaru",
            "impreza": "Subaru",
            "legacy": "Subaru",
            "outback": "Subaru",
            "solaris": "Hyundai",
            "sonata": "Hyundai",
            "tucson": "Hyundai",
            "rio": "Kia",
            "cerato": "Kia",
            "sportage": "Kia",
            "sorento": "Kia",
            "aveo": "Chevrolet",
            "lacetti": "Chevrolet",
            "captiva": "Chevrolet",
            "logan": "Renault",
            "duster": "Renault",
            "megane": "Renault",
            "almera": "Nissan",
            "qashqai": "Nissan",
            "cx-5": "Mazda",
            "cx-9": "Mazda",
            "focus": "Ford",
            "mondeo": "Ford",
            "explorer": "Ford",
            "civic": "Honda",
            "accord": "Honda",
            "cr-v": "Honda",
            "206": "Peugeot",
            "308": "Peugeot",
            "408": "Peugeot",
            "c4": "Citroën",
            "c5": "Citroën",
            "berlingo": "Citroën",
            "astra": "Opel",
            "corsa": "Opel",
            "insignia": "Opel",
            "octavia": "Skoda",
            "fabia": "Skoda",
            "superb": "Skoda",
            "x3": "BMW",
            "x5": "BMW",
            "3": "Mazda",  # Only if not preceded by known model like Golf 3
            "6": "Mazda",
        }

        # Cyrillic to Latin mapping for common makes
        cyrillic_to_latin = {
            "фольксваген": "Volkswagen",
            "ауди": "Audi",
            "тойота": "Toyota",
            "мерседес": "Mercedes",
            "бмв": "BMW",
            "субару": "Subaru",
            "хundai": "Hyundai",
            "киа": "Kia",
            "шевроле": "Chevrolet",
            "рено": "Renault",
            "ниссан": "Nissan",
            "мазда": "Mazda",
            "форд": "Ford",
            "хонда": "Honda",
            "пежо": "Peugeot",
            "ситроен": "Citroën",
            "опель": "Opel",
            "шкода": "Skoda",
            "сузуки": "Suzuki",
            "митсубиси": "Mitsubishi",
            "лексус": "Lexus",
            "инфинити": "Infiniti",
            "вольво": "Volvo",
            "ленд ровер": "Land Rover",
            "ягуар": "Jaguar",
        }

        # Check Cyrillic
        for cyrillic, latin in cyrillic_to_latin.items():
            if cyrillic in text_lower:
                return latin

        # Check Latin makes (with VW alias)
        for make in self.MAKES:
            if make.lower() in text_lower:
                return "Volkswagen" if make == "VW" else make

        # Special case: VW -> Volkswagen
        if "vw" in text_lower or "v.w." in text_lower:
            return "Volkswagen"

        # Infer the make from an explicit model before using generation slang.
        for model in sorted(model_to_make.keys(), key=len, reverse=True):
            if re.search(r"(?<!\w)" + re.escape(model) + r"(?!\w)", text_lower):
                return model_to_make[model]

        if re.search(r"\bб[4-7]\b", text_lower):
            return "Volkswagen"

        # Try fuzzy matching with lower threshold
        match = process.extractOne(
            text,
            self.MAKES,
            scorer=fuzz.WRatio,
            score_cutoff=70,
        )
        if match:
            return match[0]

        return None

    def _extract_model(self, text: str, make: str) -> Optional[str]:
        """Extract vehicle model from text."""
        text_lower = text.lower()

        # Audi: "а6 с5" → A6
        if make == "Audi" and re.search(r"\bа[346]\s*с[45]\b", text_lower):
            match = re.search(r"\bа([346])", text_lower)
            if match:
                return f"A{match.group(1)}"

        # Common models per make
        model_patterns = {
            "Volkswagen": [
                "Passat",
                "Golf",
                "Jetta",
                "Polo",
                "Tiguan",
                "Touareg",
                "Transporter",
                "Caddy",
            ],
            "VW": ["Passat", "Golf", "Jetta", "Polo", "Tiguan", "Touareg", "Transporter", "Caddy"],
            "Audi": ["A4", "A6", "A8", "A3", "Q3", "Q5", "Q7", "TT", "R8"],
            "Toyota": [
                "Camry",
                "Corolla",
                "RAV4",
                "Land Cruiser",
                "Hilux",
                "Prado",
                "Auris",
                "Yaris",
            ],
            "Mercedes": [
                "A-Class",
                "C-Class",
                "E-Class",
                "S-Class",
                "G-Class",
                "GL",
                "ML",
                "GLE",
                "GLC",
            ],
            "Mercedes-Benz": [
                "A-Class",
                "C-Class",
                "E-Class",
                "S-Class",
                "G-Class",
                "GL",
                "ML",
                "GLE",
                "GLC",
            ],
            "BMW": ["3-Series", "5-Series", "7-Series", "X3", "X5", "X6", "X1", "X2", "X4", "Z4"],
            "Subaru": ["Forester", "Impreza", "Legacy", "Outback", "WRX", "STI", "XV", "Levorg"],
            "Hyundai": [
                "Solaris",
                "Sonata",
                "Tucson",
                "Santa Fe",
                "Elantra",
                "i30",
                "ix35",
                "Creta",
            ],
            "Kia": ["Rio", "Cerato", "Sportage", "Sorento", "Ceed", "Optima", "Soul", "Stinger"],
            "Chevrolet": ["Aveo", "Lacetti", "Captiva", "Tahoe", "Cruze", "Malibu", "Cobalt"],
            "Renault": ["Logan", "Duster", "Megane", "Koleos", "Fluence", "Symbol", "Sandero"],
            "Nissan": ["Almera", "Qashqai", "X-Trail", "Patrol", "Murano", "Juke", "Note", "Tiida"],
            "Mazda": ["3", "6", "CX-5", "CX-9", "CX-3", "CX-7", "MX-5", "Demio"],
            "Ford": ["Focus", "Mondeo", "Explorer", "Transit", "Fiesta", "Kuga", "Edge", "Ranger"],
            "Honda": ["Civic", "Accord", "CR-V", "Pilot", "Jazz", "HR-V", "Fit"],
            "Peugeot": ["206", "308", "408", "3008", "508", "208", "5008"],
            "Citroën": ["C4", "C5", "Berlingo", "C3", "Cactus"],
            "Citroen": ["C4", "C5", "Berlingo", "C3", "Cactus"],
            "Opel": ["Astra", "Corsa", "Insignia", "Vectra", "Zafira", "Mokka"],
            "Skoda": ["Octavia", "Fabia", "Superb", "Yeti", "Rapid", "Kodiaq"],
        }

        # Cyrillic model mapping
        cyrillic_models = {
            "пассат": "Passat",
            "гольф": "Golf",
            "джетта": "Jetta",
            "поло": "Polo",
            "а4": "A4",
            "а6": "A6",
            "а8": "A8",
            "а3": "A3",
            "камри": "Camry",
            "королла": "Corolla",
            "рав4": "RAV4",
            "ленд крузер": "Land Cruiser",
            "прадо": "Prado",
            "форестер": "Forester",
            "импреза": "Impreza",
            "легаси": "Legacy",
            "аутбек": "Outback",
            "солярис": "Solaris",
            "соната": "Sonata",
            "тусон": "Tucson",
            "санта фе": "Santa Fe",
            "элантра": "Elantra",
            "рио": "Rio",
            "соренто": "Sorento",
            "спортейдж": "Sportage",
            "сед": "Ceed",
            "логан": "Logan",
            "дастер": "Duster",
            "меган": "Megane",
            "альмера": "Almera",
            "кашкай": "Qashqai",
            "икстрейл": "X-Trail",
            "фокус": "Focus",
            "мондео": "Mondeo",
            "сивик": "Civic",
            "аккорд": "Accord",
            "астра": "Astra",
            "корса": "Corsa",
            "инсигния": "Insignia",
            "октавия": "Octavia",
            "фабия": "Fabia",
            "суперб": "Superb",
        }

        models = model_patterns.get(make, [])
        text_lower = text.lower()

        # Check Cyrillic models first
        for cyrillic, latin in cyrillic_models.items():
            if cyrillic in text_lower:
                return latin

        # Check Latin models
        for model in models:
            if model.lower() in text_lower:
                return model

        # Only infer Passat from generation slang when no model was found.
        if make == "Volkswagen" and re.search(r"\bб[4-7]\b", text_lower):
            return "Passat"

        # Try fuzzy matching
        if models:
            match = process.extractOne(
                text,
                models,
                scorer=fuzz.WRatio,
                score_cutoff=85,
            )
            if match:
                return match[0]

        return None

    def _extract_generation(self, text: str, model: str) -> Optional[str]:
        """Extract generation from text."""
        text_lower = text.lower()

        # Cyrillic slang generations (Passat/Audi)
        # "б4", "б5", "б6", "б7" → B4, B5, B6, B7
        cyrillic_b_gen = re.search(r"\bб(\d)\b", text_lower)
        if cyrillic_b_gen:
            return f"B{cyrillic_b_gen.group(1)}"

        # "с5", "с4" (Cyrillic C) → C5, C4
        cyrillic_c_gen = re.search(r"\bс(\d)\b", text_lower)
        if cyrillic_c_gen and model in ["A6", "A4"]:
            return f"C{cyrillic_c_gen.group(1)}"

        if model == "Camry":
            match = re.search(r"\b(?:camry|камри)\s+(20|30|40|50|55|70|75)\b", text_lower)
            if match:
                return "XV" + match.group(1)

        # Check for single-digit generations first (Golf 4, Civic 8, etc.)
        single_digit_match = re.search(
            r"\b(?:golf|гольф|civic|сивик|corolla|королла|focus|фокус|astra|астра)"
            r"(?:\s+|\s*[-–]\s*)(?:mk\s*)?([1-9])(?![\w.]|\s+(?:контакт|пин|штук|тыс|\d{3}(?![\d.]))|\s*₸)",
            text, re.I,
        )
        if single_digit_match and model in ["Golf", "Civic", "Corolla", "Focus", "Astra"]:
            return single_digit_match.group(1)

        # Common generation patterns
        generation_patterns = [
            r"\bB(\d+)\b",  # VW/Audi: B5, B6, B7, B8
            r"\bE(\d+)\b",  # BMW: E39, E46, E60
            r"\bW(\d+)\b",  # Mercedes: W210, W211
            r"\bXV(\d+)\b",  # Toyota: XV40, XV50
            r"\bV(\d+)\b",  # Toyota: V10, V20
            r"\bSG(\d+)\b",  # Subaru: SG5, SG9
            r"\bZ(\d+)\b",  # Nissan: Z32, Z33
            r"\bС(\d+)\b",  # Cyrillic C (Toyota): C150
        ]

        for pattern in generation_patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                # Preserve the original format
                full_match = match.group(0)
                # Handle Cyrillic C -> Latin C
                if full_match.startswith("С"):
                    full_match = "C" + full_match[1:]
                return full_match.upper()

        # Bare three-digit chassis codes need explicit model context.
        model_codes = {
            "Corolla": (r"\b(?:corolla|королла)\s+(1[0-9]{2})\b", "C"),
            "E-Class": (r"\b(?:e-class|е-класс|mercedes|мерседес)\s+(1[0-9]{2}|2[0-9]{2})\b", "W"),
        }
        if model in model_codes:
            pattern, prefix = model_codes[model]
            match = re.search(pattern + r"(?!\s*(?:₸|тг))", text, re.I)
            if match:
                return prefix + match[1]

        # Check for Cyrillic generation indicators
        text_lower = text.lower()
        if "с5" in text_lower or "c5" in text_lower:
            return "C5"
        if "с150" in text_lower or "c150" in text_lower:
            return "C150"
        if "сг5" in text_lower or "sg5" in text_lower:
            return "SG5"

        return None

    def _extract_engine_code(self, text: str) -> Optional[str]:
        """Extract engine code from text."""
        # Try VW codes
        match = re.search(self.VW_ENGINE_CODES, text, re.IGNORECASE)
        if match:
            return match.group(1).upper()

        # Try Toyota codes
        match = re.search(self.TOYOTA_ENGINE_CODES, text, re.IGNORECASE)
        if match:
            return match.group(1).upper()

        # Try BMW codes
        match = re.search(self.BMW_ENGINE_CODES, text, re.IGNORECASE)
        if match:
            return match.group(1).upper()

        # Try Mercedes codes
        match = re.search(self.MERCEDES_ENGINE_CODES, text, re.IGNORECASE)
        if match:
            return match.group(1).upper()

        return None

    def _extract_year(self, text: str) -> Optional[int]:
        """Extract year from text."""
        # Match 4-digit year (1990-2027)
        match = re.search(r"\b(19[9]\d|20[0-2]\d)\b", text)
        if match:
            return int(match.group(1))
        return None
