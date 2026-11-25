# KPI Dashboard Database — Team Runbook

A guided, hands-on walkthrough of the dashboard database, from a raw
submission's JSON to a traffic-lit institutional KPI. Work top to bottom in a
`psql` session (60–90 minutes); every query is self-contained and was verified
against the demo dataset. Each step says **what to run**, **what you should
see**, and **why it matters**.

Prerequisites: a database with `schema.sql`, `../vocabulary/v1.2/views.sql` (or `views.sql`), and `org_schema.sql`
applied and `generate_dashboard_dataset.py` run (~16k submissions, 4 programs,
18 projects, 2020–2024). Connect with `psql "$PG_DSN"`.

---

## Part 0 — Orientation

**Run:**

```sql
\dn                          -- schemas: kobo (raw), ssv (vocabulary), org (hierarchy/KPI)
\dt kobo.*                   -- asset, asset_version, submission, sync_state
\dt org.*                    -- program, project, kpi, kpi_target, admin_metrics
\dv ssv.*                    -- the view layer

SELECT count(*) AS submissions FROM kobo.submission;
SELECT count(*) AS programs FROM org.program;
SELECT count(*) AS projects FROM org.project;
```

**You should see:** ~16,000+ submissions, 4 programs, 18 projects.

**Why it matters:** three schemas, three responsibilities. `kobo` holds what
the field sent, untouched. `ssv` interprets it. `org` says who owns it and
what it means for reporting. Nothing in `ssv` or `org` can change what is in
`kobo` — that separation is the audit guarantee.

---

## Part 1 — The raw layer (what the field actually sent)

**Run:**

```sql
SELECT jsonb_pretty(data) FROM kobo.submission WHERE asset_uid LIKE 'aSYN%' LIMIT 1;
```

**You should see:** one interview as flat slash-keyed JSON —
`"rsp/rsp_sex": "female"`, `"use/use_freq": "2"`, multi-selects as
space-separated strings (`"kno_tool_aware": "helpline chatbot app"`), Kobo
metadata keys (`_id`, `_submission_time`, `__version__`).

**Then look at the spine** — the handful of generated columns extracted from
that JSON for indexing and filtering:

```sql
SELECT sub_id, submitted_at, consent, adm2, rsp_key, rsp_sex, study_arm
FROM kobo.submission LIMIT 8;
```

**Why it matters:** every number the dashboard will ever show must trace back
to rows like this. The raw JSON is never edited; corrections are made in the
view layer. If a figure ever looks wrong, this is where the investigation
ends — at what the respondent's record actually says.

---

## Part 2 — The vocabulary layer (interpretation without modification)

**Run:**

```sql
-- typed module view: reserved codes (−98 refused / −99 don't know) become
-- NULL for analysis, with the code preserved in a _code companion
SELECT sub_id, rsp_age, rsp_age_code FROM ssv.v_rsp
WHERE rsp_age_code IS NOT NULL LIMIT 5;

-- multi-selects become arrays
SELECT sub_id, kno_tool_aware FROM ssv.v_kno LIMIT 5;

-- the generic long format: everything one respondent answered
SELECT kobo_path, raw_value FROM ssv.answers_long
WHERE rsp_key = (SELECT rsp_key FROM kobo.submission
                 WHERE asset_uid LIKE 'aSYN%' AND rsp_key IS NOT NULL LIMIT 1)
LIMIT 15;
```

**You should see:** ages that are NULL where the code column shows −98/−99;
`{helpline,chatbot,app}`-style arrays; and a key–value dump of one interview.

**Why it matters:** analysts query canonical names (`rsp_age`, `use_freq`)
and never touch JSON. Refusals cannot contaminate an average, yet remain
auditable. These views are *generated from the crosswalk* — when the
vocabulary grows, the views regenerate; the table never changes.
A module view holds only the submissions that use the module, so
`SELECT count(*) FROM ssv.v_rsp` counts records with respondent questions, not
every record; KPI years come from `interviewed_at` (when the interview took
place), not `submitted_at` (when it was uploaded).

---

## Part 3 — The hierarchy (who owns what)

**Run:**

```sql
SELECT * FROM org.program;
SELECT program_id, project_id, name, start_year, end_year
FROM org.project ORDER BY 1, 2;

-- the link that puts every submission into the hierarchy
SELECT a.asset_uid, a.project_id, p.program_id
FROM kobo.asset a JOIN org.project p USING (project_id) LIMIT 6;

-- data volume per project-year
SELECT p.program_id, p.project_id,
       extract(year FROM s.interviewed_at)::int AS year, count(*) AS n
FROM kobo.submission s
JOIN kobo.asset a USING (asset_uid)
JOIN org.project p ON p.project_id = a.project_id
GROUP BY 1, 2, 3 ORDER BY 1, 2, 3;
```

**You should see:** 4 programs (DEX, CSC, LVC, RES), 18 projects with
staggered lifespans, and 150–450 submissions per project-year.

**Why it matters:** the entire hierarchy hangs on ONE column —
`kobo.asset.project_id`. A form belongs to a project, so its submissions
belong to a project, a program, and the institution, automatically. Assets
with a NULL project (the PoC test forms) are simply invisible to KPI views.

---

## Part 4 — The KPI layer

**Run:**

```sql
-- the registry: every KPI with its aggregation rule and data source
SELECT kpi_id, kpi_name, agg_rule, source FROM org.kpi ORDER BY kpi_id;

-- the executive view: all KPIs, institution level, 2024
SELECT category, kpi_id, value, target, status
FROM ssv.kpi_dashboard
WHERE level = 'institution' AND year = 2024
ORDER BY category, kpi_id;

-- drill one KPI down the hierarchy
SELECT level, coalesce(project, program, 'INSTITUTION') AS entity, value::int
FROM ssv.kpi_dashboard
WHERE kpi_id = 'KPI 12' AND year = 2024
ORDER BY level DESC, value DESC;

-- a trend with traffic lights
SELECT year, value::int, target, status
FROM ssv.kpi_dashboard
WHERE kpi_id = 'KPI 12' AND level = 'institution' ORDER BY year;
```

**You should see:** ~25 KPI rows at institution level; the drill-down
splitting one number into programs and projects; adoption rising 2020→2024
with status moving `off_track → at_risk → on_track` as it crosses targets.

**Why it matters:** `ssv.kpi_dashboard` is the ONE query surface a front-end
needs — category, KPI, level, entity, year, value, target, status. Note in
the registry that KPIs 6/6a/12 carry stated demo proxies in `definition`;
real definitions await MELIA validation.

---

## Part 5 — The deduplication story (the most important part)

The most dangerous dashboard mistake is silently double-counting people —
dangerous because the wrong number looks plausible. Three queries, run in
order, show why this model cannot make that mistake.

**Act 1 — the mechanism.** Respondent keys are stable across years (a
partial panel), so the database can tell people apart and recognize them:

```sql
WITH first_seen AS (
  SELECT a.project_id, s.rsp_key,
         min(extract(year FROM s.interviewed_at))::int AS cohort_year
  FROM kobo.submission s JOIN kobo.asset a USING (asset_uid)
  WHERE a.project_id IS NOT NULL GROUP BY 1, 2)
SELECT a.project_id, extract(year FROM s.interviewed_at)::int AS year,
       count(DISTINCT s.rsp_key) FILTER
         (WHERE f.cohort_year = extract(year FROM s.interviewed_at)) AS new_respondents,
       count(DISTINCT s.rsp_key) FILTER
         (WHERE f.cohort_year < extract(year FROM s.interviewed_at)) AS returning
FROM kobo.submission s
JOIN kobo.asset a USING (asset_uid)
JOIN first_seen f ON f.project_id = a.project_id AND f.rsp_key = s.rsp_key
WHERE a.project_id LIKE 'DEX%'
GROUP BY 1, 2 ORDER BY 1, 2;
```

*You should see:* each project-year splitting into new vs returning people.

**Act 2 — named individuals.** Some people participate in TWO projects of
the same program (~6% by design). Here they are, by key:

```sql
SELECT p.program_id, s.rsp_key, array_agg(DISTINCT p.project_id) AS projects
FROM kobo.submission s
JOIN kobo.asset a USING (asset_uid)
JOIN org.project p ON p.project_id = a.project_id
GROUP BY 1, 2 HAVING count(DISTINCT p.project_id) > 1
LIMIT 10;
```

*You should see:* keys like `DEX-X-00123` listed against two project IDs.

**Act 3 — the aggregate consequence.** For exactly those people, summing
project counts overstates the program total; the model's program-level
`COUNT(DISTINCT rsp_key)` counts each person once:

```sql
SELECT s.program_id, s.year,
       sum(s.value) FILTER (WHERE s.level = 'project')::int AS sum_of_projects,
       max(s.value) FILTER (WHERE s.level = 'program')::int AS program_distinct
FROM ssv.kpi_survey_values s
WHERE s.kpi_id = 'KPI 6' AND s.program_id IS NOT NULL
GROUP BY 1, 2
HAVING sum(s.value) FILTER (WHERE s.level = 'project')
     > max(s.value) FILTER (WHERE s.level = 'program')
ORDER BY 1, 2;
```

*You should see:* rows where `sum_of_projects > program_distinct` — the gap
is the double-counted people from Act 2.

**The rule to internalize:** every level's number comes from
`ssv.kpi_dashboard` *at that level*. A front-end must NEVER compute a program
total by summing the project cards it happens to be displaying — that number
is wrong by construction whenever people span projects.

---

## Part 6 — Percentage discipline

Percentages have the same trap: averaging per-project percentages weights a
50-person project the same as a 400-person one. The model recomputes shares
from numerator and denominator at every level.

**Run:**

```sql
SELECT
  (SELECT round(avg(value), 1) FROM ssv.kpi_survey_values
    WHERE kpi_id = 'KPI 6a' AND level = 'project'
      AND program_id = 'DEX' AND year = 2024)  AS naive_avg_of_project_pcts,
  (SELECT value FROM ssv.kpi_survey_values
    WHERE kpi_id = 'KPI 6a' AND level = 'program'
      AND program_id = 'DEX' AND year = 2024)  AS recomputed_program_pct;
```

**You should see:** two different numbers (in the demo data the gap is small
because project sizes are similar — with real projects of very different
sizes it grows). Only the recomputed one is correct; the dashboard view
carries numerator and denominator on every percentage row so it is always
auditable:

```sql
SELECT year, numerator::int AS female, denominator::int AS total, value, target, status
FROM ssv.kpi_dashboard
WHERE kpi_id = 'KPI 6a' AND level = 'institution' ORDER BY year;
```

---

## Part 7 — Survey vs administrative KPIs

**Run:**

```sql
-- where each KPI's numbers come from
SELECT source, count(DISTINCT kpi_id) FROM org.kpi GROUP BY 1;

-- admin records (mock): program-owned, rolled up by each KPI's rule
SELECT * FROM org.admin_metrics WHERE kpi_id = 'KPI 4a' AND year = 2023;
SELECT level, coalesce(program_id, 'ALL') AS entity, numerator, denominator, value
FROM ssv.kpi_admin_values WHERE kpi_id = 'KPI 4a' AND year = 2023 ORDER BY level;

-- and the crosswalk link from KPI to survey variables (the drill-down path)
SELECT kpi_id, relationship, variable, note FROM ssv.kpi_map ORDER BY kpi_id;
```

**Why it matters:** survey-derived KPIs (6, 6a, 12) are computed from
respondent rows; administrative KPIs (publications, theses, partnerships)
come from `org.admin_metrics` — mock records today, real registries later.
The dashboard view unions both, so the front-end never cares which is which,
but the team should: only survey KPIs have per-respondent drill-down.

---

## Part 8 — Explore, then break and rebuild

- Run `dashboard_queries.sql` (nine core demonstrations, including
  underperformer detection — find the deliberately declining project) and
  `exploration_queries.sql` (seven analytical patterns: sex disaggregation,
  arms, panel behavior, cumulative reach).
- Try a what-if: insert a target into `org.kpi_target` for a program you
  choose and watch `status` appear on that row of `ssv.kpi_dashboard`.
- When done experimenting, the whole synthetic dataset resets cleanly:

```bash
python3 generate_dashboard_dataset.py --wipe   # remove all SYN- data
python3 generate_dashboard_dataset.py          # regenerate (fixed seed:
                                               # identical data every time)
```

**Planted findings to hunt for** (all injected by the generator — finding
them proves you can read the data): one program lags the others; one project
declines year over year; adoption trends upward everywhere else; ~6% of each
program's respondents span two projects; ~4% of interviews are consent
refusals and are excluded from every KPI.

---

## The five rules this database enforces

1. Raw submissions are never edited; all interpretation lives in views.
2. Analysts use canonical variable names; nobody queries JSON paths by hand.
3. Every KPI number is computed at its own level from respondent-level rows —
   never by summing or averaging lower-level numbers.
4. Percentages always travel with their numerator and denominator.
5. A KPI figure without a drill-down path to source records is not a figure —
   it is a claim.
