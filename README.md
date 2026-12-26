# Ireland Clinical Trials Tracker

**Live dashboard: https://mihir2728.github.io/ireland-clinical-trials-tracker/**
Refreshed automatically every Monday.

Which clinical trials are running in Ireland, who sponsors them, where they run,
and which sponsors are actively running trials (and so likely hiring CRAs,
coordinators and data staff)?

The tracker combines the two registries that matter for Irish trials,
**ClinicalTrials.gov** and the **EU Clinical Trials Information System (CTIS)**,
and links them so each trial is counted once.

![Dashboard screenshot](docs/Dashboard.png)

## Key findings

- **1,369** interventional trials with an Irish site started since 2015 on ClinicalTrials.gov; **492** still active
- **St James's, Beaumont and St Vincent's** host the most trials
- **CTIS is 79% industry-sponsored vs 57% on ClinicalTrials.gov.** The EU Clinical
  Trials Regulation covers medicines only; device, surgical and behavioural
  studies (often academic) appear only on ClinicalTrials.gov
- **Since 2023, 280 trials are on CTIS with no link from ClinicalTrials.gov,**
  vs 124 linked on both. Checking ClinicalTrials.gov alone misses a large share of
  recent Irish medicine trials

## How it works

    ClinicalTrials.gov API ─┐
                            ├─> DuckDB ─> SQL staging ─> cleaning ─> merge ─> marts ─> dashboard
    CTIS public API ────────┘                                           (tests run here)

| Step | File |
|---|---|
| Download (paged APIs, completeness check) | `src/fetch_ctgov.py`, `src/fetch_ctis.py` |
| Load raw JSON into DuckDB | `src/build_db.py` |
| Staging: phases, statuses, dates | `src/sql/01_staging.sql`, `01b_ctis_staging.sql` |
| Cleaning: sponsor, site and therapeutic-area names | `src/sql/02_enrich.sql` + `reference/*.csv` |
| Merge the registries via EU CT number | `src/sql/02b_combine.sql` |
| Summary tables | `src/sql/03_marts.sql` |
| Dashboard (Plotly) | `src/make_dashboard.py` |
| Data-quality tests (8 checks) | `tests/test_data.py` |
| Weekly refresh: fetch → build → test → publish | `.github/workflows/refresh.yml` |

All cleaning rules live in editable CSVs in `reference/`, not hard-coded in SQL.

## Judgement calls

- **Irish status, not overall status.** CTIS gives a status per country; I use Ireland's.
  Codes were decoded by checking example trials on the CTIS website
- **Status mapping.** CTIS "Ended" includes early terminations, so CTIS "Completed" is slightly overstated
- **Phase III/IV integrated → Phase 3**, since ClinicalTrials.gov has no Phase 3/4 category
- **Sponsor type from the first-listed sponsor**, to match ClinicalTrials.gov's lead-sponsor logic
- **Resubmissions are one trial.** CTIS numbers ending -00 and -01 are the same trial
  (found when KEYVIBE-010 was counted twice); the latest submission is kept
- **CTIS has no start date**, so the authorisation date is used instead

## Limitations

- "CTIS only" means *not linked*: the sponsor didn't cite the EU CT number on
  ClinicalTrials.gov, so the true overlap is larger
- CTIS only began in 2022, so registry comparisons use 2023 onwards
- Registry data is self-reported and statuses are often out of date
- Some sites are listed as placeholders (e.g. "Research Site") and can't be mapped

## Run it yourself

    conda create -n trials python=3.13 && conda activate trials
    pip install -r requirements.txt
    python src/fetch_ctgov.py && python src/fetch_ctis.py
    python src/build_db.py
    python -m pytest -v
    python src/make_dashboard.py

Build notes, including the bugs found and how they were fixed: [LAB_NOTES.md](LAB_NOTES.md)

## About

Built by Mihir Chachar, Pharm.D, MSc Biomedical Genomics (University of Galway).
(https://www.linkedin.com/in/mihirchachar/)
