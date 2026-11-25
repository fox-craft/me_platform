# Scaling-event records migrated to SSV v1.2 (SEV)

The export and the migrated files are submission data: they stay on this machine and are not committed (see `.gitignore`).

Source: the three Kobo projects "AID-I GLR (Burundi)", "AID-I Mozambique" and "RUNRES Phase II (Rwanda) - scaling
events" on kf.kobotoolbox.org, exported 24 Nov 2026 after the data sender's corrections were applied there
(5 Mozambique age bands; Rwanda readiness 9 on all rows). Masked fields (names, phones, GPS, contact point) are absent.

    python3 ../migrate_sev_v12.py kobo_export_2026-11-24.json ../sev_from_blocks_v12.xlsx migrated

(run from this folder). Result: 23 source rows -> 8 events (6 Burundi, 1 Mozambique, 1 Rwanda), 23 participants,
0 errors. Every code and path is checked against the v1.2 form.

| File | Content |
|---|---|
| `kobo_export_2026-11-24.json` | Source records, one per participant, labels as stored in Kobo |
| `migrated/sev_v12_submissions.json` | One Kobo-style submission per event (v1.2 paths, SSV codes, participant repeat) |
| `migrated/sev_v12_events.csv` | One row per event, with the source submission IDs it was built from |
| `migrated/sev_v12_participants.csv` | One row per participant, with its source project and submission ID |
| `migrated/sev_v12_issues.csv` | Recodes, gaps and assumptions |

Checked on PostgreSQL 16 through `views_v1.2.sql`: 8 events, 23 participations, 34.8% female; records dated by the
event start date. Participants cannot be deduplicated (IDs masked), so counts for this batch are participations.

---

# Scaling-event reports (SEV)

Three projects, 8 events, 23 participants (AID-I GLR Burundi, AID-I Mozambique, RUNRES Phase II Rwanda).

```
forms/scaling-events-SEV/
├── v1.2/sev_from_blocks.xlsx   the event form built from the SSV v1.2 blocks (ADM, PRG, EVT, INV, CLS), deployed as 1.2.1
└── data/                       sev_submissions.json, sev_events.csv, sev_participants.csv, sev_issues.csv; not in git
```

* One record per event, built from the source forms' one-row-per-participant exports by
  `library/examples/migrate_sev_v12.py`. `sev_events.csv` and `sev_participants.csv` trace every record to its source
  rows; `sev_issues.csv` lists every recode and assumption.
* **Personal data:** names, phone numbers, GPS and contact points were masked at source and are not in these files. Each
  participant keeps sex, age band, organisation and job title. Handle the files under the projects' data-protection rules.
* `evt_list_consent` is blank (the source did not record it). The web form shows the participant list only when it is Yes,
  so do not edit these records in the web form: the list would be hidden. The participants are in the data and reach the
  warehouse.
* Deploy and load with `library/deploy_sev.py` (commands in `../../README.md`).

## Version 1.2.1: the KPI, program and project block (PRG)

1.2.1 is 1.2.0 plus block 27 PRG in the form and in the data (a record without the KPI, program and project cannot be
counted by the platform's pipeline). The form asks KPI first, then only the programs linked to it, then only the projects of
that program. The data carries, per project (a **pilot proposal for M&E to confirm**, in `PRG_BY_PROJECT` in
`library/examples/migrate_sev_v12.py`):

| Project | KPI | Program | Project code |
|---|---|---|---|
| AID-I GLR (Burundi) | PR12 | SEED | aid_i_glr |
| AID-I Mozambique | PR6 | SEED | aid_i_moz |
| RUNRES Phase II (Rwanda) | PR14 | VCMA | runres_ii |

The lists that make the cascade work are `vocabulary/v1.2/prg_options/` (see `kobo_upload_lib/README.md`). Rebuild the form
with `library/examples/build_sev_form_v12.py`, then deploy with `--ssv-version 1.2.1` (new projects "… (SSV v1.2.1)").
