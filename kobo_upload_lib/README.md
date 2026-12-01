# kobo_upload_lib: load the SSV library and forms into KoboToolbox

Everything that loads the **Standardized Survey Vocabulary (SSV)** and the projects built from it into a self-hosted
KoboToolbox: one copy of every script, with the versioned material in folders named the same for every version and
differing only by the version.

```
kobo_upload_lib/
├── README.md, run.sh, check_server.py, requirements.txt, .env (yours, gitignored), .venv
├── library/                       ALL the scripts, one copy: load, deploy, build, verify
│   ├── load_library_version.py        load | share | status | adopt | supersede  <version>
│   ├── deploy_cas_pvam.py             deploy / media / submit the cassava trial        --ssv-version
│   ├── deploy_sev.py                  deploy / submit the scaling-event reports        --ssv-version
│   ├── build_blocks_v1_2.py, build_crosswalk_v1_2.py, build_prg_block.py, export_prg_options.py   (build v1.2)
│   ├── build_release_v1_3.py          derive v1.3 from v1.2
│   ├── ssvlib.py, deploy_projects.py, synth_submissions.py, verify_library_block.py   (shared helpers)
│   ├── examples/                      form builders and migrations (build_cas_form_v12.py, migrate_sev_v12.py, ...)
│   ├── legacy/                        builders of already released versions (build_prg_block_v1_0.py)
│   └── KOBO_RUNBOOK.md, README.md     background on the library scripts
├── vocabulary/
│   ├── LIBRARY_VERSIONING.md          naming, tagging and supersession rules
│   ├── v1.0/  library-blocks/  vocabulary.json  crosswalk.csv  prg_options/     first release (25 blocks)
│   ├── v1.2/  library-blocks/  vocabulary.json  crosswalk.csv  views.sql  prg_options/   27 blocks, the project forms' version
│   ├── v1.3/  library-blocks/  vocabulary.json  crosswalk.csv  views.sql   current Library: v1.2, untranslated blocks
│   └── pilot/                         unreleased predecessors, the inputs the v1.2 builders start from
├── forms/
│   ├── cassava-trial-CAS/   v1.0/cas_from_blocks.xlsx  v1.2/cas_from_blocks.xlsx  data/  reference/
│   └── scaling-events-SEV/  v1.2/sev_from_blocks.xlsx  data/
├── warehouse/                     the PostgreSQL warehouse (optional): schema, sync, checks; INSTALL.md
└── verification/                  what a correct installation shows, and the queries that check it
```

**The one naming rule:** `vocabulary/v<MAJOR.MINOR>/` and `forms/<project>/v<MAJOR.MINOR>/`, with the same file names
inside every version (`library-blocks/`, `vocabulary.json`, `crosswalk.csv`, `cas_from_blocks.xlsx`). A script is given
the version (`1.2.0` or `1.2`), finds the folder by MAJOR.MINOR, and uses the version as you typed it in what Kobo shows:
the collection `SSV v1.2.0`, blocks `SSV v1.2.0 · 01 ADM … 27 PRG`, tags `ssv-v1.2.0`, project names
`… (SSV v1.2.0)` and every record's `adm_ssv_version`. Nothing else in a script mentions a version.

## 1. Set up (once)

```sh
cd kobo_upload_lib
python3 -m venv .venv && . .venv/bin/activate && pip install -r requirements.txt
```

Fill in `.env` (never commit it). Three accounts, three API tokens (each account: Account settings → Security → API key):

```
KOBO_URL=https://formbuilder.example.org   # main (KPI) address; required, the default is the public server
KC_URL=https://kc.example.org              # submission (OpenRosa) address; only if it is not KOBO_URL with kf. -> kc.
KOBO_TOKEN=...             # super_admin: owns and loads the Library (step 2)
KOBO_MANAGER_TOKEN=...     # a Data Manager / MEL staff user: creates and deploys the forms (step 3)
KOBO_SUBMIT_TOKEN=...      # an Enumerator (regular, not a superuser): sends the data (step 3)
```

Why three: Kobo refuses submissions from a superuser, and on this platform Data Managers are Kobo superusers, so the form
creator and the data sender must be different accounts. The Library is owned by `super_admin` and shared with everyone.

`run.sh` runs a script with `.env` loaded (nothing stays exported in your shell); `./run.sh --as manager …` runs it with
`KOBO_MANAGER_TOKEN` as the creator's token. Run everything from `kobo_upload_lib/`. Check the server and the tokens:

```sh
./run.sh check_server.py        # fix every FAIL before going on; the Kobo worker (Celery) must be running
```

Shorthand used below:

```sh
L=library/load_library_version.py
V=1.2.0                         # the SSV version (1.0 for the first release)
```

## 2. Load the Question Library

```sh
./run.sh $L load $V --dry-run   # lists what would be uploaded; changes nothing
./run.sh $L load $V             # the version's blocks into "SSV v$V"; safe to re-run, it skips blocks already there
./run.sh $L share $V --all      # give every account access, so the blocks show under Add from Library
./run.sh $L status              # what is on the server now
```

Rerun `share $V --all` after new accounts are created (it skips those that already have access; `--users anne bob` names
accounts). One block changed: `./run.sh $L load $V --only ADM --replace` overwrites it in place. An older version on the
server: `./run.sh $L supersede <old version>` marks it superseded (`vocabulary/LIBRARY_VERSIONING.md`).

**Block 27 PRG (KPI, program, project)** cascades: the KPI picked first limits the programs offered to those linked to it,
and the program limits the projects. When the platform's programs, projects or links change:

```sh
export PG_DSN=postgresql://user:password@host:5432/dbname      # the platform database, read access is enough
(cd library && ../.venv/bin/python export_prg_options.py)      # writes vocabulary/v1.2/prg_options/*.csv
(cd library && ../.venv/bin/python build_prg_block.py)         # writes vocabulary/v1.2/library-blocks/27_ssv_prg_block.xlsx
./run.sh $L load $V --only PRG --replace
```

Forms already built keep the lists they copied; only forms built afterwards see the change.

### v1.3: blocks for surveys built in the FormBuilder

Use **v1.3.0** for surveys designed in the FormBuilder: its blocks are untranslated, which avoids the "unnamed
translation" error that v1.2 blocks cause in a new survey (`vocabulary/v1.3/library-blocks/CHANGELOG.md`).

```sh
./run.sh $L load 1.3.0 --dry-run
./run.sh $L load 1.3.0
./run.sh $L share 1.3.0 --all
./run.sh $L supersede 1.2.0     # so designers do not pick v1.2 blocks
```

v1.3 is derived from v1.2. After any v1.2 change, including the PRG steps above, run
`(cd library && ../.venv/bin/python build_release_v1_3.py)` and `./run.sh $L load 1.3.0 --only PRG --replace`.
The project forms in section 3 have no v1.3 files: deploy them with `V=1.2.0`.

## 3. Deploy the projects and load their data

Forms and data are separate steps with different accounts, each a flag of the same script: `--only deploy` and `--only media`
create the project (the manager's token: `--as manager`); `--only submit` sends the records (the enumerator's token, which
needs "Add submissions" on the project; `--collector` gives it). `--ssv-version` picks the form version (default 1.2.0).

### Cassava trial (CAS): 1,820 plot visits

```sh
D=forms/cassava-trial-CAS/data          # the data files are not in git: copy them here
CAS=(library/deploy_cas_pvam.py --ssv-version $V --form CAS --data $D --plots $D/plots.csv --site ibadan "IITA Ibadan")

./run.sh "${CAS[@]}" --dry-run                                             # writes ./deploy_out/CAS; sends nothing
./run.sh --as manager "${CAS[@]}" --only deploy --collector ENUMERATOR_USERNAME   # --no-collector grants nobody
./run.sh --as manager "${CAS[@]}" --only media                             # attach plots.csv, redeploy
./run.sh "${CAS[@]}" --only submit                                         # data, as the enumerator
```

The project is "BioSSA Season 02 WB3 Cassava 2024 CAS1 (SSV v1.2.0)". Rerunning `submit` skips records already sent; `--start N`
resumes. `--update` redeploys a changed form into the existing project and keeps its submissions. The plot register is the
media file `plots.csv` that the form's `pulldata('plots', …)` lookups read; by hand: project → Settings → Media → upload it,
then redeploy. More: `forms/cassava-trial-CAS/README.md`, `forms/cassava-trial-CAS/reference/CAS_PVAM_UPLOAD_RUNBOOK.md`.

### Sending as an enumerator with their personal link only

Enumerators have no Kobo account: the platform gives each a **data-collector link**. Its web form address
(`https://ee.<domain>/x/<id>`) is a page in a browser and cannot be scripted, but the same link also has a
**KoboCollect server address**, `https://kc.<domain>/collector/<token>` (the Forms page's "KoboCollect server URL" copy
button, and the line in the email they receive). That address is an OpenRosa endpoint whose token is the credential, so the
submit step needs **no `KOBO_SUBMIT_TOKEN`, no API key and no Kobo account**:

```sh
./run.sh "${CAS[@]}" --only submit --collector-link https://kc.example.org/collector/<token>
./run.sh library/deploy_sev.py --ssv-version $V --only submit --project aid_i_glr --collector-link https://kc.example.org/collector/<token>
```

(or `KOBO_COLLECTOR_URL=…` in `.env`). The form is found from the address (a collector reaches exactly one form), the project
must already be deployed and the person assigned to it in the platform, and every record is logged under that collector's
name, so use a collector made for the load rather than a real enumerator's link. Rotating the link (platform: *new link*)
stops the old address working. The `--collector-link` form needs `--form CAS|PVM` (or `--project` for SEV).

### Scaling-event reports (SEV): 3 projects, 8 events

```sh
S=library/deploy_sev.py     # the form is the 1.2.1 one: v1.2.0 plus block 27 PRG; use V=1.2.1 here
./run.sh $S --ssv-version $V --dry-run
./run.sh --as manager $S --ssv-version $V --only deploy --collector ENUMERATOR_USERNAME
./run.sh $S --ssv-version $V --only submit
```

More, including the data's origin: `forms/scaling-events-SEV/README.md`.

## 4. Check, and the warehouse

The CAS project holds 1,820 records and the SEV projects 6, 1 and 1. `verification/` lists every check. The warehouse
(`warehouse/INSTALL.md`) is optional for the upload and has its own setup.

## Rebuild the library of a version

The blocks, vocabulary and crosswalk of v1.2 are generated; rebuild them (and check) from `library/`:

```sh
cd library
../.venv/bin/python build_blocks_v1_2.py        # vocabulary/v1.2/vocabulary.json and all 27 blocks
../.venv/bin/python build_crosswalk_v1_2.py     # vocabulary/v1.2/crosswalk.csv
python3 ../warehouse/generate_views.py ../vocabulary/v1.2/crosswalk.csv > ../vocabulary/v1.2/views.sql
for f in ../vocabulary/v1.2/library-blocks/*.xlsx; do xls2xform "$f" /tmp/x.xml; done    # pyxform
```

## Add a new SSV version

1. Create `vocabulary/v<next>/` with `library-blocks/`, `vocabulary.json`, `crosswalk.csv` (from a new `build_blocks_v…` /
   `build_crosswalk_v…` that writes there, as the v1.2 ones do).
2. For each project, add `forms/<project>/v<next>/<form>.xlsx`.
3. Load with `$L load <next>` and deploy with `--ssv-version <next>`. No script changes are needed.

## Notes

* **Research data is not in git** (`.gitignore`): the visits, plot register, scaling-event exports, flagged values and the
  dry-run XML stay on the machine that does the load.
* Library items are private to their owner until shared (`share`).
* Scripts read their settings from the environment; to run one without `run.sh`: `set -a; . ./.env; set +a`.

## Troubleshooting

| Symptom | Cause and fix |
|---|---|
| Library load: "did not finish in 2 minutes" | The Kobo background worker (Celery) is not running. Restart it and rerun; loaded blocks are skipped. |
| Load stops with "the server's answer has no task id" | The server answered an upload oddly. The loader retries three times, then stops with the answer; rerun. |
| `no blocks folder for v…` / `no forms for SSV v…` | the version has no `vocabulary/v<MAJOR.MINOR>/` or `forms/<project>/v<MAJOR.MINOR>/` folder |
| `check_server.py`: the enumerator is a superuser | Use a regular account's token for `KOBO_SUBMIT_TOKEN`. |
| Submit: 403 | The enumerator lacks "Add submissions": rerun `--only deploy --collector USER`, or share the project with them. With `--collector-link`: the address is wrong, or the link was rotated or revoked. |
| Designers do not see the blocks | The collection is not shared with them: `share $V --all`. |
| `check_server.py`: form list fails with a superuser's token | Orphaned form records on the server break the superuser's list; enumerators are not affected. |
| A script talks to kf.kobotoolbox.org | `KOBO_URL` is not set in `.env` |
| `SSLError` / certificate verify failed | certificate from a private authority: set `REQUESTS_CA_BUNDLE` in `.env` |
