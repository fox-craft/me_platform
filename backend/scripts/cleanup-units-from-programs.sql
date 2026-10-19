-- Moves IITA's organisational units out of the programs, run once in a SQL console (PostgreSQL).
--
-- The synthetic data process added these as programs; they are units of IITA, not programs:
--   CDO DRM GENEBANK NRM PH RCA SEED VCMA NH MECH FIAS GYSI FSA
-- This script
--   1. adds each unit as a sub entity of IITA (app_entity, type SERVICE_UNIT, parent = the PARENT entity),
--   2. permanently deletes the 13 programs and everything under them: their projects (every project
--      reports under exactly one program) and the projects' and programs' KPI links, outcomes, targets
--      and baselines, data logs, submissions, forms and collectors, activities and staff, partner links,
--      and users' program assignments.
-- KPIs, the other programs (BIOTECH, BREED, BREED-*) and their projects are untouched.
-- It is idempotent: a second run finds nothing to delete and adds no entity twice.
--
-- (SERVICE_UNIT needs the API build that has that entity type; start it once before running this, so the
-- type check on app_entity.type is relaxed.)
--
-- BEFORE YOU RUN IT take a backup, e.g.
--   docker exec medb pg_dump -U Monitoring -Fc monitoring > monitoring-before-unit-cleanup.dump
-- Run everything down to the "check" query, read its result, then COMMIT (or ROLLBACK).
-- It stops with an error, changing nothing, if a doomed project also reports under a program that stays.

BEGIN;

CREATE TEMP TABLE units ON COMMIT DROP AS
SELECT id, code, name
FROM program
WHERE code IN ('CDO', 'DRM', 'GENEBANK', 'NRM', 'PH', 'RCA', 'SEED', 'VCMA', 'NH', 'MECH', 'FIAS', 'GYSI', 'FSA');

-- projects that belong to those programs (through their KPI links, outcomes or data logs)
CREATE TEMP TABLE doomed_projects ON COMMIT DROP AS
SELECT p.id
FROM project p
WHERE EXISTS (SELECT 1 FROM project_kpi x WHERE x.project_id = p.id AND x.program_id IN (SELECT id FROM units))
   OR EXISTS (SELECT 1 FROM kpi_outcome x WHERE x.project_id = p.id AND x.program_id IN (SELECT id FROM units))
   OR EXISTS (SELECT 1 FROM data_log x WHERE x.project_id = p.id AND x.program_id IN (SELECT id FROM units));

DO $$
BEGIN
    IF EXISTS (SELECT 1 FROM project_kpi k
               WHERE k.project_id IN (SELECT id FROM doomed_projects)
                 AND k.program_id NOT IN (SELECT id FROM units)) THEN
        RAISE EXCEPTION 'a project to remove also reports under a program that stays: nothing changed';
    END IF;
END $$;

-- 1. the units become sub entities of IITA
INSERT INTO app_entity (id, created_by, created_date, last_modified_by, last_modified_date, deleted,
                        abbrev, name, description, status, type, parent_id)
SELECT uuidv7(), 'cleanup', now(), 'cleanup', now(), false,
       u.code, u.name, 'IITA unit', 'ACTIVE', 'SERVICE_UNIT',
       (SELECT id FROM app_entity WHERE type = 'PARENT' AND parent_id IS NULL ORDER BY created_date LIMIT 1)
FROM units u
WHERE NOT EXISTS (SELECT 1 FROM app_entity e WHERE e.name = u.name)
  AND EXISTS (SELECT 1 FROM app_entity WHERE type = 'PARENT' AND parent_id IS NULL);

-- 2. children first, then the projects and programs
DELETE FROM submission
 WHERE project_id IN (SELECT id FROM doomed_projects) OR program_id IN (SELECT id FROM units);
DELETE FROM kpi_outcome
 WHERE project_id IN (SELECT id FROM doomed_projects) OR program_id IN (SELECT id FROM units);
DELETE FROM kpi_target_baseline
 WHERE project_id IN (SELECT id FROM doomed_projects) OR program_id IN (SELECT id FROM units);
DELETE FROM data_log
 WHERE project_id IN (SELECT id FROM doomed_projects) OR program_id IN (SELECT id FROM units);
DELETE FROM project_kpi
 WHERE project_id IN (SELECT id FROM doomed_projects) OR program_id IN (SELECT id FROM units);
DELETE FROM program_kpi WHERE program_id IN (SELECT id FROM units);
DELETE FROM app_user_program WHERE program_id IN (SELECT id FROM units);
DELETE FROM form_collector
 WHERE form_id IN (SELECT id FROM project_form WHERE project_id IN (SELECT id FROM doomed_projects));
DELETE FROM project_form WHERE project_id IN (SELECT id FROM doomed_projects);
DELETE FROM activity_staff
 WHERE activity_id IN (SELECT id FROM activity WHERE project_id IN (SELECT id FROM doomed_projects));
DELETE FROM activity WHERE project_id IN (SELECT id FROM doomed_projects);
DELETE FROM project_entity WHERE project_id IN (SELECT id FROM doomed_projects);
DELETE FROM project WHERE id IN (SELECT id FROM doomed_projects);
DELETE FROM program WHERE id IN (SELECT id FROM units);

-- check: expect 8 programs left (BIOTECH, BREED, BREED-BAN/CAS/COW/MZE/SOY/YAM), 10 projects, the 13 units
-- under IITA, and 0 for the three counts of leftovers
SELECT (SELECT count(*) FROM program)                                              AS programs_left,
       (SELECT count(*) FROM project)                                              AS projects_left,
       (SELECT count(*) FROM app_entity WHERE type = 'SERVICE_UNIT' AND description = 'IITA unit') AS units_under_iita,
       (SELECT count(*) FROM project_kpi WHERE program_id NOT IN (SELECT id FROM program)) AS orphan_project_kpis,
       (SELECT count(*) FROM kpi_outcome WHERE project_id NOT IN (SELECT id FROM project)) AS orphan_outcomes,
       (SELECT count(*) FROM submission WHERE project_id NOT IN (SELECT id FROM project)) AS orphan_submissions;

COMMIT;  -- or ROLLBACK; to discard everything above
