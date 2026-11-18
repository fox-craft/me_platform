-- Sign-in moved to Keycloak. Runs before Hibernate on every start (spring.sql.init); each
-- statement is a no-op once applied (and on a new database, where Hibernate creates the tables after it).
-- Users no longer have a local password:
ALTER TABLE IF EXISTS app_user ALTER COLUMN password DROP NOT NULL;
-- Hibernate wrote CHECK constraints listing the enum values when it created these tables, and
-- ddl-auto=update never updates them; drop them so Status.PENDING_ACTIVATION and
-- AuthProvider.KEYCLOAK can be stored (the Java enums still bound the values).
ALTER TABLE IF EXISTS app_user DROP CONSTRAINT IF EXISTS app_user_status_check;
ALTER TABLE IF EXISTS app_user_identity DROP CONSTRAINT IF EXISTS app_user_identity_provider_check;
-- Provisioning targets grow as systems are connected (ProvisioningTarget.KOBO).
ALTER TABLE IF EXISTS app_provisioning_task DROP CONSTRAINT IF EXISTS app_provisioning_task_target_check;
ALTER TABLE IF EXISTS app_provisioning_task DROP CONSTRAINT IF EXISTS app_provisioning_task_action_check;
-- Outcomes gained the FLAGGED status (OutcomeStatus).
ALTER TABLE IF EXISTS kpi_outcome DROP CONSTRAINT IF EXISTS kpi_outcome_status_check;
-- Outbox emails gained kinds (EmailKind.COLLECTOR_LINK).
ALTER TABLE IF EXISTS app_email_outbox DROP CONSTRAINT IF EXISTS app_email_outbox_kind_check;
