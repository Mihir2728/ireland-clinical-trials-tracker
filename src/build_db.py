"""Flatten the raw ClinicalTrials.gov and CTIS downloads into DuckDB tables."""
import gzip
import json
import re
from pathlib import Path

import duckdb
import pandas as pd

RAW = Path("data/raw/ctgov_studies.jsonl.gz")
CTIS_RAW = Path("data/raw/ctis_trials.jsonl.gz")
DB = Path("data/trials.duckdb")
EU_CT = re.compile(r"20\d{2}-5\d{5}-\d{2}(?:-\d{2})?")


def read_studies(path):
    with gzip.open(path, "rt", encoding="utf-8") as f:
        for line in f:
            yield json.loads(line)


def flatten(studies):
    trials, sites, mesh = [], [], []
    for st in studies:
        ps = st.get("protocolSection", {})
        ident = ps.get("identificationModule", {})
        status = ps.get("statusModule", {})
        sponsor = ps.get("sponsorCollaboratorsModule", {}).get("leadSponsor", {})
        design = ps.get("designModule", {})
        nct = ident.get("nctId")
        ids = [s.get("id", "") for s in ident.get("secondaryIdInfos", [])]
        ids.append(ident.get("orgStudyIdInfo", {}).get("id", ""))
        eu_ct = None
        for i in ids:
            m = EU_CT.search(i or "")
            if m:
                eu_ct = m.group(0)
                break

        trials.append({
            "nct_id": nct,
            "eu_ct": eu_ct,
            "title": ident.get("briefTitle"),
            "overall_status": status.get("overallStatus"),
            "start_date": status.get("startDateStruct", {}).get("date"),
            "study_type": design.get("studyType"),
            "phases": "|".join(design.get("phases", [])),
            "enrollment": design.get("enrollmentInfo", {}).get("count"),
            "lead_sponsor": sponsor.get("name"),
            "sponsor_class": sponsor.get("class"),
        })

        for loc in ps.get("contactsLocationsModule", {}).get("locations", []):
            sites.append({
                "nct_id": nct,
                "facility": loc.get("facility"),
                "city": loc.get("city"),
                "country": loc.get("country"),
                "site_status": loc.get("status"),
            })

        browse = st.get("derivedSection", {}).get("conditionBrowseModule", {})
        for kind in ("meshes", "ancestors"):
            for m in browse.get(kind, []):
                mesh.append({"nct_id": nct, "term": m.get("term"), "level": kind})

    return trials, sites, mesh


def flatten_ctis(path):
    trials, areas = [], []
    with gzip.open(path, "rt", encoding="utf-8") as f:
        for line in f:
            t = json.loads(line)
            ct = t.get("ctNumber")

            # trialCountries looks like ["Ireland:8", "France:4"]
            ie_code = None
            for c in t.get("trialCountries") or []:
                name, _, code = c.rpartition(":")
                if name.strip() == "Ireland" and code.isdigit():
                    ie_code = int(code)

            trials.append({
                "ct_number": ct,
                "title": t.get("ctTitle"),
                "sponsor": t.get("sponsor"),
                "sponsor_type": t.get("sponsorType"),
                "trial_phase": t.get("trialPhase"),
                "ie_status_code": ie_code,
                "decision_date": t.get("decisionDateOverall"),
                "enrolled": t.get("totalNumberEnrolled"),
            })
            for a in t.get("therapeuticAreas") or []:
                areas.append({"ct_number": ct, "area": a})
    return trials, areas


COLUMNS = {
    "raw_trials": ["nct_id", "eu_ct", "title", "overall_status", "start_date", "study_type",
                   "phases", "enrollment", "lead_sponsor", "sponsor_class"],
    "raw_sites": ["nct_id", "facility", "city", "country", "site_status"],
    "raw_mesh": ["nct_id", "term", "level"],
    "raw_ctis_trials": ["ct_number", "title", "sponsor", "sponsor_type",
                        "trial_phase", "ie_status_code", "decision_date", "enrolled"],
    "raw_ctis_areas": ["ct_number", "area"],
}


def main():
    trials, sites, mesh = flatten(read_studies(RAW))
    ctis_trials, ctis_areas = flatten_ctis(CTIS_RAW)

    if DB.exists():
        DB.unlink()            # start fresh each run
    con = duckdb.connect(str(DB))

    tables = [("raw_trials", trials), ("raw_sites", sites), ("raw_mesh", mesh),
              ("raw_ctis_trials", ctis_trials), ("raw_ctis_areas", ctis_areas)]
    for name, rows in tables:
        df = pd.DataFrame(rows, columns=COLUMNS[name])
        con.execute(f"CREATE TABLE {name} AS SELECT * FROM df")
        print(f"{name}: {len(df):,} rows")

    for csv in sorted(Path("reference").glob("*.csv")):
        con.execute(f"CREATE TABLE ref_{csv.stem} AS SELECT * FROM read_csv('{csv}', header=true)")
        print("loaded", csv.name)

    for sql_file in sorted(Path("src/sql").glob("*.sql")):
        print("running", sql_file.name)
        con.execute(sql_file.read_text())
    n = con.execute("SELECT count(*) FROM stg_trials").fetchone()[0]
    print(f"stg_trials: {n:,} trials kept")

    Path("data/marts").mkdir(parents=True, exist_ok=True)
    marts = [r[0] for r in con.execute(
        "SELECT table_name FROM information_schema.tables WHERE table_name LIKE 'mart_%'"
    ).fetchall()]
    for m in marts:
        con.execute(f"COPY {m} TO 'data/marts/{m}.csv' (HEADER)")
    print("exported", len(marts), "marts to data/marts/")

    con.close()


if __name__ == "__main__":
    main()