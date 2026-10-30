"""CSV importer for manual data collection."""

import csv
import logging
from typing import List, Dict, Any
from pathlib import Path


class CsvImporter:
    """Imports price observations from CSV files."""

    def import_from_file(self, file_path: str) -> List[Dict[str, Any]]:
        """
        Import observations from CSV file.

        Expected CSV format:
        source,url,listing_id,title,price_kzt,posted_at,seller_city,part_info_condition,part_info_completeness,vehicle_make,vehicle_model,vehicle_generation,vehicle_engine_code,part_canonical_name

        Example:
        kolesa_kz,https://kolesa.kz/a/show/123456,123456,Насос ГУР Passat B4,30000,2026-10-20T10:00:00+06:00,Караганда,GOOD,STANDARD,Volkswagen,Passat,B4,AHB,Насос гидроусилителя руля
        """
        observations = []

        with open(file_path, "r", encoding="utf-8") as f:
            reader = csv.DictReader(f)

            for line, row in enumerate(reader, start=2):
                try:
                    price = int(row.get("price_kzt", ""))
                except (ValueError, TypeError):
                    logging.getLogger(__name__).warning("Skipping CSV row %s: invalid price", line)
                    continue
                obs = {
                    "source": row.get("source", "manual"),
                    "verification_status": row.get("verification_status", "UNVERIFIED"),
                    "url": row.get("url"),
                    "listing_id": row.get("listing_id"),
                    "title": row.get("title", ""),
                    "price_kzt": price,
                    "posted_at": row.get("posted_at"),
                    "seller_city": row.get("seller_city"),
                    "part_info": {
                        "condition": row.get("part_info_condition", "GOOD"),
                        "completeness": row.get("part_info_completeness", "STANDARD"),
                        "side": row.get("part_info_side") or None,
                        "position": row.get("part_info_position") or None,
                    },
                    "vehicle": {
                        "make": row.get("vehicle_make"),
                        "model": row.get("vehicle_model"),
                        "generation": row.get("vehicle_generation"),
                        "engine_code": row.get("vehicle_engine_code"),
                    },
                    "part_canonical_name": row.get("part_canonical_name"),
                }
                observations.append(obs)

        return observations

    def create_template(self, output_path: str = "data_template.csv"):
        """Create a CSV template for manual data entry."""
        template_path = Path(output_path)

        with open(template_path, "w", encoding="utf-8", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(
                [
                    "source",
                    "url",
                    "listing_id",
                    "title",
                    "price_kzt",
                    "posted_at",
                    "seller_city",
                    "part_info_condition",
                    "part_info_completeness",
                    "vehicle_make",
                    "vehicle_model",
                    "vehicle_generation",
                    "vehicle_engine_code",
                    "part_canonical_name",
                ]
            )

            # Add example row
            writer.writerow(
                [
                    "kolesa_kz",
                    "https://kolesa.kz/a/show/123456",
                    "123456",
                    "Насос ГУР Passat B4 1.9 TDI",
                    "30000",
                    "2026-10-20T10:00:00+06:00",
                    "Караганда",
                    "GOOD",
                    "STANDARD",
                    "Volkswagen",
                    "Passat",
                    "B4",
                    "AHB",
                    "Насос гидроусилителя руля",
                ]
            )

        return str(template_path.absolute())
