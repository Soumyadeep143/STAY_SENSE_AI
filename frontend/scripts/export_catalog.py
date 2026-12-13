"""Export the repo's demo hotel CSV for offline and zero-service deployments."""
import csv
import json
from pathlib import Path

root = Path(__file__).resolve().parents[2]
with (root / 'backend/data/raw/hotels.csv').open(encoding='utf-8', newline='') as source:
    rows = list(csv.DictReader(source))
def public_row(row):
    try:
        return bool(row['room_type']) and 0 <= float(row['rating']) <= 10 and 0 <= float(row['price_usd']) < float('inf')
    except (TypeError, ValueError):
        return False

rows = [row for row in rows if public_row(row)]
fields = ('hotel_name', 'city', 'country', 'area', 'price_usd', 'rating', 'room_type', 'amenities', 'english_friendly', 'family_friendly')
out = root / 'frontend/public/catalog'
out.mkdir(parents=True, exist_ok=True)
(out / 'cities.json').write_text(json.dumps(sorted({r['city'] for r in rows}), ensure_ascii=False, separators=(',', ':')) + '\n', encoding='utf-8')
(out / 'stays.json').write_text(json.dumps([{key: row[key] for key in fields} for row in rows], ensure_ascii=False, separators=(',', ':')) + '\n', encoding='utf-8')
