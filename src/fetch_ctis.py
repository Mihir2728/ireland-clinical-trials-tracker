"""Download every CTIS trial that lists Ireland as a country."""
import gzip
import json
import time
from pathlib import Path

import requests

URL = "https://euclinicaltrials.eu/ctis-public-api/search"
OUT = Path("data/raw/ctis_trials.jsonl.gz")
HEADERS = {
    "Content-Type": "application/json",
    "Accept": "application/json",
    "User-Agent": "Mozilla/5.0 (ireland-clinical-trials-tracker; github.com/Mihir2728)",
}


def country_names(value):
    """['Ireland:3', 'Spain:12'] -> {'Ireland', 'Spain'}"""
    if not value:
        return set()
    items = value if isinstance(value, list) else str(value).split(",")
    return {str(item).split(":")[0].strip() for item in items}


def main():
    OUT.parent.mkdir(parents=True, exist_ok=True)
    page, seen, kept = 1, 0, 0
    with gzip.open(OUT, "wt", encoding="utf-8") as f:
        while True:
            body = {"pagination": {"page": page, "size": 100},
                    "searchCriteria": {"msc": [372]}}
            r = requests.post(URL, json=body, headers=HEADERS, timeout=90)
            r.raise_for_status()
            data = r.json()
            trials = data.get("data", [])
            pagination = data.get("pagination", {})

            for trial in trials:
                seen += 1
                if "Ireland" in country_names(trial.get("trialCountries")):
                    f.write(json.dumps(trial, ensure_ascii=False) + "\n")
                    kept += 1

            if page % 10 == 0:
                print(f"page {page}/{pagination.get('totalPages')}: scanned {seen}, kept {kept}")
            if not trials or not pagination.get("nextPage"):
                break
            page += 1
            time.sleep(0.3)          # be polite to the server

    total = pagination.get("totalRecords")
    print(f"Done: scanned {seen} of {total} reported by CTIS, kept {kept} -> {OUT}")
    if total and seen < total:
        print("WARNING: scanned fewer trials than CTIS reports. The download is incomplete.")
        
if __name__ == "__main__":
    main()