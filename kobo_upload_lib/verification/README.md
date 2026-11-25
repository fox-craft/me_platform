# 4. Verification

What a correct installation shows. Work down the list after steps 1–3; each check names the
step to revisit if it does not match.

## KoboToolbox

| Check | Expected | If not, see |
|---|---|---|
| `load_library_version.py status` (step 1 folder) | Collection `SSV v1.2.0` with 27 blocks; `SSV v1.3 (superseded)` if the server held v1.3 | Step 1 |
| A form designer's account: form builder → Add from Library, filter on `ssv-v1.2.0` | The 27 blocks are listed | Step 1, sharing |
| Cassava project, Data tab | 1,820 records | Step 2 |
| Cassava project, Form → Open, plot ID `001` (close without submitting) | The plot details fill in: NG, 2024, 2, CAS, 001 | Step 2, `--only media` |
| The three scaling-event projects, Data tab | 6, 1 and 1 records; each record has a participant list | Step 2 |

## Warehouse

With the settings loaded:

```
psql "$PG_DSN" -f verification/verify.sql
```

| # | Check | Expected | If not, see |
|---|---|---|---|
| 1 | Crosswalk rows | 340 | Step 3, `\copy` of `vocabulary/v1.2/crosswalk.csv` |
| 2 | KPIs in the registry | 24 | Step 3, `org_schema.sql` |
| 3 | Submissions per project | CAS 1,820; SEV 6, 1 and 1 | Step 3, registration and sync |
| 4 | Latest reconcile | `ok` true for every project | `kobo_sync.py --reconcile --fix` |
| 5 | Events and participants | 8 events, 23 participants | Step 3, sync |
| 6 | Participants by project | AID-I GLR 7, AID-I Mozambique 7, RUNRES Phase II 9 | Step 3, sync |
| 7 | Plot visits in `ssv.v_trl` | 1,820 | Step 3, `vocabulary/v1.2/views.sql` |
| 8 | Version stamp | `1.2.0` on every record (`1.3` on the cassava records if you kept the v1.3 project) | Step 2 |
| 9 | Core-field gaps | See below | — |

**Check 9, core-field gaps.** The cassava project shows no gaps: it declares consent, sex
and respondent ID in `ssv_exempt` (a plot visit has no respondent), and every visit carries
its region. The scaling-event projects show every event under `no_respondent_id` and
`no_sex` (6, 1 and 1). That is expected with this release: an event's participants carry
their sex and ID inside the participant list, and the gaps view only looks at the record
itself. It does not affect any KPI (no KPI reads event data yet).

## Then

* The KPI views stay empty until programs and projects are loaded and linked
  (`warehouse/INSTALL.md`, step 6). That is expected.
* After the first scheduled run, `/var/log/ssv-sync.log` should show the sync and a
  reconcile with every project OK.
