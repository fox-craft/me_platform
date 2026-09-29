# IITA M&E platform — one target per pipeline stage. Everything reads PG_DSN.
#   export PG_DSN=postgresql://localhost/iita_me
PG_DSN ?= postgresql://localhost/iita_me
export PG_DSN
PY ?= python3
API_PORT ?= 8080
# the API runs its export worker from api/, so a relative PY is made absolute here
API_PY = $(if $(findstring /,$(PY)),$(abspath $(PY)),$(PY))
MIGRATIONS := $(sort $(wildcard db/migrations/*.sql))

.PHONY: help db-create migrate seed seed-access seed-publications synth ingest quality demo-targets engine contributions snapshot kobo-sync kobo-check kobo-push kobo-promote kobo-media wos-pull test demo demo-reset hand-check status views schema-doc api api-stop api-test

help:
	@grep -E '^[a-z-]+:.*##' $(MAKEFILE_LIST) | sed 's/:.*##/  —/'

db-create:        ## create the database named in PG_DSN (local psql)
	-createdb $(notdir $(PG_DSN))

migrate:          ## apply db/migrations in order (idempotent)
	@for f in $(MIGRATIONS); do echo "== $$f"; psql "$(PG_DSN)" -v ON_ERROR_STOP=1 -q -f $$f || exit 1; done

seed:             ## load seed/reference (real IITA programs/projects) + 2025 baseline
	psql "$(PG_DSN)" -v ON_ERROR_STOP=1 -q -f seed/load_reference.sql

seed-access:      ## demo users, roles, approvals from seed/access (regenerate: $(PY) me_platform/synth/access.py)
	psql "$(PG_DSN)" -v ON_ERROR_STOP=1 -q -f seed/access/seed.sql

seed-publications: ## synthetic WoS corpus + staff registry, then author matching and review
	psql "$(PG_DSN)" -v ON_ERROR_STOP=1 -q -f seed/publications/load_synthetic.sql
	@# The records land through the connector, not only through the SQL: one door,
	@# so make demo exercises ingest/wos/pull.py and pub.pull_log records the run.
	@# The upsert is idempotent, so this re-lands the same corpus and logs it.
	$(PY) -m me_platform.ingest.wos.pull --from-file seed/publications/records.json
	$(PY) -m me_platform.ingest.wos.match
	$(PY) -m me_platform.ingest.wos.review
	$(PY) -m me_platform.ingest.wos.match --apply seed/publications/decisions.csv
	$(PY) -m me_platform.ingest.wos.match --report

synth:            ## generate synthetic surveys (→ kobo.*) and register feeds (→ seed/registers) + expected values
	$(PY) -m me_platform.synth.surveys
	$(PY) -m me_platform.synth.registers

ingest:           ## promote pushed Kobo submissions and load register feeds through the connectors
	$(PY) -m me_platform ingest

quality:          ## data-quality rules → kpi.finding
	$(PY) -m me_platform.quality.run

demo-targets:     ## programme/project targets for the demo hierarchy, picked from ssv.kpi_dashboard (after ingest, before engine)
	$(PY) -m me_platform.synth.demo_targets

engine:           ## calculation run → kpi.kpi_value / program_result / contributions / alerts (PERIOD=2025 to scope)
	$(PY) -m me_platform.engine.run $(if $(PERIOD),--period $(PERIOD),)

contributions:    ## per-record drill-down only (KPI 6, 8, 18) → kpi.project_contribution / contribution_record
	$(PY) -m me_platform.engine.contributions $(if $(PERIOD),--period $(PERIOD),)

snapshot:         ## kpi.period_snapshot for the budget-utilisation card (PERIOD=2025 to scope; append-only)
	$(PY) -m me_platform.engine.snapshot $(if $(PERIOD),--period $(PERIOD),)

views:            ## regenerate the crosswalk module views (Part 1 of 0007) from forms/crosswalk.csv
	cd forms && $(PY) generate_views.py > ../db/generated_views.sql && echo "paste db/generated_views.sql into 0007_views_survey.sql Part 1"

# The exports past CSV are rendered by me_platform/export/worker.py, so the
# interpreter the API shells out to needs the export extra:
#   pip install -e '.[export]'
api:              ## build and serve the read API on API_PORT (needs PG_DSN; Swift 6.4+)
	cd api && SERVER_PORT=$(API_PORT) $(if $(filter-out python3,$(PY)),ME_PLATFORM_PYTHON=$(API_PY),) ./server.sh start

api-stop:         ## stop the read API started by make api
	cd api && ./server.sh stop

api-test:         ## the API's own tests, then the HTTP acceptance tests against a server it starts
	cd api && swift test
	cd api && SERVER_PORT=$(API_PORT) $(if $(filter-out python3,$(PY)),ME_PLATFORM_PYTHON=$(API_PY),) ./server.sh start
	@API_BASE=http://127.0.0.1:$(API_PORT) $(PY) -m pytest -q tests/acceptance/test_d6_api.py; \
	  status=$$?; cd api && ./server.sh stop >/dev/null; exit $$status

dashboard:        ## the four screens + monitor panel on :5173 (needs make api running)
	cd dashboard && npm install --silent && API_PORT=$(API_PORT) npm run dev

dashboard-build:  ## typecheck and build the SPA into dashboard/dist
	cd dashboard && npm install --silent && npm run build

test:             ## acceptance suite (deliverables 4, 5, 6) against PG_DSN
	$(PY) -m pytest -q tests

demo: migrate seed seed-access seed-publications synth ingest quality demo-targets engine snapshot test  ## the whole chain on a fresh database
	@echo "demo ready: $(PG_DSN)"

demo-reset:       ## drop and recreate the database, then make demo
	@# an idle GUI client (Postico, pgAdmin) is enough to make dropdb fail
	-psql "postgres" -q -c "SELECT pg_terminate_backend(pid) FROM pg_stat_activity \
	  WHERE datname = '$(notdir $(PG_DSN))' AND pid <> pg_backend_pid()" >/dev/null
	-dropdb $(notdir $(PG_DSN))
	createdb $(notdir $(PG_DSN))
	$(MAKE) demo

hand-check:       ## the hand-checked subset workbook for M&E sign-off (PROJECT=YAMCOWPEA-JP PERIOD=2026-Q2)
	$(PY) tools/hand_check.py --project $(or $(PROJECT),YAMCOWPEA-JP) --period $(or $(PERIOD),2026-Q2)

status:           ## staging monitor + last engine run
	$(PY) -m me_platform status

schema-doc:       ## rewrite Part B of docs/DATABASE-SCHEMA.md from the catalogue of PG_DSN
	$(PY) tools/schema_doc.py

wos-pull:         ## pull publications from Web of Science (needs WOS_API_KEY; FROM/TO years, or FILE= for the fixtures)
	$(PY) -m me_platform.ingest.wos.pull $(if $(FILE),--from-file $(FILE),--from $(or $(FROM),2023) --to $(or $(TO),2026))

kobo-sync:        ## pull from KoboToolbox (needs KOBO_TOKEN; registered assets in kobo.asset)
	$(PY) -m me_platform.ingest.kobo.sync

kobo-check:       ## reconcile source vs warehouse counts; exit 2 on mismatch
	$(PY) -m me_platform.ingest.kobo.sync --reconcile

kobo-push:        ## run the REST-service receiver (port 8081; set KOBO_PUSH_SECRET)
	$(PY) -m me_platform.ingest.kobo.push

kobo-promote:     ## promote pushed submissions kobo.inbox → kobo.submission (no API calls, no token)
	$(PY) -m me_platform.ingest.kobo.sync --promote-inbox

kobo-media:       ## index submission attachments, and fetch them with DOWNLOAD=1 (needs KOBO_TOKEN)
	$(PY) -m me_platform.ingest.kobo.attachments $(if $(DOWNLOAD),--download,)
