-- =============================================================================
-- 0012_catalogue.sql — the catalogue columns 0005 left empty
--
-- org.kpi is THE catalogue (rule 1) and the catalogue is data (rule 2), so this
-- is UPDATE statements and not code. Three columns existed unpopulated, and the
-- KPI-detail screen reads them to answer "where does this number come from and
-- what would I have to look at to check it":
--
--   result_type    which record family feeds the indicator — the same
--                  vocabulary as kpi.contribution_record.result_type, so a
--                  drill-down and its catalogue entry name the family
--                  identically
--   dedup_key      the entity key the figure is deduplicated by. For a
--                  count_distinct this is the whole method; for a percentage it
--                  is what one row of the denominator is. Rule 3 lives here:
--                  every roll-up goes back to this key and never to a value
--   evidence_type  what a reviewer would ask to see, and the column that holds
--                  the reference to it
--
-- Each is stated once, against the definition already in org.kpi.definition, so
-- the two cannot disagree. Written idempotently in 0005's idiom.
--
-- NOT populated here: owner_program_id. Which programme owns an indicator is a
-- fact about how IITA is organised, not one derivable from the warehouse — all
-- programmes report against all of these — so filling it in would be inventing
-- reference data. It stays NULL until DRMU names the owners, in keeping with
-- the `validation_status = unverified` convention on seed/reference.
-- =============================================================================

-- The record family. Names match kpi.contribution_record.result_type where a
-- contribution builder exists (KPI 6, 8, 18), so the drill-down and the
-- catalogue agree; the rest name their source table's family in the same style.
UPDATE org.kpi SET result_type = v.result_type
FROM (VALUES
  ('KPI 1','publication'), ('KPI 2','publication'), ('KPI 3','publication'),
  ('KPI 4','student_enrolment'), ('KPI 4a','student_enrolment'),
  ('KPI 5','thesis'), ('KPI 5a','thesis'),
  ('KPI 6','kobo_submission'), ('KPI 6a','kobo_submission'), ('KPI 12s','kobo_submission'),
  ('KPI 7','training_attendance'), ('KPI 7a','training_attendance'),
  ('KPI 8','variety_release'),
  ('KPI 9','genetic_gain'),
  ('KPI 10','genebank_assessment'),
  ('KPI 11','catalogued_innovation'), ('KPI 12','innovation_adoption'),
  ('KPI 13','collaboration'), ('KPI 14','collaboration'),
  ('KPI 15','engagement'), ('KPI 16','engagement'), ('KPI 17','engagement'),
  ('KPI 18','proposal'), ('KPI 19','proposal'), ('KPI 20','proposal')
) AS v(kpi_id, result_type)
WHERE org.kpi.kpi_id = v.kpi_id AND org.kpi.result_type IS DISTINCT FROM v.result_type;

-- The entity key. For the count_distinct family this is the dedup; for the sum
-- and percentage families it is what one countable row is, which is what stops
-- a re-reported record being counted twice.
UPDATE org.kpi SET dedup_key = v.dedup_key
FROM (VALUES
  ('KPI 1','pub.record.doi'), ('KPI 2','pub.record.doi'), ('KPI 3','pub.record.doi'),
  ('KPI 4','feed.student.source_record_id'), ('KPI 4a','feed.student.source_record_id'),
  ('KPI 5','feed.student.source_record_id'), ('KPI 5a','feed.student.source_record_id'),
  ('KPI 6','kobo.submission.rsp_key'), ('KPI 6a','kobo.submission.rsp_key'),
  ('KPI 12s','kobo.submission.rsp_key'),
  ('KPI 7','feed.training_attendance.attendee_hash'),
  ('KPI 7a','feed.training_attendance.attendee_hash'),
  ('KPI 8','feed.variety_release.variety_id'),
  ('KPI 9','feed.genetic_gain.source_record_id'),
  ('KPI 10','feed.genebank_assessment.source_record_id'),
  ('KPI 11','feed.taat_catalogue.innovation_id'),
  ('KPI 12','feed.innovation_adoption.innovation_id'),
  ('KPI 13','feed.collaboration.partner_org_id'),
  ('KPI 14','feed.collaboration.source_record_id'),
  ('KPI 15','feed.engagement.source_record_id'),
  ('KPI 16','feed.engagement.source_record_id'),
  ('KPI 17','feed.engagement.event_id'),
  ('KPI 18','feed.proposal.source_record_id'),
  ('KPI 19','feed.proposal.source_record_id'),
  ('KPI 20','feed.proposal.source_record_id')
) AS v(kpi_id, dedup_key)
WHERE org.kpi.kpi_id = v.kpi_id AND org.kpi.dedup_key IS DISTINCT FROM v.dedup_key;

-- What a reviewer would ask to see. The second value names the column that
-- holds the reference, so "show me the evidence" is a lookup and not a hunt.
UPDATE org.kpi SET evidence_type = v.evidence_type,
                   calculation_rule = coalesce(org.kpi.calculation_rule, org.kpi.definition)
FROM (VALUES
  ('KPI 1','publication_doi'), ('KPI 2','publication_doi'), ('KPI 3','publication_doi'),
  ('KPI 4','document'), ('KPI 4a','document'),
  ('KPI 5','thesis_record'), ('KPI 5a','thesis_record'),
  ('KPI 6','kobo_submission'), ('KPI 6a','kobo_submission'), ('KPI 12s','kobo_submission'),
  ('KPI 7','document'), ('KPI 7a','document'),
  ('KPI 8','gazette_notice'),
  ('KPI 9','document'), ('KPI 10','document'),
  ('KPI 11','document'), ('KPI 12','document'),
  ('KPI 13','document'), ('KPI 14','document'),
  ('KPI 15','document'), ('KPI 16','document'), ('KPI 17','document'),
  ('KPI 18','document'), ('KPI 19','document'), ('KPI 20','document')
) AS v(kpi_id, evidence_type)
WHERE org.kpi.kpi_id = v.kpi_id AND org.kpi.evidence_type IS DISTINCT FROM v.evidence_type;

-- Where the evidence reference actually lives, per family. One place to look.
ALTER TABLE org.kpi ADD COLUMN IF NOT EXISTS evidence_ref_column text;
UPDATE org.kpi SET evidence_ref_column = v.col
FROM (VALUES
  ('publication','pub.record.doi'),
  ('student_enrolment','feed.student.payload'),
  ('thesis','feed.student.thesis_ref'),
  ('kobo_submission','kobo.submission.sub_id'),
  ('training_attendance','feed.training_attendance.course_code'),
  ('variety_release','feed.variety_release.gazette_ref'),
  ('genetic_gain','feed.genetic_gain.report_ref'),
  ('genebank_assessment','feed.genebank_assessment.report_ref'),
  ('catalogued_innovation','feed.taat_catalogue.catalogue_url'),
  ('innovation_adoption','feed.innovation_adoption.agreement_ref'),
  ('collaboration','feed.collaboration.mou_ref'),
  ('engagement','feed.engagement.evidence_ref'),
  ('proposal','feed.proposal.source_record_id')
) AS v(result_type, col)
WHERE org.kpi.result_type = v.result_type AND org.kpi.evidence_ref_column IS DISTINCT FROM v.col;

-- Reporting frequency was 'quarterly' on all 25 by column default, which
-- migration 0011 makes demonstrably wrong for seven of them: a paper has a
-- publication year and no finer date, genetic gain is reported per year, a
-- compliance rate is a status rather than an event, and a collaboration is a
-- span. Those indicators have an annual figure and no quarterly one, so the
-- catalogue should say annual and the period picker should not offer a quarter
-- it cannot fill.
--
-- The seven are named rather than read off ssv.kpi_event: migrations run before
-- any data is loaded, and a view with no rows yet would make all 25 annual on a
-- fresh database and a different answer on a rerun. Which KPIs have a dated
-- event is a property of the view definitions, not of the rows in them;
-- test_d5_engine.py holds this list to ssv.kpi_event once data is there.
UPDATE org.kpi SET reporting_frequency =
  CASE WHEN kpi_id IN ('KPI 1','KPI 2','KPI 3','KPI 9','KPI 10','KPI 13','KPI 14')
       THEN 'annual' ELSE 'quarterly' END
WHERE reporting_frequency IS DISTINCT FROM
  CASE WHEN kpi_id IN ('KPI 1','KPI 2','KPI 3','KPI 9','KPI 10','KPI 13','KPI 14')
       THEN 'annual' ELSE 'quarterly' END;

-- kpi.definition is the API's name for the catalogue; it gains the new column at
-- the end, because CREATE OR REPLACE cannot renumber a view's columns and
-- dropping it would take mart.dim_kpi with it.
CREATE OR REPLACE VIEW kpi.definition AS
SELECT kpi_id, kpi_id AS code, parent_kpi_id, category, category_code, kpi_name AS name,
       unit, unit_type, agg_rule AS aggregation_method, source, result_type, dedup_key,
       filter_expr, numerator_expr, denominator_expr, weight_expr, evidence_type,
       owner_program_id, reporting_frequency, effective_from, effective_to,
       data_source, calculation_rule, definition, sort_order,
       evidence_ref_column
FROM org.kpi;

-- mart.dim_kpi is SELECT * over it, and a view's * is expanded when the view is
-- created (0009), so it gains the column only when it is replaced after this.
CREATE OR REPLACE VIEW mart.dim_kpi AS SELECT * FROM kpi.definition;
