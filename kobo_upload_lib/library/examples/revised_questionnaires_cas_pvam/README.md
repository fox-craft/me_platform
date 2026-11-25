# Revised questionnaires — BioSSA cassava trial form and pVAM KII guide, rebuilt on SSV v1.2

Two questionnaires re-expressed in the Standardized Survey Vocabulary v1.2
(October 2026), assembled from the question-library blocks by builder scripts
in the parent folder, in the same way as the three forms in
`../revised_questionnaires/`. Neither source instrument was among the
twenty-one the vocabulary was built from, so both are pilots in the sense of
section 7.3 of the vocabulary document: they use what the library has and
propose the rest for v1.3.

| Questionnaire | Source code | Builder | XLSForm | Printable copy | Questions |
|---|---|---|---|---|---|
| BioSSA Season 02 WB3 Cassava 2024 CAS1 (field-trial plot measurements) | CAS | `../build_cas_form.py` | `cas_from_blocks.xlsx` (+ `plots.csv`) | `CAS_revised_questionnaire.docx` | 43 in 11 groups, 4 repeats |
| KII guide: pVAM consumption and aflatoxin/fumonisin exposure, Northern Nigeria | PVM | `../build_pvam_form.py` | `pvam_from_blocks.xlsx` | `PVAM_revised_questionnaire.docx` | 70 in 11 groups |

Both XLSForms pass `xls2xform` with ODK Validate and carry a `settings`
sheet, so they import into KoboToolbox as forms. Rebuild either with
`python3 ../build_cas_form.py` / `python3 ../build_pvam_form.py` from
`library/examples/`. `crosswalk_additions.csv` holds the 102 question paths
that `crosswalk.csv` does not yet know; append it and regenerate the views as
for the earlier additions.

## A. BioSSA cassava trial form

**What it is.** Not an interview: an enumerator scans an enumerator barcode and
a plot barcode, ticks which measurements are taken on this visit (weeks after
planting), and records them. The plot register (country, year, season, crop,
plot number, treatment, rep, unique ID) is looked up from the plot ID.

**Profile.** Nearest is *Site / plot screening* (ADM, RSP light, PLT, CLS),
with the consent-waived administrative mode of the agent-monitoring forms.

**The spine.** Three core fields are exempted explicitly (`ssv_exempt`):
consent (no respondent), sex (no respondent) and the respondent ID (the unit
of observation is a plot, identified by `plt_plot_id`). `adm_adm1` is the
trial site (placeholder list; replace with the trial's sites) and `adm_gps`
the plot location. Treatment and replicate are study-design metadata
(section 3.4): `adm_study_arm` and the companion `adm_study_rep`, both pulled
from the register.

**Before → after.**

| Source question | After | Status |
|---|---|---|
| How will you enter the enumerator ID / scan / enter manually / welcome | `adm_enum_entry`, `adm_enum_scan`, `adm_enum_typed` → `adm_enum_id` (calculate) | Added companions; `adm_enum_id` kept |
| Weeks after planting | `plt_wap` | Added |
| What data will you collect today | `plt_measures` (select multiple; drives every section) | Added |
| Plot ID scan / manual; hidden plot details | `plt_id_entry`, `plt_id_scan`, `plt_id_typed` → `plt_plot_id`; register fields `plt_country … plt_unique_id` via `pulldata('plots', …)` | Added |
| Enter data collection date | `adm_date` (defaults to today) | Added (platform `today` kept) |
| Record GPS for plot | `adm_gps` | Mapped |
| Describe the unexpected events; date | `plt_observation` (block) + `plt_observation_date` | Mapped + added |
| What day was the yam planted | `plt_plant_date` — wording corrected to cassava | Added; source copy-paste fixed |
| Replanting date; plants replanted | `plt_replant_date`, `plt_replant_plants` (none exclusive) | Added |
| Number of plants in this plot | `plt_stand` | Mapped |
| Plant 1–9 height; stem number plant 1–5; living leaves plant 1–5 (19 questions) | One repeat `plt_plants` (9 instances when height is taken, else 5): `plant_height_cm`, `plant_stems_n`, `plant_leaves_n` | Restructured into a repeat (section 3.1) |
| SPAD | `plt_spad` | Added |
| Harvest: date; roots with rot; roots affected by pests | `plt_hv_date`, `plt_hv_rot` (S1), `plt_hv_pest_roots_n` | Added |
| Eight fresh-mass questions (kg/plot, feeder roots g/plot), three root counts, six lab sub-sample masses (17 questions) | One repeat `plt_hv_fractions` over the eight fractions: `hv_count` (root fractions), `hv_mass` + `hv_mass_unit`, `hv_sample_mass_g` (sampled fractions) | Restructured; value + unit (section 3.4) |
| Soil sampling date (inside the harvest-sampling group) | `plt_hv_sample_date` — read as the harvest-sampling date | Recoded; source label error |
| Pest and disease: any problem; disease/pest; how many; name and rate up to 5 | `plt_pd_any`, `plt_pd_type`, `plt_pd_disease_n` / `plt_pd_pest_n`, repeats `plt_pd_diseases` / `plt_pd_pests` with a codelist (`cas_diseases`, `cas_pests`, + other) and a severity rating on **S26** (rater = enumerator, `plt_rater`) | Added; scale from the library |
| Shoots cut off by pests | `plt_pd_shoots_cut_n` | Added |
| Soil sample date; microbial sampling date | `plt_soil_date`, `plt_micro_date` | Added |

Every count and measurement admits the reserved codes −97/−98/−99 and 0 is a
true zero (a dead plant has height 0). Dates cannot be in the future.

**Deploy with** `plots.csv` attached as a form media file (columns in the
sample file). Replace the `adm1` (sites) and `arm` (treatments) lists.

## B. pVAM key-informant interview guide

**What it is.** A qualitative KII guide with seven stakeholder sections; one
section applies per interview; nearly every answer is an audio recording.

**Profile.** Nearest is *Expert elicitation workshop* (ADM, RSP, PRO, CLS)
without ELI, plus the modules the questions belong to (FRM, KNO, USE, PER,
CMP, FSN, NDS).

**The spine.** Consent is recorded (the guide calls for it) with a companion
`adm_consent_record` for the recording; location is state + LGA; `rsp_role`
is the stakeholder type (the source's "what data will you collect today");
`rsp_sex` is added (missing in the source); the respondent ID is exempted
(informants are not on a program register). The "focal person" pre-fills,
which name individuals, are dropped: who was interviewed is `rsp_name`.

**Design choices.**

* Where several sections ask the same concept in different words, the form
  has one question whose prompt is a calculate keyed on `rsp_role`. The
  dataset gets one column per concept across all informant types:
  `pro_org_desc_rec`, `frm_varieties_rec`, `frm_seed_system_rec`,
  `frm_storage_rec`, `use_var_pref_rec`, `use_motivation_rec`,
  `per_accept_rec`, `cmp_pvam_quality_rec`, `nds_challenge_rec`,
  `nds_improve_rec`.
* Audio answers keep the module and concept of the question and take the
  suffix `_rec` (proposed convention, alongside `_oth` and `_txt`). The
  audio is required only when recording was consented; otherwise the
  questions stay on screen as the guide and `pvm_notes_txt` holds the key
  points.
* Coded answers replace open ones where a library scale fits, each with a
  `_rec` companion so nothing said is lost: proportion of farmers planting
  pVAM → **S17** (`use_pvam_share`); farmers' awareness rated by the
  extension agent → **S26** (`kno_farmer_aware`, rater = respondent); maize
  consumption frequency → **S21** (`fsn_maize_freq`); preferred maize type
  → coded list (`per_pref_type`); adoption rate → percentage
  (`use_adopt_rate_pct`); yes/no gates on S1 (`kno_pvam_aware`,
  `kno_health_benefit`, `pro_referral_ok`).
* Numbers are typed, not spoken: seed sold 2024/2025 in tonnes
  (`pro_seed_sold_t_2024/_2025`), pVAM share of sales (`pro_pvam_share_pct`),
  members (`pro_members_n`), farmers supported (`use_supported_n`, block
  variable), average farm size as value + unit (`frm_land`,
  `frm_land_unit`), FGD participants (`rsp_group_size`).

**Before → after, by section.**

| Section (source) | After |
|---|---|
| 1 Seed companies | `pro_org_desc_rec`, `frm_varieties_txt`, `pro_seed_sold_t_2024/_2025`, `pro_pvam_share_pct`, `pro_sales_channel_rec`, `pro_pvam_varieties_rec`, `pro_buyer_db_rec`, `pro_referral_ok`, `pro_sales_peak_rec`, `nds_challenge_prod_rec`, `per_accept_rec`, `use_motivation_rec`, `frm_area_pvam_rec`, `nds_challenge_adopt_rec`, `nds_challenge_rec`, `nds_improve_rec` |
| 2 HarvestPlus / CGIAR | `pro_org_desc_rec`, `out_adopt_trend_rec`, `use_var_pref_rec`, `use_motivation_rec`, `kno_data_rec`, `pro_processors_rec`, `exp_interventions_rec`, `nds_challenge_rec`, `nds_improve_rec` |
| 3 NAR partners | `kno_adapt_rec`, `kno_findings_rec`, `cmp_pvam_quality_rec` (inputs), `kno_trials_rec`, `kno_dissem_rec`, `nds_challenge_rec`, `nds_improve_rec` (research/policy actions) |
| 4 Maize Association / farmers' associations | `pro_members_n`, `frm_varieties_rec`, `frm_land` + unit, `use_var_pref_rec`, `frm_seed_system_rec`, `use_motivation_rec`, `use_pvam_share` (S17) + `_rec`, `frm_areas_rec`, `frm_storage_rec`, `nds_challenge_rec`, `nds_improve_rec` |
| 5 Processors | `pro_org_desc_rec` (products), `use_var_pref_rec`, `frm_seed_system_rec` (read as sources of grain), `cmp_pvam_quality_rec`, `nds_challenge_store_rec`, `nds_challenge_rec`, `nds_improve_rec` |
| 6 Extension agents | `pro_org_desc_rec` (coverage), `use_supported_n`, `kno_farmer_aware` (S26) + `_rec`, `per_accept_rec`, `use_adopt_rate_pct`, `nds_challenge_rec`, `nds_improve_rec` |
| 7 Women's groups (FGD) | `rsp_group_size`, `kno_pvam_aware` (S1) + `_rec`, `kno_local_name_rec`, `fsn_maize_freq` (S21), `per_pref_type` + `per_pref_why_rec`, `fsn_maize_forms_rec`, `frm_storage_rec`, `use_motivation_rec`, `kno_health_benefit` (S1) + `_rec`, `nds_challenge_rec`, `nds_improve_rec` |

## Proposed for vocabulary v1.3

1. **PLT trial-measurement sub-block** (from CAS): visit metadata
   (`plt_wap`, `plt_measures`), crop dates (`plt_plant_date`,
   `plt_replant_date`, `plt_replant_plants`), per-plant roster
   (`plt_plants`: height, stems, living leaves), `plt_spad`, harvest group
   (`plt_hv_*` with the biomass-fraction roster), pest-and-disease group
   (`plt_pd_*` with severity on S26), sampling dates. All observed items
   carry `plt_rater`.
2. **Plot as unit of observation**: `plt_plot_id` with the scan/typed entry
   pattern, and the register lookup fields; a stated exemption of the
   respondent spine for forms with no respondent.
3. **ADM**: `adm_date` for back-entered field data; `adm_study_rep` beside
   `adm_study_arm`; the scan/typed entry pattern for `adm_enum_id`; a
   `field_measurement` label for the consent-waived mode (currently reusing
   `monitoring`).
4. **`_rec` suffix** for audio recordings of open answers, and the
   role-keyed prompt pattern for shared qualitative questions.
5. **`adm_consent_record`** (consent to audio recording) and
   `rsp_group_size` for FGD records.
6. **PRO**: `pro_seed_sold_t_<year>`, `pro_pvam_share_pct`,
   `pro_members_n`, `pro_referral_ok` as reusable seed-sector / association
   variables; **FSN**: `fsn_maize_freq` as a crop-consumption frequency
   pattern (S21).

## Source errors worth feeding back to the form owners

* CAS: "What day was the yam planted?" and "this measurement ends when
  climbing stops" in a cassava form; "Soil sampling date" as the only field
  of the harvest-sampling group.
* PVM: section 5 asks processors for "sources of seed"; the guide names
  focal persons on the form itself; no sex or location is recorded.
