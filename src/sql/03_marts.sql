-- Lab 5: marts. One small table per chart. Exported to csv.

-- The full cleaned trial list: one row per trial
CREATE OR REPLACE TABLE mart_trials AS
SELECT t.nct_id, t.title, t.sponsor, t.sponsor_type, t.phase, t.status, t.start_date, t.start_year, p.primary_area, 'https://clinicaltrials.gov/study/' || t.nct_id AS url
FROM int_trials t
JOIN int_primary_area p USING (nct_id);

-- Headline numbers for the titles at the top
CREATE OR REPLACE TABLE mart_summary AS
SELECT count(*)                                     AS trials,
       count(*) FILTER (WHERE status = 'Active')    AS active_trials,
       count(DISTINCT sponsor)                      AS sponsors,
       count(DISTINCT sponsor) FILTER (WHERE status = 'Active') AS active_sponsors,
       round(100.0 * count(*) FILTER (WHERE sponsor_type = 'Industry') / count(*)) AS pct_industry
FROM mart_trials;

-- Chart 1: trials started per year, by phase
CREATE OR REPLACE TABLE mart_yearly_phase AS
SELECT start_year, phase, count(*) AS trials
FROM mart_trials
GROUP BY ALL
ORDER BY start_year, phase;

-- Chart 2: sponsors
CREATE OR REPLACE TABLE mart_sponsors AS
SELECT sponsor,
        mode(sponsor_type)                          AS sponsor_type,
        count(*)                                    AS trials,
        count(*) FILTER (WHERE status = 'Active')   AS active_trials,
        mode(primary_area)                          AS main_area
FROM mart_trials
GROUP BY sponsor
ORDER BY trials DESC;

-- Chart 3: therapeutic areas (a trial counts once in every area it covers)
CREATE OR REPLACE TABLE mart_areas AS
SELECT area,
        count(DISTINCT nct_id) AS trials,
        round(100.0 * count(DISTINCT nct_id) / (SELECT count(*) FROM mart_trials)) AS pct_of_trials
FROM int_trial_areas
GROUP BY area
ORDER BY trials DESC;

-- Chart 4: busiest sites. Placeholder names like "Research Site" or
-- "Novartis Investigative Site" all end in "Site", so leave them out.
CREATE OR REPLACE TABLE mart_sites AS
SELECT s.site,
       any_value(s.city)                                        AS city,
       count(DISTINCT s.nct_id)                                 AS trials,
       count(DISTINCT s.nct_id) FILTER (WHERE t.status = 'Active') AS active_trials
FROM int_sites s
JOIN mart_trials t USING (nct_id)
WHERE s.site IS NOT NULL
  AND s.site NOT ILIKE '%site'
GROUP BY s.site
ORDER BY trials DESC;

-- Table: sponsors with at least one active trial, the "who's hiring" list
CREATE OR REPLACE TABLE mart_hiring AS
SELECT sponsor,
       mode(sponsor_type)                                            AS sponsor_type,
       count(*) FILTER (WHERE status = 'Active')                     AS active_trials,
       count(*) FILTER (WHERE start_date >= current_date - INTERVAL 24 MONTH) AS started_last_24m,
       max(start_date)                                               AS latest_start,
       mode(primary_area)                                            AS main_area
FROM mart_trials
GROUP BY sponsor
HAVING count(*) FILTER (WHERE status = 'Active') > 0
ORDER BY active_trials DESC, started_last_24m DESC;


