"""Test two things: is there a 10,000-result limit, and can CTIS filter by country?"""
import requests

URL = "https://euclinicaltrials.eu/ctis-public-api/search"
HEADERS = {
    "Content-Type": "application/json",
    "Accept": "application/json",
    "User-Agent": "Mozilla/5.0 (ireland-clinical-trials-tracker; github.com/Mihir2728)",
}


def search(criteria, page=1, size=100):
    body = {"pagination": {"page": page, "size": size}, "searchCriteria": criteria}
    r = requests.post(URL, json=body, headers=HEADERS, timeout=90)
    print("  HTTP status:", r.status_code)
    return r.json() if r.ok else {}


print("Test 1: ask for page 101 directly (past 10,000 results)")
d = search({}, page=101)
print("  trials returned:", len(d.get("data", [])))
print("  pagination:", d.get("pagination"))

# 372 is Ireland's ISO numeric country code; "IE" is its 2-letter code.
for label, criteria in [
    ("msc = [372]", {"msc": [372]}),
    ("msc = ['372']", {"msc": ["372"]}),
    ("msc = ['IE']", {"msc": ["IE"]}),
]:
    print(f"\nTest 2, {label}")
    d = search(criteria, size=3)
    print("  totalRecords:", d.get("pagination", {}).get("totalRecords"))
    for t in d.get("data", []):
        print("  ", t.get("ctNumber"), t.get("trialCountries"))