-- 1. CTIS trials with cleaned sponsor names
CREATE OR REPLACE TABLE int_ctis_trials AS
WITH matched AS (
    SELECT c.*, a.parent,
           row_number() OVER (PARTITION BY c.ct_number
                              ORDER BY length(a.prefix) DESC NULLS LAST) AS rn
    FROM stg_ctis_trials c
    LEFT JOIN ref_sponsor_aliases a
           ON upper(c.sponsor) LIKE a.prefix || '%'
)
SELECT
    ct_number,
    left(ct_number, 14) AS eu_key,
    title,
    coalesce(parent, sponsor) AS sponsor_parent,
    CASE
        WHEN split_part(sponsor_type_raw, ',', 1) ILIKE '%pharma%'
          OR split_part(sponsor_type_raw, ',', 1) ILIKE '%industry%' THEN 'Industry'
        ELSE 'Academic, hospital & other'
    END AS sponsor_type,
    phase, status, start_year
FROM matched
WHERE rn = 1
QUALIFY row_number() OVER (PARTITION BY left(ct_number, 14)
                           ORDER BY ct_number DESC) = 1;

-- 2. ClinicalTrials.gov trials with their EU CT number
CREATE OR REPLACE TABLE int_ctgov_keyed AS
SELECT t.*, left(r.eu_ct, 14) AS eu_key
FROM int_trials t
LEFT JOIN raw_trials r USING (nct_id);

-- 3. One combined list: each trial counted once
CREATE OR REPLACE TABLE int_all_trials AS
SELECT
    g.nct_id AS trial_id,
    c.ct_number,
    CASE WHEN c.ct_number IS NOT NULL THEN 'Both'
         ELSE 'ClinicalTrials.gov only' END AS registry,
    g.title, g.sponsor, g.sponsor_type, g.phase, g.status, g.start_year
FROM int_ctgov_keyed g
LEFT JOIN int_ctis_trials c ON g.eu_key = c.eu_key
UNION ALL
SELECT
    c.ct_number, c.ct_number, 'CTIS only',
    c.title, c.sponsor_parent, c.sponsor_type, c.phase, c.status, c.start_year
FROM int_ctis_trials c
WHERE NOT EXISTS (
    SELECT 1 FROM int_ctgov_keyed g WHERE g.eu_key = c.eu_key
);

-- 4. Mart for the dashboard
CREATE OR REPLACE TABLE mart_registry AS
SELECT registry,
       count(*) AS trials,
       count(*) FILTER (WHERE status = 'Active') AS active,
       count(*) FILTER (WHERE start_year >= 2023) AS trials_since_2023
FROM int_all_trials
GROUP BY ALL
ORDER BY trials DESC;