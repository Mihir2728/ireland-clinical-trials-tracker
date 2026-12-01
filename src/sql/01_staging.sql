-- =============================================================
-- Lab 3: Staging. Clean and filter the raw tables.
-- =============================================================

-- Irish sites only. Exact match: "Northern Ireland" sites are listed under "UK", so they drop out here.
CREATE OR REPLACE TABLE stg_sites_ie AS
SELECT nct_id, trim(facility) AS facility, trim(city) AS city, site_status
FROM raw_sites
WHERE country = 'Ireland';

CREATE OR REPLACE TABLE stg_trials AS
WITH t AS (
    SELECT *,
        TRY_CAST(CASE WHEN length(start_date) = 7 THEN start_date || '-01'
        ELSE start_date END AS DATE) AS start_dt
        FROM raw_trials
)
SELECT
    nct_id,
    title,
    lead_sponsor,
    CASE WHEN sponsor_class = 'INDUSTRY' THEN 'Industry'
        ELSE 'Academic, hospital & other' END       AS sponsor_type,
    CASE WHEN phases = 'PHASE1|PHASE2' THEN 'Phase 1/2'
         WHEN phases = 'PHASE2|PHASE3' THEN 'Phase 2/3'
         WHEN phases IN ('EARLY_PHASE1', 'PHASE1') THEN 'Phase 1'
         WHEN phases = 'PHASE2' THEN 'Phase 2'
         WHEN phases = 'PHASE3' THEN 'Phase 3'
         WHEN phases = 'PHASE4' THEN 'Phase 4'
         WHEN phases = 'NA' THEN 'No phase (device/other)'
         ELSE 'Not reported' END                    AS phase,
    CASE WHEN overall_status IN ('RECRUITING', 'NOT_YET_RECRUITING',
                                 'ENROLLING_BY_INVITATION', 'ACTIVE_NOT_RECRUITING')
              THEN 'Active'
         WHEN overall_status = 'COMPLETED' THEN 'Completed'
         WHEN overall_status IN ('TERMINATED', 'WITHDRAWN', 'SUSPENDED')
              THEN 'Stopped'
         ELSE 'Unknown' END                                AS status,
    start_dt AS start_date,
    year(start_dt) AS start_year
FROM t
WHERE study_type = 'INTERVENTIONAL'
    AND start_dt >= DATE '2015-01-01'
    AND nct_id IN (SELECT nct_id FROM stg_sites_ie);   