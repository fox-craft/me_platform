# Runbook: loading the SSV library, projects and synthetic data into KoboToolbox

> **SSV v1.2.** This runbook loads the v1.2 library as 23 per-module
> collections. To load the current version instead, use
> `load_library_version.py load 1.2.0` (27 whole-module blocks into one collection,
> "SSV v1.2.0") and `load_library_version.py supersede 1.3`, as set out in
> `../LIBRARY_VERSIONING.md`; the token set-up in section 2 is the same. The two
> v1.2 example projects are deployed by `examples/deploy_cas_pvam.py --v12 --form CAS` (cassava
> trial) and `examples/deploy_sev_v12.py` (scaling-event report). After any
> redeployment, reload the form in the browser: Enketo keeps the old version
> until the page is reloaded.

This runbook loads three things into a KoboToolbox server, either an account on
the hosted service (kobotoolbox.org) or your own self-hosted instance:

1. the **question library**: 23 collections, one per vocabulary module, with
   271 questions and blocks (`../library-collections/*.json`);
2. the **21 projects**, the source questionnaires rebuilt from the library
   blocks (`examples/*_from_blocks.xlsx`);
3. **synthetic submissions** for every project, about 1,450 in all. Every value
   is made up and belongs to no real person.

Three scripts do the work: `load_module_collections.py` loads the library,
`deploy_projects.py` creates and deploys the projects, and
`synth_submissions.py` generates and sends the records. The data generator
uses a fixed seed for each project (`--seed 2026`), so every server gets the
same answers. Each record still gets a new instance ID, and each project gets
a new UID on each server.

Run every command from the `library/` folder.

## 1. Before you start

| Item | Notes |
|---|---|
| Owner account | Your account. It owns the library collections and the projects. |
| Collector account | A second, regular account (e.g. `yourname_synth`) that sends the synthetic records. Their `_submitted_by` is that account, so they are easy to filter out or delete. You can send them as the owner instead, but then they can't be told apart from real records. |
| Server | Global: `https://kf.kobotoolbox.org` and `https://kc.kobotoolbox.org`. EU: `https://eu.kobotoolbox.org` and `https://kc-eu.kobotoolbox.org`. Use the one where your account was created. Self-hosted: your KPI and KoboCAT addresses, e.g. `https://kf.example.org` and `https://kc.example.org`. |
| Superusers | Kobo refuses submissions from a superuser. On a self-hosted instance the owner is often the superuser created at install, so the records must come from the collector account, which must be a regular (non-superuser) user. |
| Plan limits | Hosted only: the free Community plan allows 5,000 submissions a month. Check your current plan's limits under Account Settings → Plans before you start. The full run sends about 1,450 records. |
| Python | Python 3 with `requests` and `openpyxl` (`pip install requests openpyxl`). |

If the owner account already has real projects, decide now whether the
synthetic projects should sit next to them. The project names end in "(SSV)",
and their description says they were rebuilt from the library blocks, but
nothing in the title says the data is synthetic. A separate owner account used
only for testing keeps them apart.

## 2. Store the tokens

Get each account's API token from Account Settings → Security → API key. Save
each token in a file that only you can read. Don't paste tokens into the
command line, into a shared terminal log or into a chat.

```sh
mkdir -p ~/.kobo && chmod 700 ~/.kobo
# paste the token, press Enter, then Ctrl-D
cat > ~/.kobo/owner_token  && chmod 600 ~/.kobo/owner_token
cat > ~/.kobo/synth_token  && chmod 600 ~/.kobo/synth_token
```

Set the server for the session (the hosted global server shown; put your own addresses here for a self-hosted instance):

```sh
export KOBO_URL=https://kf.kobotoolbox.org
export KC_URL=https://kc.kobotoolbox.org
```

Check that both tokens work. This prints only the username:

```sh
for t in owner_token synth_token; do
  curl -s -H "Authorization: Token $(cat ~/.kobo/$t)" "$KOBO_URL/me/" \
    | python3 -c 'import json,sys; print(json.load(sys.stdin).get("username"))'
done
```

## 3. Load the question library

```sh
KOBO_TOKEN=$(cat ~/.kobo/owner_token) python3 load_module_collections.py
```

The script prints one line per collection ("loaded SSV v1.2 · 01 ADM ...: N items -> URL"). Check
in the web UI under Library that there are 23 collections tagged `ssv`. A
collection that already exists is skipped, so the script is safe to rerun.
`--replace` deletes a collection and reloads it; anything added to it by hand
is lost.

The library is for building new forms (Add from Library). The projects in the
next steps don't depend on it, so this step can also be done last or skipped.

The whole-module blocks in `../library-blocks/*.xlsx` aren't loaded by a
script. To add one as a single library block, use Library → New → Upload and
choose the file.

## 4. Pilot with one project

Start with one small project so that any difference between your server
and the instance the scripts were tested on shows up before all 21 are created.

**4a. Deploy it.** Don't use `--replace` (see step 8).

```sh
KOBO_TOKEN=$(cat ~/.kobo/owner_token) python3 deploy_projects.py AC
```

The script prints the project URL, which contains its UID
(`.../#/forms/<UID>/summary`).

**4b. Dry run.** Build the submission XML locally, without sending it, to
check that the generator works with the deployed form:

```sh
KOBO_TOKEN=$(cat ~/.kobo/owner_token) python3 synth_submissions.py AC --dry-run
ls synth_out/AC | head
```

**4c. Let the collector account submit.** Replace `<UID>` and
`<collector_username>`:

```sh
curl -s -o /dev/null -w "%{http_code}\n" -X POST \
  -H "Authorization: Token $(cat ~/.kobo/owner_token)" \
  -H "Content-Type: application/json" \
  "$KOBO_URL/api/v2/assets/<UID>/permission-assignments/" \
  -d "{\"user\": \"$KOBO_URL/api/v2/users/<collector_username>/\",
       \"permission\": \"$KOBO_URL/api/v2/permissions/add_submissions/\"}"
```

`201` means the permission was granted. You can do the same in the web UI:
project → Settings → Sharing → add the user with "Add submissions".

**4d. Send a few records.**

```sh
KOBO_TOKEN=$(cat ~/.kobo/owner_token) \
KOBO_SUBMIT_TOKEN=$(cat ~/.kobo/synth_token) \
python3 synth_submissions.py AC --count 5
```

**4e. Check them.** Open the project's Data → Table view. Confirm that:

- the 5 records are there and `_submitted_by` is the collector account;
- repeat groups and calculated fields are filled in;
- the record opens in the Enketo edit view without validation errors.

If submissions fail with 401 or 403, the permission in 4c is missing or the
collector token is wrong. If they fail with 404, check `KC_URL` (it must be
the `kc` server that matches `KOBO_URL`).

**4f. Clear the pilot records** and send the full set. `--clear` deletes the
project's existing submissions first:

```sh
KOBO_TOKEN=$(cat ~/.kobo/owner_token) \
KOBO_SUBMIT_TOKEN=$(cat ~/.kobo/synth_token) \
python3 synth_submissions.py AC --clear
```

## 5. Deploy the remaining projects

```sh
KOBO_TOKEN=$(cat ~/.kobo/owner_token) python3 deploy_projects.py
```

Projects that already exist (AC) are skipped. Then grant the collector
"Add submissions" on each new project. This loop finds the UIDs by name and
prints the HTTP status for each (expect `201`):

```sh
KOBO_TOKEN=$(cat ~/.kobo/owner_token) COLLECTOR=<collector_username> python3 - <<'EOF'
import os, requests
from deploy_projects import KOBO_URL, PROJECTS, existing_projects
s = requests.Session()
s.headers["Authorization"] = f"Token {os.environ['KOBO_TOKEN']}"
have = existing_projects(s)
for code, _src, name, form, _c in PROJECTS:
    if not form or name not in have:
        continue
    uid = have[name][0]["uid"]
    r = s.post(f"{KOBO_URL}/api/v2/assets/{uid}/permission-assignments/", json={
        "user": f"{KOBO_URL}/api/v2/users/{os.environ['COLLECTOR']}/",
        "permission": f"{KOBO_URL}/api/v2/permissions/add_submissions/"})
    print(code, r.status_code)
EOF
```

## 6. Send the synthetic data

```sh
KOBO_TOKEN=$(cat ~/.kobo/owner_token) \
KOBO_SUBMIT_TOKEN=$(cat ~/.kobo/synth_token) \
python3 synth_submissions.py
```

Projects that already have records (AC) are skipped. The script stops at the
first rejected submission and prints the server's reply. Fix the cause, then
rerun with only the codes that are left, e.g. `python3 synth_submissions.py
ICT AOS --clear`.

**Earlier years (optional).** The records above are dated in the last two
weeks. To give the dashboard a trend, add a round for each earlier year. Each
record's interview time goes into the form's `start`, `end` and `today`
fields, and the warehouse dates records by those, not by the upload time. Use a
different `--seed` per round, or each round repeats the same answers:

```sh
for y in 2023 2024 2025; do
  KOBO_TOKEN=$(cat ~/.kobo/owner_token) \
  KOBO_SUBMIT_TOKEN=$(cat ~/.kobo/synth_token) \
  python3 synth_submissions.py --append --year $y --seed $y --min 20 --max 60
done
```

## 7. Verify

Count the projects and records:

```sh
KOBO_TOKEN=$(cat ~/.kobo/owner_token) python3 - <<'EOF'
import os, requests
from deploy_projects import PROJECTS, existing_projects
s = requests.Session()
s.headers["Authorization"] = f"Token {os.environ['KOBO_TOKEN']}"
have, total = existing_projects(s), 0
for code, _src, name, form, _c in PROJECTS:
    if form and name in have:
        n = have[name][0].get("deployment__submission_count") or 0
        total += n
        print(f"{code:4} {n:4}  {name}")
print("projects:", sum(1 for p in PROJECTS if p[3] and p[2] in have), " submissions:", total)
EOF
```

Expect 21 projects and about 1,450 submissions, plus the earlier-year rounds if you sent them. Spot-check a few projects in the web UI, especially ICT and AOS
(calculated repeats and duplicate checks) and any project with cascading
location lists.

## 8. Rules and rollback

- **Every form needs the core fields.** Consent, region (`adm_adm1`), sex
  (`rsp_sex`) and a respondent ID (`rsp_program_id` or `rsp_roster_id`).
  `deploy_projects.py` refuses a form without them and prints what is missing.
  Check a form before you upload it by hand with
  `python3 deploy_projects.py --check my_form.xlsx`. Don't rename these fields.
- **Changed a form? Use `--update`.** `deploy_projects.py AC --update` loads the
  current form into the existing project and redeploys it as a new version. The
  project keeps its UID, name and submissions.
- **`--replace` deletes data.** `deploy_projects.py --replace` deletes the
  project of the same name together with all its submissions, and the new
  project gets a new UID. Use it only on projects that hold synthetic data,
  and grant the collector permission again afterwards.
- **`--clear` deletes all of a project's submissions**, not only the
  synthetic ones. Never use it on a project that also holds real data.
- **Removing everything:** delete the 21 "(SSV)" projects in the web UI
  (Projects → select → Delete), and the 23 SSV collections under Library.
  This also deletes the projects' submissions and can't be undone.
- **Removing only the synthetic records:** filter the Data table on
  `_submitted_by` = the collector account, select all and delete.
- **Revoking access:** when you are done, delete the collector account's API
  token or the account itself.
