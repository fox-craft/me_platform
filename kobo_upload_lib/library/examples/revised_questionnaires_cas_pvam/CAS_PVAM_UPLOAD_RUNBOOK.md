# Runbook: deploying the cassava trial form and the pVAM KII guide to KoboToolbox, with their legacy data

This runbook takes the two SSV v1.2 forms (`cas_from_blocks.xlsx`,
`pvam_from_blocks.xlsx`) and the migrated legacy records (1,820 plot visits,
14 real interviews) onto the hosted KoboToolbox server at
https://kf.kobotoolbox.org. It follows the conventions of
`library/KOBO_RUNBOOK.md`: an owner account for the projects, a regular
collector account for the submissions, tokens kept in files.

Time: about 10 minutes of setup, then roughly 20–40 minutes of unattended
upload (one HTTP request per record; the recordings add a few minutes).

## 1. Before you start

| Item | Notes |
|---|---|
| Working directory | `~/Developer/Projects/IITA-Program-KPI-Dashboard/ssv-warehouse/library/examples/` — every command below runs from here. |
| Owner account | Your kobotoolbox.org account. Owns the two projects and must also own (or have access to) the legacy projects, because the recordings are downloaded from them. |
| Collector account | A regular, non-superuser account (e.g. `yourname_loader`) that sends the records. Its `_submitted_by` marks every migrated record, so they are easy to filter or delete later. |
| Plan limit | 1,834 submissions count against the monthly limit (5,000 on the Community plan). Check Account Settings → Plans. |
| Python | 3.9+ with `requests` and `openpyxl`: `pip install requests openpyxl`. |
| Data | The migration output (`cas_visits.csv`, `cas_plants.csv`, `cas_harvest_fractions.csv`, `pvam_interviews.csv`) unzipped into `revised_questionnaires_cas_pvam/legacy_migration/out/`. Regenerate it from the two Kobo exports with `legacy_migration/migrate_legacy_cas_pvam.py` if needed. |
| Decisions | The trial site code and label (`--site`); whether to send the 5 test interviews (`--skip-tests` leaves them out); whether to re-attach the recordings (`--with-audio`). |

Check the files are in place:

```sh
cd ~/Developer/Projects/IITA-Program-KPI-Dashboard/ssv-warehouse/library/examples
ls deploy_cas_pvam.py cas_from_blocks.xlsx pvam_from_blocks.xlsx
ls revised_questionnaires_cas_pvam/legacy_migration/out/
# expect: cas_visits.csv cas_plants.csv cas_harvest_fractions.csv pvam_interviews.csv migration_issues.csv ...
```

## 2. Store the tokens

Get each account's API token from Account Settings → Security → API key.
Keep them in files only you can read; never paste a token into a command
line, a shared terminal log or a chat.

```sh
mkdir -p ~/.kobo && chmod 700 ~/.kobo
cat > ~/.kobo/owner_token  && chmod 600 ~/.kobo/owner_token   # paste, Enter, Ctrl-D
cat > ~/.kobo/loader_token && chmod 600 ~/.kobo/loader_token
export KOBO_URL=https://kf.kobotoolbox.org
```

Check both tokens (prints only the usernames):

```sh
for t in owner_token loader_token; do
  curl -s -H "Authorization: Token $(cat ~/.kobo/$t)" "$KOBO_URL/me/" \
    | python3 -c 'import json,sys; print(json.load(sys.stdin).get("username"))'
done
```

## 3. Dry run (no server)

Builds every submission as XML in `./deploy_out/` so that problems in the
data show up before anything is created on the server.

```sh
python3 deploy_cas_pvam.py --dry-run --site ibadan "IITA Ibadan" --skip-tests
ls deploy_out/CAS | wc -l      # 1820
ls deploy_out/PVM | wc -l      # 14 (19 without --skip-tests)
head -c 1500 deploy_out/CAS/0001.xml
```

Replace `ibadan "IITA Ibadan"` with the real site code and label. The code
becomes the single option of the form's trial-site list and is stamped on
every record.

## 4. Deploy the two projects

```sh
KOBO_TOKEN=$(cat ~/.kobo/owner_token) \
  python3 deploy_cas_pvam.py --only deploy --site ibadan "IITA Ibadan" --collector <loader_username>
```

Prints one line per project with its URL (`.../#/forms/<UID>/summary`).
`--collector` grants the loader account "Add submissions" on both projects;
the same can be done in the web UI under project → Settings → Sharing.

A project that already exists is left alone (`skip`). To re-import the
form into an existing project, add `--update`.

Open each project in the web UI and check: the form previews, the cassava
form's trial-site list shows your site, the treatment list shows C1, C2,
CF, S1–S7.

## 5. Attach the plot register

```sh
KOBO_TOKEN=$(cat ~/.kobo/owner_token) python3 deploy_cas_pvam.py --only media
```

Builds `plots.csv` from the 140 plots in the data, attaches it to the
cassava project as form media and redeploys. In the web UI the file appears
under project → Settings → Media. Without it the form's register lookup
(country, year, treatment, rep, unique ID) stays blank for new visits; the
migrated records carry those values themselves.

## 6. Send the records

```sh
KOBO_TOKEN=$(cat ~/.kobo/owner_token) KOBO_SUBMIT_TOKEN=$(cat ~/.kobo/loader_token) \
  python3 deploy_cas_pvam.py --only submit --site ibadan "IITA Ibadan" --skip-tests --with-audio
```

The script stops at the first record the server refuses and prints the
response; fix the cause and rerun (see 8 before rerunning, to avoid
duplicates). Expected last lines:

```
sent   CAS 1820 submissions -> https://kf.kobotoolbox.org/#/forms/<UID>/data/table
sent   PVM 14 submissions (NN recordings attached, 0 failed) -> ...
```

If the legacy projects belong to another account, set
`KOBO_LEGACY_TOKEN=$(cat ~/.kobo/other_token)` for the recordings.

Steps 4–6 can also be run as one command by leaving out `--only`.

## 7. Verify

In the web UI, for each project → Data → Table:

* Cassava: 1,820 records; filter `plt_wap = 43` gives 139 harvest visits;
  open one and check the plant and harvest-fraction repeats; `adm_adm1`
  shows your site; `_submitted_by` is the loader account.
* KII: 14 records; `rsp_role` covers the seven stakeholder types; open an
  interview and play one recording.

From the warehouse side, pull both projects with `kobo_sync.py` and run the
drift report: every path should be known once
`revised_questionnaires_cas_pvam/crosswalk_additions.csv` has been appended
to `crosswalk.csv` (see that folder's README).

Keep `migration_issues.csv` with the dataset: it lists every assumed value
(consent, site, state), every unit conversion (the sub-sample masses) and
every out-of-range value that was loaded as recorded.

## 8. Rerunning and rollback

* **Duplicates.** The submit step has no memory of what was sent. If it
  stopped part-way, delete the project's records before rerunning:
  project → Data → Table → select all → delete, or

  ```sh
  curl -s -X DELETE -H "Authorization: Token $(cat ~/.kobo/owner_token)" \
    -H "Content-Type: application/json" \
    "$KOBO_URL/api/v2/assets/<UID>/data/bulk/" -d '{"payload": {"confirm": true}}'
  ```

* **Wrong site or form change.** Fix the builder or the option, then
  `--only deploy --update`, delete the records, and resubmit.
* **Removing everything.** Delete the two projects in the web UI (project →
  Settings → Delete). The legacy projects and their recordings are never
  modified by this runbook.

## 9. Known limits

* `_submission_time` is the upload time; the interview or visit date is in
  `start`, `end`, `today` and `adm_date`.
* Seven KII answers that the new form codes (farmers supported, awareness
  level, consumption frequency, preferred maize type, two yes/no gates,
  share of farmers planting pVAM) are sent as extra `_rec` nodes. Kobo
  keeps them in the record's JSON, not in the table; they still have to be
  coded from the transcripts.
* Values the new form would reject in Enketo (a 174% share, five future
  dates) are loaded as recorded; the server does not re-check constraints.
