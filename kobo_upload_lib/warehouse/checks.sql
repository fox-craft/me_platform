-- =============================================================================
-- checks.sql — data-quality and coverage checks for the multi-form test
-- Run after: schema.sql, views.sql, crosswalk load, and a sync.
--
-- Load the crosswalk first (refresh after every crosswalk change):
--   TRUNCATE ssv.crosswalk;
--   \copy ssv.crosswalk FROM 'crosswalk.csv' WITH (FORMAT csv, HEADER true)
-- =============================================================================

-- 1. UNMAPPED PATHS -----------------------------------------------------------
-- Every path each form actually submitted that the crosswalk does not know.
-- In the three-form exercise this should list EXACTLY two things:
--   * TPL-B's planted defect  (use/use_frequency — wrong name for use_freq)
--   * TPL-A's new concept     (use/use_voice_notes — candidate for a later vocabulary version; not in v1.2)
-- Anything else appearing here is real drift to investigate.
SELECT a.survey_code,
       l.kobo_path,
       count(*)                AS submissions_carrying_it,
       min(l.raw_value)        AS example_value
FROM ssv.answers_long l
JOIN kobo.asset a USING (asset_uid)
LEFT JOIN ssv.crosswalk c
       ON c.kobo_path = l.kobo_path OR c.repeat_group = l.kobo_path
WHERE c.kobo_path IS NULL
GROUP BY 1, 2
ORDER BY 1, 2;

-- 2. COVERAGE MATRIX ----------------------------------------------------------
-- Which crosswalk variable is populated in which form (and how often).
-- NULL-heavy cells are expected: a form only carries its own modules.
SELECT c.module, c.variable, a.survey_code,
       count(l.raw_value) AS n_answers
FROM ssv.crosswalk c
CROSS JOIN kobo.asset a
LEFT JOIN ssv.answers_long l
       ON l.kobo_path = c.kobo_path AND l.asset_uid = a.asset_uid
WHERE c.repeat_group IS NULL OR c.repeat_group = ''
GROUP BY 1, 2, 3
HAVING count(l.raw_value) > 0
ORDER BY 1, 2, 3;

-- 3. THE STANDARDIZATION PAYOFF ----------------------------------------------
-- Same construct, same name, three different questionnaires, one query.
SELECT survey_code,
       count(per_useful_ext)          AS n,
       round(avg(per_useful_ext), 2)  AS avg_usefulness_s4
FROM ssv.v_per
GROUP BY 1 ORDER BY 1;

-- 4. SEX-DISAGGREGATED COUNT INTEGRITY (MON pattern) --------------------------
-- total = m + f must hold for every monitoring record that reports counts.
SELECT sub_id, mon_reg_total, mon_reg_m, mon_reg_f
FROM ssv.v_mon
WHERE (mon_reg_total IS NOT NULL OR mon_reg_m IS NOT NULL OR mon_reg_f IS NOT NULL)
  AND coalesce(mon_reg_total, -1) <> coalesce(mon_reg_m, 0) + coalesce(mon_reg_f, 0);
-- (expect zero rows)

-- 5. CONSENT SPINE ACROSS MODES -----------------------------------------------
-- Research forms have true/false; the monitoring form (consent-waived
-- administrative mode) has NULL. All three should appear.
SELECT a.survey_code, s.consent, count(*)
FROM kobo.submission s JOIN kobo.asset a USING (asset_uid)
GROUP BY 1, 2 ORDER BY 1, 2;

-- 6. REPEAT-GROUP CHILD VIEWS -------------------------------------------------
-- Two different repeat shapes from two different forms coexist.
SELECT 'net_alters' AS repeat_grp, count(*) AS rows FROM ssv.v_net_net_alters
UNION ALL
SELECT 'frm_livestock', count(*) FROM ssv.v_frm_frm_livestock;

-- Alter-count integrity: rows in the child view = sum of the gate integer.
SELECT (SELECT coalesce(sum(net_gen_n), 0) FROM ssv.v_net)  AS declared_alters,
       (SELECT count(*) FROM ssv.v_net_net_alters)          AS alter_rows;

-- 7. KPI DRILL-DOWN VIA kpi_map -----------------------------------------------
-- KPI 12 ('innovations taken on'): which mapped variables have live data,
-- per form — the traceable link from KPI to source records.
SELECT m.kpi_id, m.relationship, m.variable, a.survey_code,
       count(l.raw_value) AS n_source_answers
FROM ssv.kpi_map m
JOIN ssv.crosswalk c ON c.variable = m.variable
JOIN ssv.answers_long l ON l.kobo_path = c.kobo_path
JOIN kobo.asset a USING (asset_uid)
WHERE m.kpi_id = 'KPI 12'
GROUP BY 1, 2, 3, 4 ORDER BY 3, 4;

-- KPI 6a style: female share among distinct supported respondents,
-- recomputed from numerator/denominator (never averaged).
SELECT round(100.0 * count(DISTINCT rsp_key) FILTER (WHERE rsp_sex = 'female')
             / nullif(count(DISTINCT rsp_key), 0), 1) AS pct_female
FROM kobo.submission
WHERE consent AND rsp_key IS NOT NULL;

-- 8. CORE-FIELD GAPS ----------------------------------------------------------
-- Forms whose records drop out of the KPIs, or out of their breakdowns, because
-- a core field is missing (see ssv.core_gaps in schema.sql). Expect zero rows.
-- Records sent before a form gained the field stay listed until they are
-- corrected or removed; a form that skips a field on purpose shows it under
-- 'exempt' instead.
SELECT survey_code, submissions, no_respondent_id, no_region, no_sex, no_consent, exempt
FROM ssv.core_gaps
WHERE no_respondent_id + no_region + no_sex + no_consent > 0
ORDER BY survey_code;
