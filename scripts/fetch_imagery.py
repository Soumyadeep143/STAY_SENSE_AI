"""Fetch a licensed Commons photograph for a named subject and record its provenance.

Nothing is written unless the file's licence is a free one and the credit fields come back
with it: photographer, licence name, licence URL and the file page.
"""
from __future__ import annotations

import json
import re
import sys
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PHOTOS = ROOT / "frontend/public/places"
IMAGERY = ROOT / "backend/data/budget/imagery.json"
UA = "StaySenseImageFetcher/1.0 (https://staysense-soumyadeep.vercel.app; contact: soumyadeep143@gmail.com)"
FREE = ("cc0", "cc by", "cc-by", "public domain", "cc by-sa", "cc-by-sa")

def api(query: str, limit: int = 6) -> list[dict]:
    query = query if "filetype:" in query else f"filetype:bitmap {query}"
    url = ("https://commons.wikimedia.org/w/api.php?action=query&format=json&generator=search"
           f"&gsrsearch={urllib.parse.quote(query)}&gsrlimit={limit}&gsrnamespace=6"
           "&prop=imageinfo&iiprop=url|extmetadata|size&iiurlwidth=960")
    import subprocess
    raw = subprocess.run(["curl", "-s", "-m", "30", "-A", UA, url], capture_output=True, check=True).stdout
    data = json.loads(raw.decode("utf-8"))
    return list((data.get("query") or {}).get("pages", {}).values())

def credit_of(info: dict) -> dict | None:
    meta = info.get("extmetadata") or {}
    licence = (meta.get("LicenseShortName") or {}).get("value", "")
    if not any(token in licence.lower() for token in FREE):
        return None
    author = re.sub(r"<[^>]+>", "", (meta.get("Artist") or {}).get("value", "")).strip()
    if not author:
        return None
    return {
        "author": author[:80],
        "licence": licence,
        "licence_url": (meta.get("LicenseUrl") or {}).get("value", ""),
        "file_page": info.get("descriptionurl", ""),
        "source": "Wikimedia Commons",
    }

def download(url: str, stem: str) -> tuple[int, int]:
    from PIL import Image
    import io
    import subprocess
    raw = subprocess.run(["curl", "-s", "-m", "45", "-A", UA, url], capture_output=True, check=True).stdout
    image = Image.open(io.BytesIO(raw)).convert("RGB")
    width, height = image.size
    for target in (960, 480):
        scale = target / width
        resized = image.resize((target, max(1, int(height * scale))), Image.LANCZOS)
        resized.save(PHOTOS / f"{stem}-{target}.webp", "WEBP", quality=82, method=6)
    return width, height

def main() -> int:
    jobs = json.loads(sys.argv[1]) if len(sys.argv) > 1 else []
    out = []
    for stem, query in jobs:
        picked = None
        for page in api(query):
            infos = page.get("imageinfo") or []
            if not infos:
                continue
            info = infos[0]
            credit = credit_of(info)
            if not credit:
                continue
            if not info.get("thumburl"):
                continue
            picked = {"stem": stem, "title": page.get("title"), "thumb": info["thumburl"],
                      "credit": credit, "width": info.get("width"), "height": info.get("height")}
            break
        if not picked:
            print(f"MISS {stem} ({query})")
            continue
        try:
            download(picked["thumb"], stem)
        except Exception as error:
            print(f"FAIL {stem}: {error}")
            continue
        out.append(picked)
        print(f"OK   {stem:22} {picked['title'][:58]} | {picked['credit']['licence']} | {picked['credit']['author'][:30]}")
    ledger = Path("/tmp/imagery-all.json")
    merged = {row["stem"]: row for row in (json.loads(ledger.read_text()) if ledger.exists() else [])}
    merged.update({row["stem"]: row for row in out})
    ledger.write_text(json.dumps(list(merged.values()), indent=2) + "\n")
    return 0

if __name__ == "__main__":
    sys.exit(main())
