"""Audit the private v1.2 SQLite backup without exporting customer records.

Only aggregate counts are emitted. This is an admission preflight, not an
assertion that a listing is still available or that a sale took place.
"""
import argparse
from collections import Counter
from datetime import datetime, timezone
import json
from pathlib import Path
import re
import sqlite3

from src.normalizers.vehicle_resolver import VehicleResolver
from src.normalizers.part_resolver import PartResolver
from src.normalizers.slang import SLANG_DICT


def audit(path, show_groups=False):
    vehicle, part = VehicleResolver(), PartResolver()
    outcomes, groups = Counter(), Counter()
    with sqlite3.connect(Path(path).resolve().as_uri() + "?mode=ro", uri=True) as db:
        db.row_factory = sqlite3.Row
        for row in db.execute("SELECT * FROM price_observations"):
            if row['source_type'] != 'kolesa':
                outcomes['excluded_non_kolesa'] += 1
                continue
            if row['verification_status'] != 'VERIFIED' or row['observation_type'] != 'MARKET_LISTING':
                outcomes['excluded_unverified'] += 1
                continue
            ref = re.fullmatch(r'https://kolesa\.kz/a/show/(\d+)', row['evidence_ref'] or '')
            proof = re.fullmatch(r'Kolesa #(\d+): (.+?) — ([\d,\s]+) ₸ \([^\r\n]*\)', row['evidence_text'] or '')
            if not ref or not proof or ref[1] != proof[1] or ref[1] != str(row['source_id']):
                outcomes['excluded_reference'] += 1
                continue
            price = row['price_kzt']
            if not price or not 500 <= price < 10_000_000 or int(price) != price or int(re.sub(r'[,\s]', '', proof[3])) != price or row['currency'] != 'KZT':
                outcomes['excluded_price'] += 1
                continue
            title = proof[2]
            make, model, gen, code, _ = vehicle.resolve(title)
            name, side, position, completeness = part.resolve(title)
            expected_vehicle = tuple((row[k] or '').casefold() for k in ('make', 'model', 'generation'))
            actual_vehicle = tuple((v or '').casefold() for v in (make, model, gen))
            if not all(actual_vehicle) or actual_vehicle != expected_vehicle:
                outcomes['excluded_vehicle'] += 1
                continue
            # Require explicit part wording, not a fuzzy inference.
            tokens = {k.casefold() for k, v in SLANG_DICT.items() if v == name} | {(name or '').casefold()}
            if not name or not any(t and re.search(r'(?<!\w)' + re.escape(t) + r'(?!\w)', title.casefold()) for t in tokens):
                outcomes['excluded_part'] += 1
                continue
            if name.casefold() != (row['part_name_normalized'] or '').casefold():
                outcomes['excluded_part_mapping'] += 1
                continue
            if row['engine_code'] and (row['engine_code'] or '').casefold() != (code or '').casefold():
                outcomes['excluded_engine'] += 1
                continue
            try:
                observed = datetime.fromisoformat(row['observed_at']).replace(tzinfo=timezone.utc)
                if observed > datetime.now(timezone.utc):
                    raise ValueError
            except (TypeError, ValueError):
                outcomes['excluded_date'] += 1
                continue
            outcomes['candidate_for_manual_review'] += 1
            groups[(make, model, gen, name)] += 1
    result = {'outcomes': dict(outcomes), 'groups_with_three_or_more': sum(n >= 3 for n in groups.values()), 'candidate_groups': len(groups)}
    if show_groups:
        result['technical_groups'] = [dict(make=k[0], model=k[1], generation=k[2], part=k[3], count=n) for k, n in groups.most_common()]
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('database')
    parser.add_argument('--groups', action='store_true', help='Include only normalized technical group labels and counts')
    args = parser.parse_args()
    print(json.dumps(audit(args.database, args.groups), ensure_ascii=True, sort_keys=True, indent=2))
