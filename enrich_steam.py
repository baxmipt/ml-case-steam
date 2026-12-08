import glob
import json
import sys
import time
import urllib.request
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).parent
RAW_DIR = ROOT / "data" / "raw"
ENR_DIR = ROOT / "data" / "enriched"
ENR_DIR.mkdir(parents=True, exist_ok=True)
HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}
URL = "https://store.steampowered.com/api/appdetails?appids={appid}&cc=us&l=english"
MIN_REVIEWS = 100


def load_base():
    records = []
    for path in sorted(glob.glob(str(RAW_DIR / "page_*.json"))):
        with open(path, encoding="utf-8") as fh:
            records.extend(json.load(fh).values())
    df = pd.DataFrame(records)
    df["positive"] = pd.to_numeric(df["positive"], errors="coerce")
    df["negative"] = pd.to_numeric(df["negative"], errors="coerce")
    df["reviews"] = df["positive"] + df["negative"]
    df["positivity"] = df["positive"] / df["reviews"]
    return df[df["reviews"] >= MIN_REVIEWS].copy()


def fetch(appid):
    out = ENR_DIR / ("%d.json" % appid)
    if out.exists():
        return json.loads(out.read_text(encoding="utf-8"))
    for attempt in range(5):
        try:
            request = urllib.request.Request(URL.format(appid=appid), headers=HEADERS)
            with urllib.request.urlopen(request, timeout=30) as response:
                body = response.read().decode("utf-8")
            out.write_text(body, encoding="utf-8")
            return json.loads(body)
        except urllib.error.HTTPError as error:
            if error.code in (429, 403):
                time.sleep(30 * (attempt + 1))
            else:
                time.sleep(3 * (attempt + 1))
        except Exception:
            time.sleep(3 * (attempt + 1))
    return None


def parse(appid, payload):
    row = {"appid": appid, "n_genres": 0, "genres": "", "release_date": "",
           "age_years": np.nan, "required_age": np.nan, "n_categories": 0,
           "type": "", "ok": False}
    if not payload or str(appid) not in payload:
        return row
    entry = payload[str(appid)]
    if not entry.get("success") or "data" not in entry:
        return row
    d = entry["data"]
    row["ok"] = True
    row["type"] = d.get("type", "")
    genres = [g.get("description", "") for g in d.get("genres", [])]
    row["genres"] = "|".join(genres)
    row["n_genres"] = len(genres)
    release = (d.get("release_date") or {}).get("date", "")
    row["release_date"] = release
    date = pd.to_datetime(release, errors="coerce", format="mixed")
    if pd.notna(date):
        row["age_years"] = round((pd.Timestamp("2026-12-07") - date).days / 365.25, 2)
    row["required_age"] = d.get("required_age", np.nan)
    row["n_categories"] = len(d.get("categories", []))
    return row


def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 300
    base = load_base()
    sample = base.sample(n=min(n, len(base)), random_state=42)
    rows = []
    for rec in sample.itertuples():
        payload = fetch(rec.appid)
        row = parse(rec.appid, payload)
        row["name"] = rec.name
        row["positivity"] = rec.positivity
        row["developer"] = rec.developer
        rows.append(row)
        time.sleep(1.5)
    pd.DataFrame(rows).to_csv(ROOT / "data" / "enriched.csv", index=False)


if __name__ == "__main__":
    main()