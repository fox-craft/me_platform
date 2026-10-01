-- The corev2 tables used to live in the "me" schema; they are now in public with the auth
-- tables. Runs before Hibernate on every start (spring.sql.init) and moves tables an older
-- version created, with their rows, indexes and foreign keys. Does nothing once they are moved.
ALTER TABLE IF EXISTS me.kpi SET SCHEMA public;
ALTER TABLE IF EXISTS me.program SET SCHEMA public;
ALTER TABLE IF EXISTS me.project SET SCHEMA public;
ALTER TABLE IF EXISTS me.project_entity SET SCHEMA public;
ALTER TABLE IF EXISTS me.program_kpi SET SCHEMA public;
ALTER TABLE IF EXISTS me.project_kpi SET SCHEMA public;
ALTER TABLE IF EXISTS me.kpi_target_baseline SET SCHEMA public;
ALTER TABLE IF EXISTS me.kpi_outcome SET SCHEMA public;
ALTER TABLE IF EXISTS me.data_log SET SCHEMA public;
ALTER TABLE IF EXISTS me.activity SET SCHEMA public;
-- no CASCADE: the schema is only dropped once it is empty
DROP SCHEMA IF EXISTS me;
