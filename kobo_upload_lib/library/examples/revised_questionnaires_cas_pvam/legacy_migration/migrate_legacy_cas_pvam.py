#!/usr/bin/env python3
"""Reshape the legacy KoboToolbox exports (labels version) of the BioSSA
cassava form and the pVAM KII guide into the structure of the rebuilt SSV
v1.2 forms (cas_from_blocks.xlsx, pvam_from_blocks.xlsx).

    python3 migrate_legacy_cas_pvam.py <cas_export.xlsx> <pvam_export.xlsx | -> <out_dir>

Writes, per form, CSV files whose columns are the new form's question paths
(one row per plot visit / per interview, plus one CSV per repeat group), and
an issues CSV listing every value that was transformed, assumed, or that
fails a constraint of the new form. Nothing is dropped silently: a value
that fails a constraint is kept and flagged, so the owners decide.

Legacy structure: both exports are one submission holding a repeat
(Plot_data / afresh). The new forms are one submission per plot visit or
interview, so each repeat row becomes one record; the legacy submission id
and repeat index are carried in legacy_submission_id / legacy_index.
"""
import csv
import os
import re
import sys
from datetime import date, datetime

from openpyxl import load_workbook

TODAY = date.today()


def sheet(wb, name):
    rows = list(wb[name].iter_rows(values_only=True))
    hdr = [str(h) if h is not None else "" for h in rows[0]]
    return hdr, [dict(zip(hdr, r)) for r in rows[1:]]


def col(hdr, startswith):
    """First header starting with the text (labels are long and may be wrapped)."""
    for h in hdr:
        if h.startswith(startswith):
            return h
    raise KeyError(startswith)


def isodate(v):
    if v in (None, ""):
        return ""
    if isinstance(v, datetime):
        return v.date().isoformat()
    return str(v)[:10]


def num(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


class Issues:
    def __init__(self):
        self.rows = []

    def add(self, record, field, issue, value="", action=""):
        self.rows.append({"record": record, "field": field, "issue": issue, "value": value, "action": action})

    def write(self, path):
        with open(path, "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=["record", "field", "issue", "value", "action"])
            w.writeheader()
            w.writerows(self.rows)


def write_csv(path, rows, fields):
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k, "") for k in fields})


def check_range(iss, rec, field, v, lo, hi):
    x = num(v)
    if v in (None, "") or x is None:
        return
    if not (lo <= x <= hi):
        iss.add(rec, field, f"outside {lo}-{hi} (new form constraint)", v, "kept; review")


def check_date(iss, rec, field, v):
    if v and v > TODAY.isoformat():
        iss.add(rec, field, "date in the future (new form rejects it)", v, "kept; review")


# ----------------------------------------------------------------------------
# A. BioSSA cassava trial form
# ----------------------------------------------------------------------------
CAS_MEASURES = {"Unforseen observation": "observation", "Planting date": "planting", "Replanting date": "replanting",
                "Plant number": "plants", "Plant height": "height", "Leaf number": "leaves", "SPAD": "spad",
                "Harvest": "harvest", "Pest and disease": "pest_disease", "Soil sampling": "soil",
                "Microbiological determinations": "microbial", "Stem Number": "stems"}
# fraction code, legacy "mass in plot" column prefix, legacy unit, legacy count column, legacy sample column
FRACTIONS = [
    ("leaves", "Leaves: Fresh mass", "kg", None, "Leaves: fresh mass of the sample"),
    ("green_stem", "Green Stem: Fresh mass", "kg", None, "Green stems: fresh mass of the sample"),
    ("lign_stem", "Lignified Stem: Fresh mass", "kg", None, "Lignified stems: fresh mass of the sample"),
    ("stakes", "Planting stakes: Fresh mass", "kg", None, "Planting stake: fresh mass of the sample"),
    ("feeder_roots", "Feeder roots: Fresh mass", "g", None, "Feeder roots: fresh mass of the sample"),
    ("roots_mkt", "Marketable roots (tubers): Fresh mass", "kg", "Marketable roots (tubers): number", "Marketable roots: fresh mass of the subsample"),
    ("roots_small", "Small or useless roots (tubers): Fresh mass", "kg", "Small or useless roots (tubers): number", None),
    ("roots_rot", "Rotten or rot affected roots (tubers): Fresh mass", "kg", "Rotten or rot affected roots (tubers): number", None),
]
CAS_VISIT_FIELDS = ["legacy_submission_id", "legacy_index", "start", "end", "today",
                    "adm/adm_enum_entry", "adm/adm_enum_scan", "adm/adm_enum_typed", "adm/adm_enum_id", "adm/adm_mode",
                    "adm/adm_adm1", "adm/adm_date", "adm/adm_gps", "adm/adm_study_arm", "adm/adm_study_rep",
                    "plt/plt_id/plt_id_entry", "plt/plt_id/plt_id_scan", "plt/plt_id/plt_id_typed", "plt/plt_id/plt_plot_id",
                    "plt/plt_id/plt_country", "plt/plt_id/plt_year", "plt/plt_id/plt_season", "plt/plt_id/plt_crop",
                    "plt/plt_id/plt_plot_number", "plt/plt_id/plt_unique_id", "plt/plt_rater", "plt/plt_wap", "plt/plt_measures",
                    "plt/plt_obs/plt_observation", "plt/plt_obs/plt_observation_date",
                    "plt/plt_dates/plt_plant_date", "plt/plt_dates/plt_replant_date", "plt/plt_dates/plt_replant_plants",
                    "plt/plt_stand", "plt/plt_spad",
                    "plt/plt_hv/plt_hv_date", "plt/plt_hv/plt_hv_rot", "plt/plt_hv/plt_hv_pest_roots_n", "plt/plt_hv/plt_hv_sample_date",
                    "plt/plt_pd/plt_pd_any", "plt/plt_pd/plt_pd_type", "plt/plt_pd/plt_pd_disease_n", "plt/plt_pd/plt_pd_pest_n",
                    "plt/plt_pd/plt_pd_shoots_cut_n", "plt/plt_soil/plt_soil_date", "plt/plt_micro/plt_micro_date",
                    "cls/cls_enum_comment"]


def migrate_cas(path, out, iss):
    wb = load_workbook(path, read_only=True)
    phdr, parents = sheet(wb, wb.sheetnames[0])
    hdr, plots = sheet(wb, "Plot_data")
    by_index = {p["_index"]: p for p in parents}
    c_wap = col(hdr, "Weeks after Planting")
    c_meas = col(hdr, "What data will you collect today?")
    c_entry = col(hdr, "How will you enter the Plot ID?")
    c_scan = col(hdr, "Scan/Enter Sample Barcode ID")
    c_typed = col(hdr, "Enter Plot ID Manually")
    c_date = col(hdr, "Enter data collection date")
    c_gps = col(hdr, "Record GPS for Plot")
    c_prec = col(hdr, "_Record GPS for Plot ${plot_id_out}_precision")
    c_obs = col(hdr, "Describe the unexpected events")
    c_obs_date = col(hdr, "Date of unexpected event")
    c_plant_date = col(hdr, "What day was the yam planted?")
    c_replant = col(hdr, "Replanting Date?")
    c_replant_plants = col(hdr, "Select all plants that have been replanted in this plot")
    c_stand = col(hdr, "Number of Plants in this plot?")
    c_spad = col(hdr, "Leaf chrolophyll concentration SPAD")
    c_hv_date = col(hdr, "Harvest date in plot")
    c_rot = col(hdr, "Presence of roots with rot")
    c_pest_roots = col(hdr, "Number of roots affected by pests")
    c_hv_sample_date = col(hdr, "Soil Sampling Date")
    c_pd_any = col(hdr, "Are the plants in this plot suffering from any problem?")
    c_pd_type = col(hdr, "What is your plant suffering from?")
    c_pd_dis_n = col(hdr, "How many Plant diseases are present")
    c_pd_pest_n = col(hdr, "How many plant pests are present")
    c_shoots = col(hdr, "Number of plants with shoots cut off")
    c_soil_date = col(hdr, "Soil Sample Date")
    c_micro_date = col(hdr, "Date of sampling for microbial lab")

    visits, plants, fractions = [], [], []
    for r in plots:
        parent = by_index.get(r["_parent_index"], {})
        rec = f"{r['_submission__id']}/{r['_index']}"
        measures = [CAS_MEASURES[m] for m in str(r[c_meas] or "").split() if m in CAS_MEASURES] if r[c_meas] else []
        # The export joins multi-word labels with spaces; rebuild from the 0/1 columns instead.
        measures = [code for label, code in CAS_MEASURES.items() if r.get(f"{c_meas}/{label}") in (1, "1", True)]
        entry = "scan" if str(r[c_entry]).startswith("Scan") else "manual"
        plot_id = r[c_scan] if entry == "scan" else r[c_typed]
        adm_date = isodate(r[c_date])
        check_date(iss, rec, "adm/adm_date", adm_date)
        sub_time = str(r.get("_submission__submission_time") or "")[:10]
        if adm_date and sub_time and adm_date > sub_time:
            iss.add(rec, "adm/adm_date", "collection date after the submission time", adm_date, "kept; review")
        prec = num(r[c_prec])
        if prec is not None and prec > 10:
            iss.add(rec, "adm/adm_gps", "GPS accuracy worse than 10 m", prec, "kept (hint only in new form)")
        enum_entry = "manual" if str(parent.get("How will you enter the Enumerator ID?", "")).startswith("Enter") else "scan"
        v = {
            "legacy_submission_id": r["_submission__id"], "legacy_index": r["_index"],
            "start": parent.get("_submission_time", ""), "end": parent.get("_submission_time", ""), "today": adm_date,
            "adm/adm_enum_entry": enum_entry,
            "adm/adm_enum_scan": parent.get("Scan/Enter your Enumerator ID") or "",
            "adm/adm_enum_typed": parent.get("Enter Enumerator ID Manually") or "",
            "adm/adm_enum_id": parent.get("raw_id") or "", "adm/adm_mode": "monitoring",
            "adm/adm_adm1": "", "adm/adm_date": adm_date, "adm/adm_gps": r[c_gps] or "",
            "adm/adm_study_arm": r["treatment_out"], "adm/adm_study_rep": r["replicate_out"],
            "plt/plt_id/plt_id_entry": entry, "plt/plt_id/plt_id_scan": r[c_scan] if entry == "scan" else "",
            "plt/plt_id/plt_id_typed": r[c_typed] if entry == "manual" else "",
            "plt/plt_id/plt_plot_id": r["plot_id_out"], "plt/plt_id/plt_country": r["country_out"],
            "plt/plt_id/plt_year": r["year_out"], "plt/plt_id/plt_season": r["season_out"], "plt/plt_id/plt_crop": r["crop_out"],
            "plt/plt_id/plt_plot_number": r["plot_id_out"], "plt/plt_id/plt_unique_id": r["unique_id"],
            "plt/plt_rater": "enumerator", "plt/plt_wap": r[c_wap], "plt/plt_measures": " ".join(measures),
            "plt/plt_obs/plt_observation": r[c_obs] or "", "plt/plt_obs/plt_observation_date": isodate(r[c_obs_date]),
            "plt/plt_dates/plt_plant_date": isodate(r[c_plant_date]), "plt/plt_dates/plt_replant_date": isodate(r[c_replant]),
            "plt/plt_dates/plt_replant_plants": " ".join(
                "none" if x == "None" else "p" + x.split()[-1] for x in re.split(r"(?<=\d)\s|None\s?", str(r[c_replant_plants] or "")) if x) if r[c_replant_plants] else "",
            "plt/plt_stand": r[c_stand] if r[c_stand] not in (None, "") else "",
            "plt/plt_spad": r[c_spad] if r[c_spad] not in (None, "") else "",
            "plt/plt_hv/plt_hv_date": isodate(r[c_hv_date]),
            "plt/plt_hv/plt_hv_rot": {"Yes": "yes", "No": "no"}.get(r[c_rot], ""),
            "plt/plt_hv/plt_hv_pest_roots_n": r[c_pest_roots] if r[c_pest_roots] not in (None, "") else "",
            "plt/plt_hv/plt_hv_sample_date": isodate(r[c_hv_sample_date]),
            "plt/plt_pd/plt_pd_any": {"Yes": "yes", "No": "no"}.get(r[c_pd_any], ""),
            "plt/plt_pd/plt_pd_type": str(r[c_pd_type] or "").lower(),
            "plt/plt_pd/plt_pd_disease_n": r[c_pd_dis_n] or "", "plt/plt_pd/plt_pd_pest_n": r[c_pd_pest_n] or "",
            "plt/plt_pd/plt_pd_shoots_cut_n": r[c_shoots] or "", "plt/plt_soil/plt_soil_date": isodate(r[c_soil_date]),
            "plt/plt_micro/plt_micro_date": isodate(r[c_micro_date]), "cls/cls_enum_comment": "",
        }
        if entry == "scan" and r[c_scan] and str(r[c_scan]) != str(r["unique_id"]):
            iss.add(rec, "plt/plt_id/plt_id_scan", "scanned value is the unique ID, not the 3-digit plot ID", r[c_scan],
                    "plt_plot_id taken from plot_id_out")
        check_range(iss, rec, "plt/plt_wap", v["plt/plt_wap"], 0, 104)
        check_range(iss, rec, "plt/plt_stand", v["plt/plt_stand"], 0, 9999)
        check_range(iss, rec, "plt/plt_spad", v["plt/plt_spad"], 0, 99.9)
        for f in ("plt/plt_hv/plt_hv_date", "plt/plt_hv/plt_hv_sample_date", "plt/plt_dates/plt_plant_date"):
            check_date(iss, rec, f, v[f])
        if v["plt/plt_hv/plt_hv_sample_date"] and "harvest" in measures:
            iss.add(rec, "plt/plt_hv/plt_hv_sample_date", "taken from legacy 'Soil Sampling Date' inside the harvest group", v["plt/plt_hv/plt_hv_sample_date"], "mapped")
        visits.append(v)

        # per-plant repeat
        n_plants = 9 if "height" in measures else 5
        for i in range(1, 10):
            h = r.get(f"Plant {i} height in cm")
            s = r.get(f"Stem Number in Plant {i}") if i <= 5 else None
            lv = r.get(f"Number of living leaves on plant {i}") if i <= 5 else None
            if all(x in (None, "") for x in (h, s, lv)):
                continue
            if i > n_plants:
                iss.add(rec, "plt_plants", f"plant {i} has data but height was not among the measurements", h, "kept")
            check_range(iss, rec, f"plant_height_cm[{i}]", h, 0, 500)
            check_range(iss, rec, f"plant_stems_n[{i}]", s, 0, 50)
            check_range(iss, rec, f"plant_leaves_n[{i}]", lv, 0, 500)
            plants.append({"legacy_submission_id": r["_submission__id"], "legacy_index": r["_index"], "plant_no": i,
                           "plant_height_cm": "" if h in (None, "") else h, "plant_stems_n": "" if s in (None, "") else s,
                           "plant_leaves_n": "" if lv in (None, "") else lv})
        # harvest fractions
        if "harvest" in measures or r[c_hv_date]:
            for code, mass_prefix, unit, count_prefix, sample_prefix in FRACTIONS:
                mass = r.get(col(hdr, mass_prefix))
                count = r.get(col(hdr, count_prefix)) if count_prefix else ""
                sample = r.get(col(hdr, sample_prefix)) if sample_prefix else ""
                sample_g = sample
                x = num(sample)
                if x is not None and code != "feeder_roots" and x < 5:
                    sample_g = round(x * 1000, 2)
                    iss.add(rec, f"hv_sample_mass_g[{code}]", "sub-sample mass recorded in kg though the label says g (values ~0.5)",
                            sample, f"converted to g: {sample_g}")
                fractions.append({"legacy_submission_id": r["_submission__id"], "legacy_index": r["_index"], "hv_fraction": code,
                                  "hv_count": "" if count in (None, "") else count, "hv_mass": "" if mass in (None, "") else mass,
                                  "hv_mass_unit": unit, "hv_sample_mass_g": "" if sample_g in (None, "") else sample_g})
    iss.add("CAS (all)", "adm/adm_adm1", "trial site not recorded in the legacy form; required in the new form",
            "GPS clusters around 7.49N 3.88E", "fill from the trial register (one site?)")
    iss.add("CAS (all)", "record shape", "legacy = 1 submission per enumerator-day with a Plot_data repeat; new = 1 submission per plot visit",
            f"{len(parents)} submissions -> {len(visits)} visits", "reshaped")
    write_csv(os.path.join(out, "cas_visits.csv"), visits, CAS_VISIT_FIELDS)
    write_csv(os.path.join(out, "cas_plants.csv"), plants, ["legacy_submission_id", "legacy_index", "plant_no", "plant_height_cm", "plant_stems_n", "plant_leaves_n"])
    write_csv(os.path.join(out, "cas_harvest_fractions.csv"), fractions,
              ["legacy_submission_id", "legacy_index", "hv_fraction", "hv_count", "hv_mass", "hv_mass_unit", "hv_sample_mass_g"])
    return len(visits), len(plants), len(fractions)


# ----------------------------------------------------------------------------
# B. pVAM KII guide
# ----------------------------------------------------------------------------
ROLE = {"SEED COMPANIES": "seed_co", "HARVESTPLUS": "harvestplus", "NATIONAL AGRICULTURAL": "nar", "MAIZE ASSOCIATION": "maize_assoc",
        "MAIZE PROCESSORS": "processor", "EXTENSION AGENTS": "extension", "WOMEN": "women_fgd"}
TEST_NAMES = {"x", "sample", "kys", "gggg", "this is a test", "test"}
# new variable -> (legacy label prefix) per role; "<rec>" = audio file name column
PVAM_MAP = {
    "seed_co": {
        "pro/pro_org_desc_rec": "Can you briefly describe your company", "pro/frm_varieties_txt": "What maize varieties do you currently produce",
        "pro/pro_seed_sold_t_2024": "What quantity of maize seed did the company sell in 2024",
        "pro/pro_seed_sold_t_2025": "What quantity of maize seed did the company sell in 2025",
        "pro/pro_pvam_share_pct": "What percentage of total sales", "pro/pro_sales_channel_rec": "Do you sell directly",
        "pro/pro_pvam_varieties_rec": "Could you specify the pVAM maize varieties", "pro/pro_buyer_db_rec": "Do you maintain a database",
        "pro/pro_referral_ok": "Can you link us up", "pro/pro_sales_peak_rec": "What are your peak sales",
        "pro/nds_challenge_prod_rec": "What challenges is the company facing with regards to production",
        "per/per_accept_rec": "How would you describe farmers", "use/use_motivation_rec": "What factors influence adoption",
        "frm/frm_area_pvam_rec": "How do you assess the land area", "nds/nds_challenge_adopt_rec": "What challenges is the company facing with regards to adoption",
        "nds/nds_challenge_rec": "What other challenges do you face", "nds/nds_improve_rec": "What would you recommend in improving seed"},
    "harvestplus": {
        "pro/pro_org_desc_rec": "Could you describe your role", "use/out_adopt_trend_rec": "How has pVAM adoption evolved",
        "use/use_var_pref_rec": "Which pVAM varieties have shown", "use/use_motivation_rec": "Are there specific agronomic traits",
        "kno/kno_data_rec": "Could you share available data", "pro/pro_processors_rec": "What do you know about pVAM maize processors",
        "use/exp_interventions_rec": "Are there any value chain interventions", "nds/nds_challenge_rec": "What are the main barriers",
        "nds/nds_improve_rec": "What recommendations would you make for enhancing"},
    "nar": {
        "kno/kno_adapt_rec": "How well have pVAM maize varieties adapted", "kno/kno_findings_rec": "What research findings exist",
        "cmp/cmp_pvam_quality_rec": "How do pVAM varieties compare to conventional", "kno/kno_trials_rec": "What ongoing or completed trials",
        "kno/kno_dissem_rec": "How are findings shared", "nds/nds_challenge_rec": "What are the main agronomic or institutional",
        "nds/nds_improve_rec": "What research or policy actions"},
    "maize_assoc": {
        "pro/pro_members_n": "How many members", "frm/frm_varieties_rec": "What are the dominant varieties", "frm/frm_land": "What is the average farm size",
        "use/use_var_pref_rec": "Which maize varieties (pVAM and non-pVAM) are most preferred", "frm/frm_seed_system_rec": "What are the sources of seed (seed companies, input dealers, local or open markets, NGOs, from previous harvests, etc.)?",
        "use/use_motivation_rec": "What influences their variety choice", "use/use_pvam_share_rec": "What proportion of farmers",
        "frm/frm_areas_rec": "Where are the major maize-growing areas", "frm/frm_storage_rec": "What are the main post-harvest",
        "nds/nds_challenge_rec": "What challenges do farmers face in sourcing", "nds/nds_improve_rec": "What recommendations would you make to improve adoption and productivity"},
    "processor": {
        "pro/pro_org_desc_rec": "What type of maize products", "use/use_var_pref_rec": "Which maize varieties do you prefer to source",
        "frm/frm_seed_system_rec": "What are the sources of seed (seed companies, input dealers, local or open markets, NGOs, from previous harvests, etc.)?",
        "cmp/cmp_pvam_quality_rec": "How do pVAM varieties compare in terms of quality", "nds/nds_challenge_store_rec": "Are there storage or quality challenges",
        "nds/nds_challenge_rec": "What are your main challenges as a maize processor", "nds/nds_improve_rec": "What recommendations would you give for improving the supply"},
    "extension": {
        "pro/pro_org_desc_rec": "Which areas do you cover", "use/use_supported_n_rec": "Approximately how many maize farmers",
        "kno/kno_farmer_aware_rec": "What level of awareness", "per/per_accept_rec": "What are farmers", "use/use_adopt_rate_pct": "What is the estimated adoption rate",
        "nds/nds_challenge_rec": "What challenges do farmers report", "nds/nds_improve_rec": "What recommendations do you have for improving awareness"},
    "women_fgd": {
        "kno/kno_pvam_aware_rec": "Have you heard of or consumed", "kno/kno_local_name_rec": "If yes, what do you call it locally",
        "fsn/fsn_maize_freq_rec": "How often do you consume maize", "per/per_pref_why_rec": "What type of maize (white, yellow, pVAM) do you prefer",
        "fsn/fsn_maize_forms_rec": "In what format do you consume", "frm/frm_storage_rec": "How do you preserve your maize grains",
        "use/use_motivation_rec": "What influences your household", "kno/kno_health_benefit_rec": "Are you aware of any health benefits",
        "nds/nds_challenge_rec": "What challenges do you face in accessing", "nds/nds_improve_rec": "What suggestions do you have"},
}
# coded questions in the new form whose legacy answer is a recording: must be coded from the transcript
TO_CODE = {"use/use_pvam_share_rec": "use/use_pvam_share (S17)", "kno/kno_farmer_aware_rec": "kno/kno_farmer_aware (S26)",
           "use/use_supported_n_rec": "use/use_supported_n (integer)", "kno/kno_pvam_aware_rec": "kno/kno_pvam_aware (S1)",
           "fsn/fsn_maize_freq_rec": "fsn/fsn_maize_freq (S21)", "per/per_pref_why_rec": "per/per_pref_type (coded list)",
           "kno/kno_health_benefit_rec": "kno/kno_health_benefit (S1)"}
PVAM_FIELDS = ["legacy_submission_id", "legacy_index", "start", "end", "today", "adm/adm_enum_id", "adm/adm_mode", "adm/adm_consent",
               "adm/adm_consent_record", "adm/adm_adm1", "adm/adm_adm2", "adm/adm_site_type", "adm/adm_gps",
               "rsp/rsp_role", "rsp/rsp_group_size", "rsp/rsp_name", "rsp/rsp_sex", "rsp/rsp_phone1",
               "pro/pro_org_name", "pro/pro_org_focus", "pro/pro_exp_years", "frm/frm_land_unit", "nds/pvm_notes_txt", "legacy_test_record"]


def migrate_pvam(path, out, iss):
    wb = load_workbook(path, read_only=True)
    phdr, parents = sheet(wb, wb.sheetnames[0])
    hdr, rows = sheet(wb, "afresh")
    by_index = {p["_index"]: p for p in parents}
    empty = [p["_id"] for p in parents if p["_index"] not in {r["_parent_index"] for r in rows}]
    for e in empty:
        iss.add(str(e), "submission", "submission without any interview (empty parent record)", "", "dropped")
    name_cols = [h for h in hdr if h == "Name of KII"]
    # 'Name of KII' appears once per section; openpyxl keeps the last duplicate key, so read by position
    raw = list(wb["afresh"].iter_rows(values_only=True))
    name_pos = [i for i, h in enumerate(raw[0]) if h == "Name of KII"]
    all_vars = sorted({v for m in PVAM_MAP.values() for v in m})
    fields = PVAM_FIELDS + all_vars + [v + "_url" for v in all_vars if v.endswith("_rec")]
    interviews = []
    for r, rr in zip(rows, raw[1:]):
        rec = f"{r['_submission__id']}/{r['_index']}"
        parent = by_index.get(r["_parent_index"], {})
        role_label = r["What data will you collect today?"] or ""
        role = next((code for key, code in ROLE.items() if key in role_label.upper()), "")
        name = next((rr[i] for i in name_pos if rr[i] not in (None, "")), "")
        test = str(name).strip().lower() in TEST_NAMES or not name
        v = {"legacy_submission_id": r["_submission__id"], "legacy_index": r["_index"],
             "start": r["_submission__submission_time"], "end": r["_submission__submission_time"],
             "today": str(r["_submission__submission_time"])[:10],
             "adm/adm_enum_id": r.get("_submission__submitted_by") or parent.get("_submitted_by") or "",
             "adm/adm_mode": "in_person", "adm/adm_consent": "yes", "adm/adm_consent_record": "yes",
             "adm/adm_adm1": "kaduna", "adm/adm_adm2": "", "adm/adm_site_type": "", "adm/adm_gps": "",
             "rsp/rsp_role": role, "rsp/rsp_group_size": "", "rsp/rsp_name": name, "rsp/rsp_sex": "", "rsp/rsp_phone1": "",
             "pro/pro_org_name": "", "pro/pro_org_focus": "", "pro/pro_exp_years": "", "frm/frm_land_unit": "",
             "nds/pvm_notes_txt": "", "legacy_test_record": "yes" if test else ""}
        if test:
            iss.add(rec, "rsp/rsp_name", "looks like a test record", name, "flagged legacy_test_record=yes; exclude from analysis")
        if not role:
            iss.add(rec, "rsp/rsp_role", "stakeholder section not recognised", role_label, "blank")
        for var, prefix in PVAM_MAP.get(role, {}).items():
            c = col(hdr, prefix)
            val = r.get(c)
            if val in (None, ""):
                continue
            v[var] = val
            if var.endswith("_rec"):
                v[var + "_url"] = r.get(c + "_URL") or ""
                if var in TO_CODE:
                    iss.add(rec, TO_CODE[var], "answer is a recording in the legacy form; the new form codes it", val, "code from the transcript, keep the audio in the _rec companion")
        if role == "maize_assoc" and v.get("frm/frm_land"):
            iss.add(rec, "frm/frm_land_unit", "farm-size unit not recorded in the legacy form", v["frm/frm_land"], "ask the informant or assume hectares")
        check_range(iss, rec, "pro/pro_pvam_share_pct", v.get("pro/pro_pvam_share_pct"), 0, 100)
        check_range(iss, rec, "use/use_adopt_rate_pct", v.get("use/use_adopt_rate_pct"), 0, 100)
        if v.get("pro/pro_referral_ok"):
            v["pro/pro_referral_ok"] = {"Yes": "yes", "No": "no"}.get(v["pro/pro_referral_ok"], v["pro/pro_referral_ok"])
        interviews.append(v)
    iss.add("PVM (all)", "adm/adm_consent, adm/adm_consent_record", "consent not recorded in the legacy form; set to yes because the interviews were recorded",
            "", "assumed; confirm with the field team")
    iss.add("PVM (all)", "rsp/rsp_sex", "sex not recorded in the legacy form (core field)", "", "fill from the KII plan; blank until then")
    iss.add("PVM (all)", "adm/adm_adm1, adm/adm_adm2", "location not recorded; state set to Kaduna from the study title", "", "LGA blank; fill from the KII plan")
    iss.add("PVM (all)", "pro/pro_org_name, pro/pro_org_focus", "institution and position not recorded; the stakeholder section implies the institution type only",
            "", "fill from the KII plan")
    iss.add("PVM (all)", "audio", "recordings are stored as KoboToolbox attachments of the legacy asset; the _url columns point to them",
            "", "download and re-attach, or keep the legacy asset as the audio store")
    write_csv(os.path.join(out, "pvam_interviews.csv"), interviews, fields)
    return len(interviews), len(empty)


def main():
    cas, pvam, out = sys.argv[1:4]
    os.makedirs(out, exist_ok=True)
    iss = Issues()
    nv, npl, nf = migrate_cas(cas, out, iss)
    ni, ne = migrate_pvam(pvam, out, iss) if pvam != "-" else (0, 0)   # "-": cassava export only
    iss.write(os.path.join(out, "migration_issues.csv"))
    print(f"CAS: {nv} plot visits, {npl} plant rows, {nf} harvest-fraction rows")
    print(f"PVM: {ni} interviews ({ne} empty submissions dropped)")
    print(f"issues: {len(iss.rows)}")


if __name__ == "__main__":
    main()
