"""Look at one page of CTIS search results before writing the real fetcher."""
import json

import requests

URL = "https://euclinicaltrials.eu/ctis-public-api/search"
HEADERS = {
    "Content-Type": "application/json",
    "Accept": "application/json",
    "User-Agent": "Mozilla/5.0 (ireland-clinical-trials-tracker; github.com/Mihir2728)",
}

body = {"pagination": {"page": 1, "size": 3}, "searchCriteria": {}}
r = requests.post(URL, json=body, headers=HEADERS, timeout=60)
print("HTTP status:", r.status_code)
r.raise_for_status()

data = r.json()
print("Top-level keys:", list(data))
print("Pagination:", data.get("pagination"))
print("\nFirst trial:")
print(json.dumps(data["data"][0], indent=1, ensure_ascii=False)[:3000])
print("\nAll fields:", list(data["data"][0].keys()))