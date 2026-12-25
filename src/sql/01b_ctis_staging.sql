CREATE OR REPLACE TABLE stg_ctis_trials AS
SELECT
    t.ct_number,
    t.title,
    t.sponsor,
    t.sponsor_type AS sponsor_type_raw,
    CASE
        WHEN t.trial_phase ILIKE '%Phase I and Phase II%'   THEN 'Phase 1/2'
        WHEN t.trial_phase ILIKE '%Phase II and Phase III%' THEN 'Phase 2/3'
        WHEN t.trial_phase ILIKE '%Phase III and Phase IV%' THEN 'Phase 3'
        WHEN t.trial_phase ILIKE '%(Phase IV)%'  THEN 'Phase 4'
        WHEN t.trial_phase ILIKE '%(Phase III)%' THEN 'Phase 3'
        WHEN t.trial_phase ILIKE '%(Phase II)%'  THEN 'Phase 2'
        WHEN t.trial_phase ILIKE '%(Phase I)%'   THEN 'Phase 1'
        ELSE 'Not reported'
    END AS phase,
    t.ie_status_code,
    s.status_text AS ie_status_text,
    coalesce(s.status, 'Unknown') AS status,
    TRY_STRPTIME(t.decision_date, '%d/%m/%Y')::DATE AS start_date,
    year(TRY_STRPTIME(t.decision_date, '%d/%m/%Y')) AS start_year
FROM raw_ctis_trials t
LEFT JOIN ref_ctis_status_codes s
       ON t.ie_status_code = s.code;