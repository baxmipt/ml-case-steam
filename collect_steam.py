import json
import sys
import time
import urllib.request
from pathlib import Path

RAW_DIR = Path(__file__).parent / "data" / "raw"
URL = "https://steamspy.com/api.php?request=all&page={page}"
HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}


def fetch_page(page):
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    url = URL.format(page=page)
    for attempt in range(6):
        try:
            request = urllib.request.Request(url, headers=HEADERS)
            with urllib.request.urlopen(request, timeout=90) as response:
                body = response.read()
            games = json.loads(body)
            (RAW_DIR / ("page_%d.json" % page)).write_bytes(body)
            return games
        except Exception:
            time.sleep(15 * (attempt + 1))
    raise RuntimeError("страница %d не получена" % page)


def main():
    pages = int(sys.argv[1]) if len(sys.argv) > 1 else 15
    for page in range(pages):
        raw_file = RAW_DIR / ("page_%d.json" % page)
        if raw_file.exists():
            games = json.loads(raw_file.read_text(encoding="utf-8"))
        else:
            games = fetch_page(page)
        if not games:
            break
        time.sleep(6)


if __name__ == "__main__":
    main()