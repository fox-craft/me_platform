# Loading the legacy BioSSA cassava and pVAM KII data into the SSV v1.2 structure

Companion to `migrate_legacy_cas_pvam.py`, which reshapes the two KoboToolbox
exports (labels version, 2026-09-03) into the paths of `cas_from_blocks.xlsx`
and `pvam_from_blocks.xlsx` and writes an issues file. Run:

    python3 migrate_legacy_cas_pvam.py <BioSSA export.xlsx> <KII export.xlsx> out/

Outputs: `cas_visits.csv` (1,820 plot visits), `cas_plants.csv` (9,520 per-plant
rows), `cas_harvest_fractions.csv` (1,120 rows: 140 harvests × 8 fractions),
`pvam_interviews.csv` (19 interviews), `migration_issues.csv` (every
transformation, assumption and constraint failure, one row each).

## 1. What the exports showed that the previews did not

* **Both legacy forms are one submission holding a repeat.** The cassava form
  has 13 submissions (one per enumerator-day) each with a `Plot_data` repeat of
  140 plots; the KII guide has 23 submissions with an `afresh` repeat of one
  interview each (4 submissions are empty). The rebuilt forms are one
  submission per plot visit and per interview, which is what the warehouse
  counts. Loading is therefore a **reshape**: each repeat row becomes a record,
  and `legacy_submission_id` / `legacy_index` keep the lineage.
* The cassava form already had a hidden plot register (`country_out`,
  `year_out`, `treatment_out`, `replicate_out`, `unique_id`), which maps
  directly onto `plt_country … plt_unique_id`, `adm_study_arm`, `adm_study_rep`.
  Only 140 of 1,820 visits used the barcode; the scanned value is the unique ID
  (`NG202402CAS001`), not the 3-digit plot ID, so `plt_plot_id` is taken from
  `plot_id_out` whichever entry route was used.
* Three legacy form versions each (`__version__`); the labels export flattens
  them, so column names are stable.

## 2. Two ways to load, and which to use

**Route A — warehouse only (recommended for the legacy records).** The
`ssv-warehouse` crosswalk already coalesces several source paths per
variable (`generate_views.py`: "paths coalesce in file order"). Add rows that
map the *legacy* Kobo paths to the new variables (the `kobo_path` of the
legacy question, `repeat_group = Plot_data` or `afresh`), pull the legacy
asset with `kobo_sync.py`, and the views unify old and new. The reshape then
happens in SQL: legacy records appear in the repeat views
(`v_plt_plt_plants`-style), new ones at submission level, and a UNION view
presents both as one table of plot visits. Nothing is re-submitted, the
audio stays where it is, and the legacy form keeps its audit trail.
Transformations that are not a rename (unit conversion, yes/no recoding,
the measures list rebuilt from the 0/1 columns) go into the view SQL, as the
S9→S21 collapse does elsewhere.

**Route B — re-submit into the new form.** Convert the CSVs to XML
submissions (one per row, repeats nested) and post them to the new asset
with the KoboToolbox submissions API (`/api/v1/submissions`), re-attaching
the audio files. This gives one asset for old and new data, but the records
lose their original `_submission_time`, every row must pass the new
constraints (so the issues below must be fixed first, not just flagged),
and 19 interviews' recordings must be downloaded and re-uploaded. Use it only
if the team wants the legacy data visible inside the new project in
KoboToolbox; otherwise Route A.

Either way, the migrated rows should carry a provenance column
(`legacy_submission_id`, and a `vocab_version` / `source_form` tag in the
warehouse), so a dashboard number can be traced to the form that produced it.

## 3. Considerations for validity in the new structure

### Core fields the legacy forms never collected
| Field | Legacy | What the migration does |
|---|---|---|
| `adm_consent`, `adm_consent_record` (KII) | not recorded; the guide only says "consent for recording" | set `yes` because every interview is recorded — **assumed**, confirm with the field team |
| `rsp_sex` (KII; core, required) | absent | blank; fill from the KII plan (names are known) |
| `adm_adm1` / `adm_adm2` (KII) | absent | state = Kaduna from the study title; LGA blank |
| `pro_org_name`, `pro_org_focus` (KII) | absent (only the section type) | blank; fill from the KII plan |
| `adm_adm1` trial site (cassava; required) | absent; GPS clusters at 7.49 N 3.88 E | blank; set once for the whole dataset after the site list is defined |
| `plt_rater` (cassava) | n/a | `enumerator` |

### Values that fail a constraint of the new form
* **Sub-sample masses**: labelled "g" in the legacy form but recorded in kg
  (median 0.50, one value 503.6). 699 values are converted ×1000 and flagged;
  the one true-gram value is left. The owners should confirm the lab's scale.
* **`pro_pvam_share_pct` = 174** on the only seed-company interview: a
  percentage over 100. Kept and flagged — probably tonnes, or a typo.
* **5 collection dates after the submission time** (2026-04, 2026-06 in a
  2026-01 submission): the new form rejects future dates. Keep, review.
* **530 GPS points with accuracy worse than 10 m**: a hint, not a constraint;
  flagged so the team knows the plot locations are approximate.
* **WAP outliers** (4, 11, 27, 35, 38, 48, 49 appear once each against
  rounds of 6, 10, 12 … 43): within range, so not flagged by the form, but a
  consistency check against `adm_date` per visit round will catch them. Worth
  adding to `checks.sql`.

### Coded questions that the legacy form answered by recording
Seven new questions take a scale or a number where the KII guide took audio:
`use_pvam_share` (S17), `kno_farmer_aware` (S26), `use_supported_n`,
`kno_pvam_aware` (S1), `fsn_maize_freq` (S21), `per_pref_type`,
`kno_health_benefit` (S1). The migration leaves them blank, keeps the audio
in the `_rec` companion, and flags each one: they must be **coded from the
transcript**, not inferred. The same applies to `frm_land_unit` for the one
association (farm size "5", unit unknown) and to the extension agent's
"approximately how many farmers" (audio → integer).

### Records to exclude
* 4 empty KII submissions (no interview row) are dropped.
* 5 interviews whose "Name of KII" is `X`, `Sample`, `Kys`, `Gggg`, `This is
  a test` are flagged `legacy_test_record = yes`; 14 real interviews remain
  (10 NAR, 2 HarvestPlus, 2 extension, 2 women's FGD, 1 each association,
  processor, seed company — minus the tests).

### Shared questions in the KII form
Where seven legacy sections asked the same concept, the new form has one
variable (`nds_challenge_rec`, `nds_improve_rec`, `use_motivation_rec` …).
The migration maps each section's column onto it, so the dataset has one
column per concept; the section is recoverable from `rsp_role`.

### Audio
Recordings live as attachments of the legacy asset; the `_url` columns
point to them. With Route A they stay there (the `_rec` variable holds the
file name, as in the new form). With Route B they must be downloaded with
an API token and re-attached to each new submission.

### Repeat-group shape (cassava)
* 19 fixed plant columns → `plt_plants` rows (`plant_no` 1–9). Stems and
  leaves exist for plants 1–5 only; 9,520 rows result.
* 17 harvest columns → 8 `plt_hv_fractions` rows per harvest with
  `hv_mass_unit` = kg (g for feeder roots) and `hv_sample_mass_g` where the
  fraction was sub-sampled.
* The legacy "Soil Sampling Date" inside the harvest group is loaded as
  `plt_hv_sample_date` (140 rows, flagged); the real soil-sampling section was
  never used in this season.
* No pest-and-disease records exist (3 visits ticked it, all "No"), so the
  disease/pest repeats are empty for the legacy season.

## 4. Deploying to KoboToolbox (Route B, automated)

`../../deploy_cas_pvam.py` (in `library/examples/`) deploys both forms as
projects on a Kobo server and sends the migrated records as submissions,
following `KOBO_RUNBOOK.md` (owner token for the projects, a regular
collector account for the submissions; tokens in `~/.kobo/`, never in a
chat or a shell log). Unzip the migration output into
`legacy_migration/out/` first, then from `library/examples/`:

    export KOBO_URL=https://kf.kobotoolbox.org
    python3 deploy_cas_pvam.py --dry-run --site ibadan "IITA Ibadan" --skip-tests     # XML only, no server
    KOBO_TOKEN=$(cat ~/.kobo/owner_token) KOBO_SUBMIT_TOKEN=$(cat ~/.kobo/synth_token) \
      python3 deploy_cas_pvam.py --site ibadan "IITA Ibadan" --skip-tests --collector <collector_username> --with-audio

`--site` names the one trial site (the legacy form had none; GPS puts the
plots at 7.49 N 3.88 E) and the treatment list is set to the codes in the
data. `--with-audio` re-attaches the 14 interviews' recordings from the
legacy project (needs the owner token of that project; `KOBO_LEGACY_TOKEN`
if it is another account). The seven audio answers that the new form
codes (`use_supported_n_rec` and the like) are sent as extra nodes: Kobo
keeps them in the record but they are not form questions, so they show in
the JSON export, not in the table. 1,834 submissions count against the
monthly plan limit.
