# Loading the SSV library and forms

For the person (IT or data team) who loads the Question Library and the project forms into KoboToolbox. It needs a
machine with Python that can reach the Kobo server; nothing on the server is changed by hand.

## What is where

Everything is in `kobo_upload_lib/` in the repository: **one copy of every script**, and versioned material in folders
that have the same names for every version, differing only by the version.

| Folder | Holds |
|---|---|
| `library/` | all the scripts: the loader, the deploy scripts for the cassava trial and the scaling-event reports, the builders, shared helpers |
| `vocabulary/v1.0/`, `v1.2/` | per version: `library-blocks/`, `vocabulary.json`, `crosswalk.csv` (and `views.sql`, `prg_options/` for v1.2) |
| `forms/cassava-trial-CAS/`, `forms/scaling-events-SEV/` | per version: the form (`v1.2/cas_from_blocks.xlsx`); the data (not in git) and the migration notes |
| `warehouse/`, `verification/` | the optional PostgreSQL warehouse, and the checks that an installation is right |
| `.env`, `run.sh`, `check_server.py` | your addresses and tokens; the runner that loads them; the server check |

A script is given a **version** (`1.2.0`): it finds the folder by MAJOR.MINOR (`v1.2`) and uses the version as typed in the
names Kobo shows (collection `SSV v1.2.0`, tags, project names, the `adm_ssv_version` stamp).

## Three accounts, three tokens

Put them in `kobo_upload_lib/.env` (never commit it): the Kobo addresses (`KOBO_URL`, `KC_URL`) and

| Token | Account | Used for |
|---|---|---|
| `KOBO_TOKEN` | `super_admin` | owns and loads the library |
| `KOBO_MANAGER_TOKEN` | a Data Manager | creates and deploys the forms (`./run.sh --as manager`) |
| `KOBO_SUBMIT_TOKEN` | an Enumerator (regular account) | sends data (Kobo refuses a superuser's submissions) |

Check the server and the tokens first: `./run.sh check_server.py`.

## 1. Load the library

From `kobo_upload_lib/`, with `L=library/load_library_version.py` and `V=1.2.0`:

```sh
./run.sh $L load $V --dry-run     # lists what would be uploaded; changes nothing
./run.sh $L load $V               # the version's 27 blocks into "SSV v1.2.0"; safe to re-run
./run.sh $L share $V --all        # give every account access (Add from Library)
```

Run `share` again after new accounts are created.

**v1.3.0 (for surveys built in FormBuilder)** has the v1.2.0 questions in blocks that name no language, so they can be
added to a new survey. Load and share it with `V=1.3.0`, then mark the old collection with
`./run.sh $L supersede 1.2.0`. It is derived from v1.2: after changing v1.2, run `library/build_release_v1_3.py`.
The project forms below are still v1.2.0.

## 2. Refresh the KPI / program / project lists

When the platform's programs, projects or KPI links change, refresh block 27 PRG from the platform database
(`library/export_prg_options.py`, then `library/build_prg_block.py`) and reload only that block:
`./run.sh $L load $V --only PRG --replace`. Forms already built keep their copy.

## 3. Deploy projects and send data

Forms and data are separate steps with different accounts, flags of one script per project:

```sh
./run.sh --as manager library/deploy_cas_pvam.py --ssv-version $V --form CAS … --only deploy --collector ENUMERATOR_USERNAME
./run.sh --as manager library/deploy_cas_pvam.py --ssv-version $V --form CAS … --only media
./run.sh library/deploy_cas_pvam.py --ssv-version $V --form CAS … --only submit        # data, as the enumerator
./run.sh --as manager library/deploy_sev.py --ssv-version $V --only deploy             # scaling-event reports
```

### Sending data with an enumerator's personal link

Enumerators have no Kobo account, only their data-collector link. Its web form address (`ee.<domain>/x/…`) cannot be
scripted, but the same link has a **KoboCollect server address**, `https://kc.<domain>/collector/<token>` (the Forms page
and the email show it). The submit step accepts it directly, with no tokens or account:

```sh
./run.sh library/deploy_cas_pvam.py --ssv-version $V --form CAS … --only submit --collector-link https://kc.<domain>/collector/<token>
```

A collector reaches one form, and the records are logged under that collector's name, so use a collector created for the
load. See `kobo_upload_lib/README.md`.

The full commands, the version rules, adding a new SSV version and troubleshooting are in `kobo_upload_lib/README.md`.

!!! info "Research data is not in git"
    The migrated visits, plot register and scaling-event exports stay on the machine that loads them
    (`forms/*/data/`).
