# Runbook: deploying the cassava trial form and the pVAM KII guide to KoboToolbox, with their legacy data

This runbook takes the forms built from the SSV library blocks (`forms/cassava-trial-CAS/v<version>/cas_from_blocks.xlsx`,
and `pvam_from_blocks.xlsx` where one exists) and the migrated legacy records (1,820 plot visits, 14 real interviews) onto the
platform's KoboToolbox server. Deploying the forms and loading the data are **separate steps with separate
accounts**. The general setup (tokens, `run.sh`, loading the Library) is in [../../../README.md](../../../README.md).

Time: a few minutes to deploy the forms, then roughly 20 to 40 minutes of unattended upload (one HTTP request
per record; the recordings add a few minutes).

## 1. Before you start

| Item | Notes |
|---|---|
| Working directory | `kobo_upload_lib/`. Every command below runs from there, through `./run.sh`, which loads `kobo_upload_lib/.env`. |
| `KOBO_MANAGER_TOKEN` | The account that creates and owns the projects: a platform user whose Kobo account may build forms (Data Manager or MEL staff). It is usually a Kobo superuser, which is fine for deploying but means it cannot submit. |
| `KOBO_SUBMIT_TOKEN` | An **enumerator** (regular, non-superuser) account that sends the records. Kobo refuses a superuser's submissions. Its `_submitted_by` marks every migrated record, so they are easy to filter or delete later. |
| `KOBO_TOKEN` | `super_admin`. Not used here; it only loads and shares the Library. The audio step falls back to it (or `KOBO_LEGACY_TOKEN`) to download recordings from the legacy projects. |
| `KOBO_URL`, `KC_URL` | The platform's Kobo addresses (for example `https://formbuilder.<domain>` and `https://kc.<domain>`). |
| Library | The SSV v1.0 library already loaded and shared with the form designers (README step 1), if designers will edit the forms in the form builder. |
| Python | `kobo_upload_lib/.venv` with `requests` and `openpyxl` (`pip install -r requirements.txt`). |
| Data | The migration output (`cas_visits.csv`, `cas_plants.csv`, `cas_harvest_fractions.csv`, `pvam_interviews.csv`, `plots.csv`) in `2-cassava-trial-CAS/data/`. It is gitignored, so copy it to the machine that does the load. |
| Decisions | The trial site code and label (`--site`); whether to send the 5 test interviews (`--skip-tests` leaves them out); whether to re-attach the recordings (`--with-audio`). |

Set up and check the server and the three tokens:

```sh
cd kobo_upload_lib
./run.sh check_server.py
```

Fix anything marked FAIL first (the enumerator must be a regular account; the form manager must see the SSV
collection).

Shorthand for the commands below:

```sh
D=forms/cassava-trial-CAS/data
V=1.2.0            # the SSV version of the form (forms/cassava-trial-CAS/v1.2/); 1.0 for the first release
```

## 2. Dry run (no server)

Builds every submission as XML in `./deploy_out/` so that problems in the data show up before anything is
created on the server.

```sh
./run.sh library/deploy_cas_pvam.py --ssv-version $V --data $D --site ibadan "IITA Ibadan" --skip-tests --dry-run
ls deploy_out/CAS | wc -l      # 1820
ls deploy_out/PVM | wc -l      # 14 (19 without --skip-tests)
head -c 1500 deploy_out/CAS/0001.xml
```

Replace `ibadan "IITA Ibadan"` with the real site code and label. The code becomes the single option of the
form's trial-site list and is stamped on every record.

## 3. Deploy the forms (Data Manager, `KOBO_MANAGER_TOKEN`)

```sh
./run.sh --as manager library/deploy_cas_pvam.py --ssv-version $V --data $D --plots $D/plots.csv --site ibadan "IITA Ibadan" \
    --only deploy --collector ENUMERATOR_USERNAME
```

Prints one line per project with its URL (`.../#/forms/<UID>/summary`). `--collector` takes one or more Kobo
usernames (comma-separated) and grants them "Add submissions" on the projects. Without it, the owner of
`KOBO_SUBMIT_TOKEN` gets it; `--no-collector` grants nobody (the same can be done in the web UI under project →
Settings → Sharing, or by linking the enumerator to the form in the platform).

`--form CAS` or `--form PVM` limits any step to one form. A project that already exists is left alone (`skip`);
add `--update` to re-import the form into it and redeploy as a new version, which keeps its submissions.

Open each project in the web UI and check: the form previews, the cassava form's trial-site list shows your
site, the treatment list shows C1, C2, CF, S1 to S7.

## 4. Attach the plot register (Data Manager)

```sh
./run.sh --as manager library/deploy_cas_pvam.py --ssv-version $V --data $D --plots $D/plots.csv --site ibadan "IITA Ibadan" --only media
```

Attaches `plots.csv` (the 140 plots) to the cassava project as form media and redeploys. In the web UI the file
appears under project → Settings → Media. The form's `pulldata('plots', …)` lookups read it: without it the
register fields (country, year, season, crop, treatment, rep, unique ID) stay blank for new visits; the migrated
records carry those values themselves. To do it by hand, upload a file named exactly `plots.csv` under Settings →
Media and redeploy.

## 5. Send the records (enumerator, `KOBO_SUBMIT_TOKEN`)

A separate script, run with the enumerator's token only:

```sh
./run.sh library/deploy_cas_pvam.py --ssv-version $V --data $D --plots $D/plots.csv --site ibadan "IITA Ibadan" --only submit --skip-tests --with-audio
```

The script checks the token first and refuses a superuser's, with the reason. It stops at the first record the
server refuses and prints the response and the number to resume from: fix the cause and rerun, adding
`--start N`. Expected last lines:

```
sent   CAS 1820 submissions -> http://<kobo>/#/forms/<UID>/data/table
sent   PVM 14 submissions (NN recordings attached, 0 failed) -> ...
```

If the legacy projects belong to another account, set `KOBO_LEGACY_TOKEN` in `.env` for the recordings.

## 6. Verify

In the web UI, for each project → Data → Table:

* Cassava: 1,820 records; filter `trl_wap = 43` gives 139 harvest visits; open one and check the plant and
  harvest-fraction repeats; `adm_adm1` shows your site; `adm_ssv_version` is the version you deployed; `_submitted_by` is the
  enumerator account.
* KII: 14 records; `rsp_role` covers the seven stakeholder types; open an interview and play one recording.

Keep `reference/migration_issues.csv` with the dataset: it lists every assumed value (consent, site, state),
every unit conversion (the sub-sample masses) and every out-of-range value that was loaded as recorded.

## 7. Rerunning and rollback

* **Duplicates.** Each submission's ID is derived from the project and the legacy record, so rerunning the
  submit step after a timeout or a 502 does not create duplicates: Kobo reports resent records as duplicates and
  they are skipped. `--start N` resumes from record N.
* **Wrong site or form change.** Fix the form or the option, run the deploy step with `--update`, delete the
  records (project → Data → Table → select all → delete) and resubmit.
* **Removing everything.** Delete the projects in the web UI (project → Settings → Delete). The legacy projects
  and their recordings are never modified by this runbook.

## 8. Known limits

* `_submission_time` is the upload time; the interview or visit date is in `start`, `end`, `today` and
  `adm_date`.
* Seven KII answers that the new form codes (farmers supported, awareness level, consumption frequency,
  preferred maize type, two yes/no gates, share of farmers planting pVAM) are sent as extra `_rec` nodes. Kobo
  keeps them in the record's JSON, not in the table; they still have to be coded from the transcripts.
* Values the new form would reject in Enketo (a 174% share, five future dates) are loaded as recorded; the
  server does not re-check constraints.
* The pVAM form file (`pvam_from_blocks.xlsx`) is not in the repository yet; add it to
  `forms/cassava-trial-CAS/v<version>/` before running with `--form PVM` or without `--form`.
