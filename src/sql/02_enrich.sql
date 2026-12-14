-- Lab 4: enrich. Standardise sponsor names, therapeutic areas and sites.

-- 4B: sponsor names. If several prefixes match, the longest one wins
CREATE OR REPLACE TABLE int_trials AS
WITH alias AS (
    SELECT t.nct_id, a.parent,
        row_number() OVER (PARTITION BY t.nct_id ORDER BY length(a.prefix) DESC) AS rn
    From stg_trials t
    JOIN ref_sponsor_aliases a
        ON upper(t.lead_sponsor) LIKE upper(a.prefix) || '%'
)
SELECT t.*,
        coalesce(a.parent, t.lead_sponsor) AS sponsor
FROM stg_trials t
LEFT JOIN alias a ON a.nct_id = t.nct_id AND a.rn = 1;

-- 4C: therapeutic areas. Every area each trial matches.
CREATE OR REPLACE TABLE int_trial_areas AS
SELECT DISTINCT m.nct_id, r.area, r.priority
FROM raw_mesh m
JOIN ref_therapeutic_areas r ON m.term ILIKE '%' || r.pattern || '%'
WHERE m.nct_id IN (SELECT nct_id FROM stg_trials)
    AND m.term NOT IN (SELECT term FROM ref_mesh_ignore);

-- One primary area per trial: the matching area with the lowest priority number.
CREATE OR REPLACE TABLE int_primary_area AS
SELECT t.nct_id,
       coalesce(min_by(a.area, a.priority), 'Other / not classified') AS primary_area
FROM stg_trials t
LEFT JOIN int_trial_areas a USING (nct_id)
GROUP BY t.nct_id;

-- 4D: hospital names. Remove dots and apostrophes, uppercase,
-- then match against the alias patterns.
CREATE OR REPLACE TABLE int_sites AS
WITH s AS (
    SELECT nct_id, facility, city,
           upper(regexp_replace(coalesce(facility, ''), '[.'']', '', 'g')) AS clean
    FROM stg_sites_ie
    WHERE nct_id IN (SELECT nct_id FROM stg_trials)
), m AS (
    SELECT s.*, a.site AS alias_site, a.city AS alias_city,
           row_number() OVER (PARTITION BY s.nct_id, s.facility
                              ORDER BY a.priority) AS rn
    FROM s
    LEFT JOIN ref_site_aliases a ON s.clean LIKE '%' || a.pattern || '%'
)
SELECT DISTINCT nct_id,
       coalesce(alias_site, facility) AS site,
       coalesce(alias_city, city)     AS city,
       alias_site IS NOT NULL         AS matched
FROM m
WHERE rn = 1;