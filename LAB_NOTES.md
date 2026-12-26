# Lab notes

## Lab 0: ClinicalTrials.gov field paths
- NCT ID: protocolSection.identificationModule.nctId
- Lead sponsor: protocolSection.sponsorCollaboratorsModule.leadSponsor.name
- Phase: protocolSection.designModule.phases (a list)
- Start date: protocolSection.statusModule.startDateStruct.date
- Site country: protocolSection.contactsLocationsModule.locations[].country (one per site)

Example trial: NCT00567580, sponsor: Radiation Therapy Oncology Group (NETWORK), Phase 3, started 2008-02
Surprises:
- Search returns old trials too (2008), so I need a start-date filter
- overallStatus is UNKNOWN: the sponsor stopped updating it, so statuses aren't reliable
- Start date has only year and month, no day

## Lab 1A
- Total studies matching "Ireland": 3172 (all types and years, before any filtering)
- What I noticed about countries:
  - Most trials are multinational. Ireland is often one site among many.
    - Novartis Phase 3 (NCT07225504): 35+ countries across Europe, the Americas, Asia and Africa
    - Medtronic Vascular device trial (NCT06907147): 6 countries
    - Cytokinetics Phase 2 (NCT03160898): 6 countries incl. Australia, Canada, US
  - So "trial with an Irish site" ≠ "Irish trial". The tracker should count
    trials with at least one Irish site and say this clearly on the dashboard.
  - Many sponsors are non-Irish companies (US, Swiss) running global trials,
    so a sponsor with an Irish site may hire through a CRO rather than locally.
  - Start dates range from 2009 to 2025, so I need a start-date filter.
  - Phase "NA" = no drug phase (device/procedure studies like Medtronic's).

  Handled git amend, rebase, ignoring files and fixing a rejected push.

## Lab 2: Load into DuckDB
### Tables built (src/build_db.py)
- raw_trials: 3,172 rows (one per trial)
- raw_sites: 276,920 rows (one per site; big global trials list hundreds of sites)
- raw_mesh: 29,737 rows (MeSH condition terms + their broader "ancestor" categories)

### Query answers
a) Study types: INTERVENTIONAL 2,656 · OBSERVATIONAL 507 · EXPANDED_ACCESS 9
   → Keep interventional only, so ClinicalTrials.gov matches CTIS (which only holds interventional trials).
b) Trials with no site listed in Ireland: ____
   → Why: the "Ireland" search matches location text loosely (e.g. "Northern Ireland" sites, listed under United Kingdom), so I need an exact country filter.
c) Top 10 lead sponsors:
   1. ____ (__)
   2. ____ (__)
   3. ____ (__)
   ...
d) Trials by overall_status:
   ____ __ · ____ __ · ____ __
   My query: ____

### Therapeutic areas (MeSH ancestors, top results)
- Neoplasms 1,047 trials: cancer is by far the largest area
- Terms overlap (Neoplasms / Neoplasms by Site / by Histologic Type) and some are too generic
  ("Pathological Conditions, Signs and Symptoms"), so I'll need a mapping table to ~15 clean areas.

### Bugs I fixed
1. API gap: browseBranches wasn't in the response, so raw_branches was empty and pandas
   couldn't build a table with 0 columns. Fix: give each table a fixed column list, and
   use MeSH "meshes" + "ancestors" instead of branches.
2. NameError 'mesh': I renamed the list in one place but not the others.
   Fix: Find & Replace all, then search to confirm 0 matches.
3. Silent data bugs (no error, wrong data):
   - NCT ID read from the wrong place with the wrong case ("nctID" vs "nctId") → every ID was {}
   - Sponsor read one level too high (missed "leadSponsor") → every sponsor was None
   Lesson: .get() never crashes on a wrong key, it quietly returns the default.
   Always look at a few rows before trusting counts.

### Other lessons
- Save before running (the ● on a tab = unsaved). Turned on Auto Save.
- query.py needs the SQL after the filename; the ▶ button runs it with nothing, so sys.argv[1] fails.

## Lab 3: SQL staging (src/sql/01_staging.sql)

### What the staging step does
- stg_sites_ie: sites where country is exactly 'Ireland' (Northern Ireland sites are
  listed under United Kingdom, so they are excluded)
- stg_trials: interventional trials, started 2015 or later, with at least one Irish site
- Phases and statuses mapped to readable labels with CASE WHEN
- Dates like '2008-02' get '-01' added; TRY_CAST gives NULL instead of crashing

### Funnel: how the filters narrow the data
| Step | Trials |
|---|---|
| All trials matching "Ireland" | 3,172 |
| Interventional only | 2,656 |
| + started 2015 or later | 1,400 |
| + at least one site in Ireland | 1,369 |
- 13 trials had no usable start date and were dropped
- Only 31 of the 1,400 recent trials had no exact Irish site, so the loose search was mostly accurate

### Phase mix (1,369 trials)
- No phase (device/procedure/behavioural): 579 (42%)
- Phase 3: 494 · Phase 2: 157 · Phase 4: 42 · Phase 1/2: 39 · Phase 1: 33 · Phase 2/3: 25
- Ireland hosts mostly late-stage drug trials and a lot of device research (medtech sector);
  very few first-in-human studies

### Status mix
- Completed 619 · Active 492 · Unknown 140 · Stopped 118
- 492 active trials = current demand for CRAs, coordinators and data managers
- "Unknown" (10%) = sponsor stopped updating the record, so registry statuses aren't fully reliable

### Phase mapping check
- All 8 raw phase values mapped to the right label; nothing fell into "Not reported"
- Totals add up to 1,369 (579+494+157+42+39+30+25+3), so no trial was lost in the CASE logic
- EARLY_PHASE1 (3 trials) correctly grouped with Phase 1

### Trials started per year
- Steady at about 100–140 per year from 2015 to 2025
- 2020 lowest (100): possibly COVID, not confirmed
- 2026 (66) is incomplete: the year isn't over, and trials are often registered after they start
- 2027 (2) = planned start dates for trials not yet open
- So the dashboard must mark the latest years as incomplete

### Bugs and lessons
1. Typed 2025 instead of 2015 in the date filter → only 197 trials kept, no error.
   Found it by counting after each filter step and checking min(start_date).
   Lesson: check results against an independent count.
2. SQL quotes: 'single quotes' = text, "double quotes" = column names.
   "Ireland" made DuckDB look for a column called Ireland.
3. GROUP BY rule: every column in SELECT must be in GROUP BY or inside an
   aggregate like count(). SELECT phase ... GROUP BY status fails.

   ## Lab 4: Standardise sponsors, therapeutic areas and sites

### How it works
- Cleaning rules live in reference CSVs (reference/), not in code, so anyone can edit them
- build_db.py loads every CSV as a ref_ table before the SQL files run
- 02_enrich.sql builds int_trials (clean sponsor), int_trial_areas / int_primary_area, int_sites

### 4B: Sponsors (top after cleaning)
- University College Dublin 70 · MSD 60 · University College Cork 58 · RCSI 48 ·
  Bristol Myers Squibb 47 · AbbVie 40 · Trinity College Dublin 39 · University of Limerick 38 ·
  Roche 26 · University of Galway 26+
- Finding: Irish universities run more trials with Irish sites than most pharma companies
- Fixes needed: "University of Dublin, Trinity College" (different word order),
  "National University of Ireland, Galway, Ireland" (comma in the name)

### 4C: Therapeutic areas (primary area per trial)
- Query: SELECT primary_area, count(*) AS n FROM int_primary_area GROUP BY primary_area ORDER BY n DESC
- Results: ____
- "Other / not classified": ____ trials
- Check: 1,369 rows, 1,369 unique trials (one primary area each)

### 4D: Busiest Irish sites
1. St James's Hospital, Dublin 208
2. Beaumont Hospital, Dublin 191
3. St Vincent's University Hospital, Dublin 183
4. Cork University Hospital 162
5. Mater Misericordiae University Hospital, Dublin 156
6. University Hospital Galway 138
7. Tallaght University Hospital, Dublin 80
8. University Hospital Limerick 58
9. University Hospital Waterford 51
10. Children's Health Ireland 49
- Dublin dominates: 6 of the top 10 sites

### Finding: sponsors hide some site names
- Unmatched names include "Novartis Investigative Site" (20), "Research Site" (20),
  "GSK Investigational Site" (15) and 19 blank (NaN) names
- These are placeholders, not real hospitals, so they can't be standardised
- Atlantia Food Clinical Trials / Atlantia Clinical Trials (Cork) is a commercial
  trial site, not a hospital: worth noting as a local employer

### New SQL ideas
- LIKE 'X%' (starts with) and ILIKE '%x%' (contains, any case)
- Window function: row_number() OVER (PARTITION BY ... ORDER BY ...) to keep the best match
- LEFT JOIN keeps unmatched rows; coalesce(a, b) falls back to the original value
- min_by(value, priority) picks the value with the lowest priority
- CSV: a value containing a comma must be in double quotes

### Bugs and lessons
- Created "references" as a file inside src instead of a folder "reference" at the
  top level → the CSVs never loaded → "Table ref_sponsor_aliases does not exist".
  Lesson: check the "loaded ..." lines print before trusting the run.
- Typo: "conda active" instead of "conda activate".

## Lab 5: Marts and the dashboard page

### How it works
- 03_marts.sql builds one small "mart" table per chart (mart_trials, mart_summary,
  mart_yearly_phase, mart_sponsors, mart_areas, mart_sites, mart_hiring)
- build_db.py exports every mart_ table to data/marts/*.csv with DuckDB's COPY
  (the CSVs also open in Excel or Power BI)
- src/make_dashboard.py reads the CSVs, draws Plotly charts and writes docs/index.html
- Chart logic lives in SQL; Python only draws

### Headline numbers (mart_summary)
- 1,369 trials with an Irish site (2015 onwards)
- 492 active right now
- 444 sponsors in total, 220 with at least one active trial
- 57% industry-sponsored, 43% universities, hospitals and networks

### "Who's running trials now" (mart_hiring, top 5 by active trials)
                        sponsor  active_trials  started_last_24m
1                        MSD             35                 8
2                       RCSI             23                18
3       Bristol Myers Squibb             20                 7
4  University College Dublin             15                12
5                     AbbVie             15                 1

### Reviewer check (5C)
- Tiles match Lab 3 (1,369 / 492): ✓/✗
- Per-year chart totals match Lab 3 exercise (e): ✓/✗
- Top sponsors and sites match Lab 4: ✓/✗

### New SQL ideas
- count(*) FILTER (WHERE ...): several conditional counts in one query
- mode(x): the most common value (a sponsor's usual type and main area)
- HAVING: filters after GROUP BY (WHERE can't filter on a count)
- current_date - INTERVAL 24 MONTH: a date window that moves with today
- information_schema.tables: built-in list of all tables
- COPY table TO 'file.csv' (HEADER): export a table straight to CSV
- Site placeholders ("Research Site", "Novartis Investigative Site") removed with NOT ILIKE '%site'

### New Python ideas
- plotly.express: one line per interactive chart
- fig.to_html(include_plotlyjs="cdn" only on the first chart) keeps the page small
- f-string HTML: CSS braces must be doubled {{ }}

### Bugs and lessons
1. Typo t.tiles instead of t.title → "Table t does not have a column named tiles".
2. Typo int_trials_areas instead of int_trial_areas → "table does not exist".
3. Each SQL error stopped the file early, so later tables were never created and the
   export didn't run. That's why mart_hiring and data/marts "didn't exist" too.
   Lesson: fix the FIRST error, re-run, and read DuckDB's "Did you mean" hint.
   Before running, search the file for table names (e.g. "int_") to catch typos.

   ### Lab 5 review: therapeutic-area overcount
- Women's health showed 121 trials. Query showed all 121 came from the broad MeSH
  ancestor "Female Urogenital Diseases and Pregnancy Complications"; only 19 were true
  pregnancy-complication trials.
- Fix: reference/mesh_ignore.csv lists over-broad MeSH terms; int_trial_areas skips them.
  Narrower terms (Pregnancy Complications, Urogenital Diseases) still map correctly.
- After fix: Women's health ___ · Renal & urology ___
- Congenital & genetic check: ____ (kept / ignored, because ____)
- Lesson: contains-matching (ILIKE '%x%') can match umbrella terms that merely include
  the word. Always check which raw values feed a category before trusting the chart.

### Lab 6
  - CTIS search results have no start date. Using decisionDateOverall (authorisation date) as a stand-in.
  Trials usually start a few months after authorisation.
  - First CTIS download stopped at 10,000 of 13,021 trials (page 100 of 131), so ~3,000
  trials were never checked. Kept 388 Irish trials from the first 10,000.
- Likely cause: a 10,000-result paging limit (common in search systems). Tested with
  probe_ctis.py before fixing.
- Lesson: compare "scanned" with the API's own totalRecords. A run can finish with
  no error and still be incomplete.

  ### CTIS status codes (decoded 14 Dec 2026)
- Looked up one example trial per code on euclinicaltrials.eu, reading Ireland's row
- 2 Authorised, recruitment pending · 3 Authorised, recruiting · 4 Ongoing, recruiting
  · 5 Ongoing, recruitment ended · 6 Temporarily halted · 8 Ended · 11 Not authorised
- Grouped to match ClinicalTrials.gov: 2–5 Active, 6 & 11 Stopped, 8 Completed
- Caveat: CTIS "Ended" includes early terminations (example ended by "Sponsor Decision"),
  so CTIS "Completed" is slightly overstated vs ClinicalTrials.gov
- Based on one example per code; consistent with each trial's Irish status


### Lab 6E checks (all passed)
- Phases: 319/96/30/27/16/14 = 502, none unmapped
- Status: Active 312, Completed 184, Stopped 6, no Unknown
- Dates: none missing, 2022-04-27 to 2026-12-02 (CTIS only covers ~2022 onwards)
- Sponsor type: multi-sponsor trials list several types joined by commas;
  classified on the FIRST type (assumed primary sponsor) to match
  ClinicalTrials.gov's lead-sponsor logic → Industry 399, Academic/other 103
- Finding: CTIS is 79% industry vs 57% on ClinicalTrials.gov, because the
  EU CTR covers medicinal products only (no device/behavioural studies)

  ## Lab 6: CTIS and merging registries
### Lab 6F: merge via EU CT number
- 254 of 3,172 ClinicalTrials.gov records list an EU CT number (regex 20YY-5NNNNN-NN)
- Matched on the first 14 characters, because the -00/-01 suffix is often missing
- NOT EXISTS, not NOT IN: most eu_key values are NULL, and NOT IN + NULL returns nothing
- Duplicate found: NCT05665595 (KEYVIBE-010) matched two CTIS records,
  2022-501417-31-00 (stopped) and -01 (resubmission, completed).
  Fixed with QUALIFY: keep the latest submission per trial → 501 CTIS trials
- Result: ClinicalTrials.gov only 1,151 · Both 218 · CTIS only 283
- Caveats: "CTIS only" = not linked (the sponsor didn't cite the EU number), so true
  overlap is larger; CTIS started in 2022, so compare since-2023 counts only

  ## Lab 7: Tests, publishing, refresh
### 7A Tests
- 8 pytest checks turn my manual count checks into code (counts, uniqueness,
  status/phase mapping, merge integrity, marts exported)
- Broke a test on purpose (1000 → 5000) to confirm it can fail
### 7B Published
- GitHub Pages from /docs on main: https://mihir2728.github.io/ireland-clinical-trials-tracker/
### 7C Auto-refresh
- GitHub Actions workflow runs every Monday: fetch → build → pytest → dashboard → push
- Tests act as a gate: a failed check stops the run, so bad data is never published
- Manual "Run workflow" button (workflow_dispatch) used to test it