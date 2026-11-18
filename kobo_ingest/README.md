# SSV v1.3 Library and BioSSA CAS1 data: upload package for a self-hosted KoboToolbox

This package loads two things into a **KoboToolbox server you run yourselves** (for example with
[kobo-install](https://github.com/kobotoolbox/kobo-install) on a Linux VM in Azure):

1. **Standardized Survey Vocabulary (SSV) v1.3**, the latest version: 25 Question Library blocks in a collection
   named `SSV v1.3`.
2. **BioSSA Season 02 WB3 Cassava 2024 CAS1**: the cassava field-trial form rebuilt from the v1.3 blocks, deployed as
   a project, with its plot register and the migrated legacy data (1,820 plot visits on 140 plots).

The steps assume an **empty server**: no SSV Library and no cassava project yet. The two parts are independent and
can run in either order. The scripts only use KoboToolbox's own API; nothing on the server is modified by hand.

```
Upload/
├── README.md                     this file
├── requirements.txt              Python packages (requests, openpyxl)
├── check_server.py               read-only pre-flight check of the server, tokens and accounts
├── 1-vocabulary-v1.3/
│   ├── library-blocks-v1.3/      25 XLSForm blocks (01 ADM … 25 PRG), README and CHANGELOG vs v1.2
│   ├── library/load_library_version.py   uploads the blocks with versioned names, tags and a collection
│   ├── library/build_prg_block.py        rebuilds block 25 PRG (programme, project, KPI) from library/prg_options/*.csv
│   ├── vocabulary_v1.3.json      the vocabulary (modules, variables, code lists)
│   ├── crosswalk_v1.3.csv        variable → warehouse/KPI mapping, incl. aliases for the legacy CAS paths
│   └── LIBRARY_VERSIONING.md     naming, tagging and supersession rules for the Library
└── 2-cassava-trial-CAS/
    ├── library/examples/cas_from_blocks_v13.xlsx   the form (XLSForm)
    ├── library/examples/deploy_cas_pvam.py         deploys the form, attaches plots.csv, submits the data
    ├── library/*.py                                helpers the deploy script imports
    ├── data/
    │   ├── cas_visits.csv            1,820 plot visits (one row per submission, v1.3 question paths)
    │   ├── cas_plants.csv            9,520 per-plant rows (repeat trl_plants)
    │   ├── cas_harvest_fractions.csv 1,120 harvest-fraction rows (repeat trl_hv_fractions)
    │   ├── plots.csv                 140-plot register, read by the form's pulldata lookup (media file)
    │   └── v13_check.txt             validation: every column and code matches the form (RESULT: OK)
    └── reference/
        ├── migration_issues.csv      every assumption, unit conversion and flagged value from the migration
        ├── MIGRATION_NOTES.md        how the legacy export was reshaped
        └── CAS_PVAM_UPLOAD_RUNBOOK.md  older runbook (written for v1.2); use the commands in this README
```

## Before you start

### On the KoboToolbox server

* **Working subdomains.** A kobo-install server has a main (KPI) address, a submission (KoboCAT/OpenRosa) address and
  an Enketo address, by default `kf.`, `kc.` and `ee.` of your domain. You need the first two; Enketo is needed to open
  the web form and preview it.
* **Background worker running.** Kobo processes each Library upload in a background worker (Celery). If it is not
  running, every block upload stalls and the loader stops with "did not finish in 2 minutes".
* **Two accounts.**
  * An **owner** account that will own the Library and the project.
  * A second, **regular (non-superuser) loader** account that sends the data. Kobo refuses submissions from a
    superuser, and the first account on a new install usually is one. The deploy step gives this account
    "Add submissions" on the project.
* **Upload size.** Submissions are small (one plot visit each); the default limits are enough.

### On the machine that runs the scripts

Any Linux machine with Python 3 that can reach the server over HTTPS: the VM itself, or a machine on the same
virtual network or VPN if the server is not public.

```
cd Upload
python3 -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt
```

Store the two API tokens (each account: Account settings → Security → API key) outside this folder, and set the
server addresses:

```
mkdir -p ~/.kobo && chmod 700 ~/.kobo
echo 'OWNER_TOKEN'  > ~/.kobo/owner_token  && chmod 600 ~/.kobo/owner_token
echo 'LOADER_TOKEN' > ~/.kobo/loader_token && chmod 600 ~/.kobo/loader_token

export KOBO_URL=https://kf.example.org          # your server's main address (required: the default is the public server)
export KC_URL=https://kc.example.org            # submission address; only if it is not KOBO_URL with kf. -> kc.
export KOBO_TOKEN=$(cat ~/.kobo/owner_token)
export KOBO_SUBMIT_TOKEN=$(cat ~/.kobo/loader_token)
```

**Certificates.** The scripts check the server's HTTPS certificate. If it comes from a private or internal
certificate authority, point Python at that authority's certificate instead of turning the check off:

```
export REQUESTS_CA_BUNDLE=/path/to/internal-ca.pem
```

**Gateways.** If an Azure Application Gateway, Front Door or another proxy sits in front of the server, it must pass
the `Authorization` header through unchanged.

### Check the server

```
python3 check_server.py
```

It only reads from the server. It checks that the main address answers, that the owner token is accepted, that the
submission address answers (and suggests the right `KC_URL` if it does not), and that the loader account is not a
superuser. Fix anything marked FAIL before going on.

## 1. Load the Library (SSV v1.3)

```
cd 1-vocabulary-v1.3/library
python3 load_library_version.py load 1.3 --dry-run     # lists what will be uploaded; changes nothing
python3 load_library_version.py load 1.3               # upload (safe to re-run: existing blocks are skipped)
python3 load_library_version.py status                 # what is on the server now
```

The blocks are named `SSV v1.3 · 01 ADM` … `SSV v1.3 · 25 PRG`, tagged `ssv, ssv-v1.3, ssv-<module>`, and placed in
the collection `SSV v1.3` on the owner's account. On an empty server there is nothing else to do; the
`supersede` command in `LIBRARY_VERSIONING.md` is only for servers that already hold an older version.

**Give the form designers access.** The collection belongs to the owner account. Open it in the Library and share it
(the person icon on the collection's page) with each designer's account, or make it public on the server. Designers
who cannot see it in **Add from Library** have not been given access yet.

**Without the script:** Library → New → Upload, one `.xlsx` from `library-blocks-v1.3/` at a time. Kobo then names
each block after its file, with no tags or collection.

## 2. Deploy the cassava form and load its data

Run from `2-cassava-trial-CAS/library/examples/`. `ibadan "IITA Ibadan"` is the trial site's code and label; it
becomes the form's single trial-site option and is stamped on every record. Replace `LOADER_USERNAME` with the
loader account's user name.

```
cd 2-cassava-trial-CAS/library/examples
D=../../data

# 0. dry run: writes the 1,820 submission XMLs to ./deploy_out/CAS without touching the server
python3 deploy_cas_pvam.py --v13 --form CAS --data $D --plots $D/plots.csv --site ibadan "IITA Ibadan" --dry-run

# 1. create and deploy the project "BioSSA Season 02 WB3 Cassava 2024 CAS1 (SSV v1.3)",
#    and give the loader account "Add submissions"
python3 deploy_cas_pvam.py --v13 --form CAS --data $D --plots $D/plots.csv --site ibadan "IITA Ibadan" \
        --only deploy --collector LOADER_USERNAME

# 2. attach the plot register (plots.csv) and redeploy
python3 deploy_cas_pvam.py --v13 --form CAS --data $D --plots $D/plots.csv --site ibadan "IITA Ibadan" --only media

# 3. submit the data (uses KOBO_SUBMIT_TOKEN and KC_URL)
python3 deploy_cas_pvam.py --v13 --form CAS --data $D --plots $D/plots.csv --site ibadan "IITA Ibadan" --only submit
```

Each submission's ID is derived from the project and the legacy record, so re-running `submit` after a timeout or a
502 does not create duplicates (resent records are reported as duplicates and skipped). `--start N` resumes from
record N. When it finishes, the project holds **1,820 submissions**.

**Check it:** open the project's **Data** tab (1,820 records), then **Form → Open** and enter plot ID `001`; the plot
details should read NG, 2024, 2, CAS, 001. Close the web form without submitting.

**Uploading the form by hand** (New project → Upload an XLSForm → `cas_from_blocks_v13.xlsx`) also works, but the
trial-site list is then a placeholder, you must attach `data/plots.csv` under Settings → Media and redeploy yourself,
and the data still needs step 3.

## About the data

* It is the legacy BioSSA Season 02 export reshaped to v1.3: one submission per plot visit, per-plant and
  harvest-fraction measurements in repeat groups, `adm_mode = field_measurement`, `adm_ssv_version = 1.3`.
* Kobo cannot backdate `_submission_time`; the real visit date is in `adm_date` (and `start`, `end`, `today`).
* `reference/migration_issues.csv` lists every change made on the way. The main ones:
  - harvest sub-sample masses recorded in kg under a "g" label were converted to g;
  - the harvest sample date (140 records) was taken from the legacy "Soil Sampling Date" field, a mapping by inference;
  - 5 visits have a collection date after their submission time (kept, flagged for review);
  - 530 visits have GPS accuracy worse than 10 m (kept; the form shows only a hint for this).

## Troubleshooting

| What you see | Likely cause | Fix |
|---|---|---|
| A script talks to kf.kobotoolbox.org | `KOBO_URL` not set in this shell | `export KOBO_URL=https://kf.<your domain>` |
| `SSLError` / certificate verify failed | Certificate from a private authority | `export REQUESTS_CA_BUNDLE=/path/to/ca.pem` |
| `401` or "Invalid token" | Token from another server, or the wrong account | Create the token on this server, in the right account |
| Library load: "did not finish in 2 minutes" | KPI background worker (Celery) not running | Check the KPI worker container's logs and restart the server (kobo-install: `python3 run.py`), then re-run `load 1.3` |
| Submit step: connection error or 404 on `/submission` | Wrong submission address | Run `check_server.py`; set `KC_URL` as it suggests |
| Submit step: `403` | Loader account lacks "Add submissions", or is a superuser | Re-run step 1 with `--collector`; use a regular account |
| Web form or preview will not open | Enketo (`ee.`) not configured | Check the Enketo address in your kobo-install settings |
| Designers do not see `SSV v1.3` in Add from Library | Collection not shared with them | Share the collection from its page, or make it public |
