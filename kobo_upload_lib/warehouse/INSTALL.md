# The SSV data warehouse

The warehouse copies submissions from KoboToolbox into PostgreSQL, turns them into one column
per vocabulary question, then into KPIs.

```
warehouse/                    the warehouse source (snapshot of 24 Nov 2026)
├── INSTALL.md                this file
├── schema.sql, org_schema.sql, kobo_sync.py, checks.sql, requirements.txt
└── README.md, RUNBOOK.md, CATALOG.md    background, a guided tour, a map of every file
../vocabulary/v1.2/           the crosswalk (crosswalk.csv) and the generated views (views.sql) it applies
```

In the database:

```
kobo.*   raw submissions, untouched (one JSON document per submission)
ssv.*    the vocabulary layer: views generated from the crosswalk (ssv.v_evt, ssv.v_trl, ...)
org.*    programs, projects, KPIs and targets; the KPI views
```

## 1. The database

PostgreSQL 16: Azure Database for PostgreSQL (Flexible Server) or PostgreSQL on the Kobo VM.
No extensions are needed.

* **Network:** the machine that runs the sync must reach both the database and the Kobo
  server. With Flexible Server, use private access in the VM's virtual network, or a firewall
  rule for the VM's address.
* **TLS:** Flexible Server requires it: keep `sslmode=require` in `PG_DSN`.
* **Password:** in `~/.pgpass` (mode 600) or a managed identity, never in `PG_DSN`.

```
psql "host=<server>.postgres.database.azure.com port=5432 dbname=postgres user=<admin> sslmode=require" \
     -c "CREATE DATABASE ssv_warehouse"
```

## 2. Install

With `PG_DSN`, `KOBO_URL` and `KOBO_TOKEN` in `kobo_upload_lib/.env` (the scripts below also read the environment, so
`set -a; . ../.env; set +a` loads them for a shell):

```
cd warehouse
python3 -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt

psql "$PG_DSN" -v ON_ERROR_STOP=1 -f schema.sql          # kobo.* and the ssv functions
psql "$PG_DSN" -v ON_ERROR_STOP=1 -f ../vocabulary/v1.2/views.sql      # the v1.2 vocabulary views
psql "$PG_DSN" -v ON_ERROR_STOP=1 -f org_schema.sql      # org.* and the KPI views
psql "$PG_DSN" -c "\copy ssv.crosswalk FROM '../vocabulary/v1.2/crosswalk.csv' WITH (FORMAT csv, HEADER true)"
```

`NOTICE … does not exist, skipping` lines are expected on a new database.

## 3. Register the Kobo projects

The sync reads only the projects listed in `kobo.asset`. A project's ID (`asset_uid`) is in
its address in KoboToolbox: `https://kf.<your domain>/#/forms/<asset_uid>/summary`.

```
psql "$PG_DSN" -c "INSERT INTO kobo.asset (asset_uid, survey_code, title, vocab_version) VALUES
  ('<CAS uid>',        'CAS', 'BioSSA Season 02 WB3 Cassava 2024 CAS1 (SSV v1.2.0)', '1.2.0'),
  ('<GLR uid>',        'SEV', 'AID-I GLR (Burundi) - scaling events (SSV v1.2.0)', '1.2.0'),
  ('<Mozambique uid>', 'SEV', 'AID-I Mozambique - scaling events (SSV v1.2.0)', '1.2.0'),
  ('<RUNRES uid>',     'SEV', 'RUNRES Phase II (Rwanda) - scaling events (SSV v1.2.0)', '1.2.0')
  ON CONFLICT (asset_uid) DO NOTHING;"
```

Register **one** cassava project only (v1.3 or v1.2): both hold the same visits.

## 4. Sync

`kobo_sync.py` pulls new submissions from every registered project (incremental, safe to
re-run); `--reconcile` compares Kobo's counts with the warehouse's and exits non-zero if any
project differs. It reads `KOBO_URL` and `KOBO_TOKEN` (an account that can view the
projects' data) and `PG_DSN`.

```
python3 kobo_sync.py
python3 kobo_sync.py --reconcile
```

If the counts differ, `python3 kobo_sync.py --reconcile --fix` re-pulls the projects concerned.

## 5. Schedule

Weekly, with a monthly full pass that also picks up edited records. Install the warehouse in
a fixed place (here `/opt/ssv-warehouse`) and give cron the same settings file, readable only
by the account that runs the job:

```
sudo cp -r warehouse /opt/ssv-warehouse     # then create its .venv as in step 2
sudo install -m 600 -o <job user> ~/.ssv/settings.env /etc/ssv-warehouse.env

# crontab -e  (as <job user>; times in the VM's time zone)
17 2 * * 1  cd /opt/ssv-warehouse && set -a && . /etc/ssv-warehouse.env && set +a && .venv/bin/python kobo_sync.py && .venv/bin/python kobo_sync.py --reconcile >> /var/log/ssv-sync.log 2>&1
43 3 1 * *  cd /opt/ssv-warehouse && set -a && . /etc/ssv-warehouse.env && set +a && .venv/bin/python kobo_sync.py --full >> /var/log/ssv-sync.log 2>&1
```

## 6. The KPI layer

The KPI views (`ssv.kpi_dashboard` and the views under it) start empty with this data, for
two reasons:

* **No project links yet.** KPIs are reported by program and project. Load the programs and
  projects into `org.program` and `org.project`, then set each Kobo project's `project_id`
  in `kobo.asset`.
* **The data so far has no interviews.** The person-based KPIs count interview respondents.
  Cassava plot visits are trial measurements, and no KPI counts event participants yet:
  which KPIs events feed is an open decision for the KPI owners.

## Upgrading the vocabulary later

A new version comes with its own crosswalk and views: apply the new `views_v1.N.sql`, reload
`ssv.crosswalk` from `crosswalk_v1.N.csv` (`TRUNCATE ssv.crosswalk` first), and register the
new projects. The raw table is never rewritten. Run `checks.sql` after each change: its first
query (the drift report) lists every submitted question the crosswalk does not know.

**Done when:** the reconcile reports every project OK and the cron job is in place.
`verification/` has the full list of checks.
