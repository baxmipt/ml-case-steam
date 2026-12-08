import glob
import json
import time

import pandas as pd

import enrich_steam as es

records = []
for path in sorted(glob.glob(str(es.RAW_DIR / "page_*.json"))):
    with open(path, encoding="utf-8") as fh:
        records.extend(json.load(fh).values())
raw = pd.DataFrame(records)

counts = raw["developer"].value_counts()
debut = set(counts[counts == 1].index)
d = raw[raw["developer"].isin(debut)].copy()
d["rev"] = pd.to_numeric(d["positive"]) + pd.to_numeric(d["negative"])
have = set(int(p.stem) for p in es.ENR_DIR.glob("*.json"))
need = d[(d["rev"] >= 30) & (~d["appid"].isin(have))]

for appid in need["appid"].tolist():
    es.fetch(int(appid))
    time.sleep(1.5)

rows = []
for path in sorted(es.ENR_DIR.glob("*.json")):
    appid = int(path.stem)
    payload = json.loads(path.read_text(encoding="utf-8"))
    rows.append(es.parse(appid, payload))
pd.DataFrame(rows).to_csv(es.ROOT / "data" / "enriched.csv", index=False)