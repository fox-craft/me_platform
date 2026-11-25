#!/usr/bin/env python3
"""Build the Standardized Survey Vocabulary v1.3 Question Library blocks.

v1.3 is v1.2 plus the extensions proposed by the CAS (BioSSA cassava trial) and
PVM (pVAM key-informant guide) pilots. This script:

  1. writes vocabulary_v1.3.json: vocabulary_v1.2.json with the v1.3 variables
     added to ADM, RSP, PRO and FSN, the ADM metadata entry made a question
     (adm_date), and a new module 24 TRL (trial measurements);
  2. builds one block per module into ../library-blocks-v1.3/ with the v1.2
     machinery in build_all_blocks.py (same mapper, crosswalk typing and
     overrides), plus the v1.3 rows defined here;
  3. writes ../library-blocks-v1.3/README.md.

The v1.2 builder, vocabulary and blocks are not touched: forms deployed from
v1.2 keep their blocks, and every v1.2 question name is unchanged in v1.3.

Changes (see ../library-blocks-v1.3/CHANGELOG.md):
  ADM  adm_mode gains 'field_measurement' (no respondent; consent waived);
       adm_date (data-collection date, defaults to today, for back-entered
       sheets); adm_audio flag + adm_consent_record (consent to audio
       recording); adm_study_rep (replicate) beside adm_study_arm; a [PATTERN]
       note for scan-or-type enumerator entry.
  RSP  rsp_group_size (participants in a group discussion).
  PRO  pro_members_n, pro_referral_ok, pro_pvam_share_pct; [PATTERN]
       pro_seed_sold_t_<year>.
  FSN  fsn_maize_freq (S21), the pattern for crop-consumption frequency.
  TRL  new module: plot ID (scan or type) and plot-register lookup, visit
       metadata, crop dates, per-plant repeat, SPAD, harvest with biomass
       fractions, pests and diseases (S26), lab sampling; rater on every
       observation. Moved out of PLT, which keeps its v1.2 content.
  All  _rec suffix for audio-recorded open answers (naming convention, no rows).

Usage (from library/):  python3 build_blocks_v1_3.py
Validate:  for f in ../library-blocks-v1.3/*.xlsx; do xls2xform "$f" /tmp/x.xml; done
"""
import copy
import json
import os

import build_all_blocks as B
import build_library_adm as ADM12
from ssvlib import CODES, S, c, r, write_block

HERE = os.path.dirname(os.path.abspath(__file__))
PILOT = os.path.join(HERE, "..", "vocabulary", "pilot")
OUT = os.path.join(PILOT, "library-blocks-v1.3")
V12 = json.load(open(os.path.join(PILOT, "vocabulary_v1.2.json"), encoding="utf-8"))
VERSION = "1.3"

NUM = lambda lo, hi: (f"{CODES} or (. >= {lo} and . <= {hi})", f"{lo}-{hi}, or -97 / -98 / -99")  # noqa: E731
PAST = dict(constraint=". <= today()", cmsg="Cannot be in the future")


def num(type_, name, label, lo, hi, relevant="", hint="", required=""):
    cons, msg = NUM(lo, hi)
    return r(type_, name, label, hint, required=required, relevant=relevant, constraint=cons, cmsg=msg)


# ======================================================== 1. vocabulary =====
NEW_VARS = {   # module code -> (insert after this vocabulary name or None = append, [entries])
    "RSP": ("rsp_role", [
        ["rsp_group_size", "Number of participants in a group discussion (FGD records: one record per group)", "Integer", "PVM"]]),
    "PRO": (None, [
        ["pro_members_n", "Number of members of the respondent's organization, chapter or association", "Integer", "PVM"],
        ["pro_seed_sold_t_<year>", "Seed sold by the company in a named year, all varieties together, metric tonnes; one variable per year", "Pattern", "PVM"],
        ["pro_pvam_share_pct", "Share of total seed sales that is the focal variety type (pro-vitamin A maize in PVM), percent", "Numeric 0–100", "PVM"],
        ["pro_referral_ok", "Respondent agrees to link the study to its main clients or buyers", "S1 (Yes/No)", "PVM"]]),
    "FSN": (None, [
        ["fsn_maize_freq", "How often the respondent consumes maize and maize-based products; pattern fsn_<crop>_freq for other crops", "S21", "PVM"]]),
}
ADM_NEW = [
    ["adm_date", "Data-collection date, defaulting to today; changed only when a field sheet is entered on a later day", "Date", "CAS"],
    ["adm_consent_record", "Consent to audio recording of the interview, asked after adm_consent when the form records audio (adm_audio = yes)", "S1 (Yes/No)", "PVM"],
    ["adm_audio", "Flag: the form audio-records answers (set in the host form, like adm_anon)", "Flag", "PVM"],
    ["adm_study_rep", "Replicate (block) number of the trial design, beside adm_study_arm", "Integer", "CAS"],
]
TRL_VARS = [
    ["trl_plot_id", "Plot identifier, scanned from the plot label or typed (trl_id_entry / trl_id_scan / trl_id_typed)", "Barcode or text", "CAS"],
    ["trl_country / trl_year / trl_season / trl_crop / trl_plot_number / trl_unique_id", "Plot-register fields looked up from the plot ID (plots.csv form media)", "Calculated", "CAS"],
    ["trl_rater", "Who made the observations on this visit", "Coded", "CAS"],
    ["trl_wap", "Weeks after planting at this visit", "Numeric 0–104", "CAS"],
    ["trl_measures", "Measurements taken on this visit", "Multi", "CAS"],
    ["trl_observation", "Unexpected event in the plot and its effects, with trl_observation_date", "Text + date", "CAS"],
    ["trl_plant_date / trl_replant_date", "Planting and replanting dates", "Date", "CAS"],
    ["trl_replant_plants", "Plants replanted, by plant slot", "Multi + none", "CAS"],
    ["trl_plants", "Per-plant repeat: plant_height_cm, plant_stems_n, plant_leaves_n (0 = dead plant)", "Repeat", "CAS"],
    ["trl_spad", "Leaf chlorophyll concentration (SPAD units)", "Numeric 0–99.9", "CAS"],
    ["trl_hv_*", "Harvest: date, rot, roots affected by pests, biomass-fraction repeat (count, fresh mass + unit, lab sample mass), sampling date", "Group + repeat", "CAS"],
    ["trl_pd_*", "Pests and diseases: any problem, type, named pests/diseases (up to 5 each) with severity on S26, shoots cut", "Group + repeat", "CAS"],
    ["trl_soil_date / trl_micro_date", "Soil and microbiological sampling dates", "Date", "CAS"],
]
TRL_MODULE = {"order": 24, "code": "TRL", "title": "Trial measurements", "prefix": "trl_", "vars": TRL_VARS}


def vocabulary_v13():
    v = copy.deepcopy(V12)
    v["vocabulary"] = VERSION
    for m in v["modules"]:
        if m["code"] == "ADM":
            m["vars"] = [x for x in m["vars"] if x[0] != "adm_date / adm_start / adm_end"]
            m["vars"].append(["adm_start / adm_end", "Interview start and end timestamps (platform metadata, recorded by every form)", "Datetime", "All"])
            m["vars"] += ADM_NEW
        if m["code"] in NEW_VARS:
            after, entries = NEW_VARS[m["code"]]
            if after:
                i = [x[0] for x in m["vars"]].index(after) + 1
                m["vars"][i:i] = entries
            else:
                m["vars"] += entries
    v["modules"].append(TRL_MODULE)
    return v


# ============================================================ 2. ADM =========
NO_CONSENT_MODES = "${adm_mode}!='monitoring' and ${adm_mode}!='field_measurement'"


def adm_v13():
    survey, choices = [], []
    for row in copy.deepcopy(ADM12.SURVEY):
        t, name = row[0], row[1]
        row[3] = row[3].replace("v1.2", "v1.3")
        row[5] = row[5].replace("${adm_mode}!='monitoring'", NO_CONSENT_MODES)
        if name == "adm_gps":
            row[5] = "${adm_mode}='in_person' or ${adm_mode}='workshop' or ${adm_mode}='field_measurement'"
        survey.append(row)
        if name == "adm_enum_id_oth":
            survey.append(r("note", "adm_enum_entry_pattern",
                            "[PATTERN] Scan-or-type enumerator entry: where enumerators carry an ID barcode, replace the roster "
                            "select with adm_enum_entry (select_one entry_method: scan / manual), adm_enum_scan (barcode), "
                            "adm_enum_typed (text) and make adm_enum_id a calculate: "
                            "if(adm_enum_entry = scan, adm_enum_scan, adm_enum_typed) (reference each name with a dollar sign and braces). Delete this note.",
                            hint="As in the BioSSA cassava trial form (CAS). adm_enum_id keeps its name, so the warehouse spine is unchanged."))
        if name == "adm_cati_battery_ok":
            survey.append(r("date", "adm_date", "Data collection date", default="today()", required="yes",
                            hint="Defaults to today. Change it only when entering a paper field sheet from an earlier day.", **PAST))
        if name == "adm_anon":
            survey.append(r("calculate", "adm_ssv_version", calc=f"'{VERSION}'"))   # vocabulary version the form was built from
        if name == "adm_anon_notice":
            survey.append(r("calculate", "adm_audio", calc="'no'"))   # set to 'yes' in the host form when answers are audio-recorded
        if name == "adm_consent":
            survey.append(r("select_one yes_no", "adm_consent_record", "Does the respondent agree to the interview being audio-recorded?",
                            hint="If no, type the key points of each answer instead (the form's _txt notes fields).",
                            required="yes", relevant="${adm_consent}='yes' and ${adm_audio}='yes'"))
        if name == "adm_study_arm":
            survey.append(num("integer", "adm_study_rep", "Replicate (block) number", 1, 99,
                              hint="From the sample list or plot register. Leave blank for studies without replicates."))
    for ch in ADM12.CHOICES:
        choices.append(ch)
        if ch[0] == "mode" and ch[1] == "monitoring":
            choices.append(c("mode", "field_measurement", "Field measurement (no respondent, e.g. a trial plot; consent waived)"))
    choices += [c("entry_method", "scan", "Scan barcode"), c("entry_method", "manual", "Enter manually")]
    q = sum(1 for x in survey if x[0] not in ("begin_group", "end_group", "note"))
    return survey, choices, {"questions": q, "placeholders": []}


# ============================================== PRO / RSP / FSN overrides ====
V13_OVERRIDES = {
    "rsp_group_size": [num("integer", "rsp_group_size", "Number of participants in the group discussion", 1, 50,
                           hint="Group discussions (FGD) only: one record per group. Set its relevance to the study's FGD role code in rsp_role.")],
    "pro_members_n": [num("integer", "pro_members_n", "How many members does your organization, chapter or association currently have?", 0, 1000000)],
    "pro_seed_sold_t_year": [r("note", "pro_seed_sold_t_pattern",
                               "[PATTERN] pro_seed_sold_t_<year>: one decimal question per sales year, e.g. pro_seed_sold_t_2025 "
                               "\"What quantity of [CROP] seed did the company sell in 2025, all varieties together (metric tonnes)?\", "
                               "constraint 0–100000 or -97/-98/-99. Delete this note.")],
    "pro_pvam_share_pct": [num("decimal", "pro_pvam_share_pct", "What percentage of total seed sales was [FOCAL VARIETY TYPE, e.g. pro-vitamin A maize]?",
                               0, 100, hint="Percentage, without the sign. Replace the bracketed wording; keep the name.")],
    "pro_referral_ok": [r("select_one yes_no", "pro_referral_ok", "Can you put us in touch with your main clients or buyers?")],
    "fsn_maize_freq": [r("select_one s21", "fsn_maize_freq", "How often do you consume maize and maize-based products?",
                         hint="Pattern fsn_<crop>_freq on S21: copy and rename for another crop (fsn_cassava_freq). Delete if not needed.")],
}

# ============================================================ 3. TRL =========
M = "${trl_measures}"
SEL = lambda code: f"selected({M}, '{code}')"  # noqa: E731
REG = lambda col: f"pulldata('plots', '{col}', 'plot_id', ${{trl_plot_id}})"  # noqa: E731
FRACTIONS = [   # default set: the cassava (BioSSA) protocol — code, label, unit asked, counted?, lab-sampled?
    ("leaves", "Leaves (including petioles)", "kg", False, True), ("green_stem", "Green stem", "kg", False, True),
    ("lign_stem", "Lignified stem", "kg", False, True), ("stakes", "Planting stakes", "kg", False, True),
    ("feeder_roots", "Feeder roots", "g", False, True), ("roots_mkt", "Marketable roots (tubers)", "kg", True, True),
    ("roots_small", "Small or useless roots (tubers)", "kg", True, False), ("roots_rot", "Rotten or rot-affected roots (tubers)", "kg", True, False),
]
IN = lambda var, codes: " or ".join(f"${{{var}}}='{x}'" for x in codes)  # noqa: E731


def by_position(values):
    expr = f"'{values[-1]}'"
    for i in range(len(values) - 2, -1, -1):
        expr = f"if(position(..) = {i + 1}, '{values[i]}', {expr})"
    return expr


def pd_repeat(kind, word):
    cnt = f"trl_pd_{kind}_n"
    return [
        num("integer", cnt, f"How many plant {word}s are present in the plot?", 0, 20, f"selected(${{trl_pd_type}}, '{kind}')", required="yes"),
        r("begin_repeat", f"trl_pd_{kind}s", f"{word.capitalize()} ${{pd_{kind}_no}}", relevant=f"${{{cnt}}} > 0",
          rcount=f"if(${{{cnt}}} > 5, 5, ${{{cnt}}})", hint=f"Up to 5, most important first."),
        r("calculate", f"pd_{kind}_no", calc="position(..)"),
        r(f"select_one trl_{kind}s", f"pd_{kind}", f"{word.capitalize()} ${{pd_{kind}_no}}", required="yes",
          hint=f"Replace the placeholder list with the crop's {word}s; keep 'other'."),
        r("text", f"pd_{kind}_oth", "Other (specify)", relevant=f"selected(${{pd_{kind}}}, 'other')", required="yes"),
        r("select_one s26", f"pd_{kind}_level", f"Severity of this {word} in the plot", required="yes", hint="Rated by the observer in trl_rater."),
        r("end_repeat", f"trl_pd_{kind}s"),
    ]


def trl_block():
    counted = [f[0] for f in FRACTIONS if f[3]]
    sampled = [f[0] for f in FRACTIONS if f[4]]
    survey = [
        r("begin_group", "trl", "Trial measurements",
          hint=f"Standardized Survey Vocabulary v{VERSION} — Module TRL. Keep question names unchanged. The unit of observation is "
               "the plot: forms with no respondent set adm_mode to field_measurement and declare "
               "ssv_exempt = 'adm_consent rsp_sex rsp_id'."),
        r("begin_group", "trl_id", "Plot identification"),
        r("select_one entry_method", "trl_id_entry", "How will you enter the plot ID?",
          hint="Choose 'Enter manually' only if scanning the barcode is not possible.", required="yes"),
        r("barcode", "trl_id_scan", "Scan the plot barcode", relevant="${trl_id_entry}='scan'", required="yes",
          hint="If scanning fails, go back and choose manual entry."),
        r("text", "trl_id_typed", "Enter the plot ID", relevant="${trl_id_entry}='manual'", required="yes",
          hint="As printed on the plot label."),
        r("calculate", "trl_plot_id", calc="if(${trl_id_entry}='scan', ${trl_id_scan}, ${trl_id_typed})"),
        r("calculate", "trl_country", calc=REG("country")),
        r("calculate", "trl_year", calc=REG("year")),
        r("calculate", "trl_season", calc=REG("season")),
        r("calculate", "trl_crop", calc=REG("crop")),
        r("calculate", "trl_plot_number", calc=REG("plot_number")),
        r("calculate", "trl_unique_id", calc=REG("unique_id")),
        r("note", "trl_register_note", "Plot details — country: ${trl_country}; year: ${trl_year}; season: ${trl_season}; crop: ${trl_crop}; "
          "plot number: ${trl_plot_number}; unique ID: ${trl_unique_id}",
          hint="Looked up from the plot register: attach plots.csv (plot_id, country, year, season, crop, plot_number, treatment, rep, "
               "unique_id) as form media. If blank, the plot ID is not on the register. Without a register, delete the lookups and this note."),
        r("end_group", "trl_id"),
        r("select_one trl_rater", "trl_rater", "Who is making the observations on this visit?", required="yes", default="enumerator"),
        num("integer", "trl_wap", "Weeks after planting (WAP)", 0, 104),
        r("select_multiple trl_measures", "trl_measures", "What data will you collect today?", required="yes",
          hint="Delete the options the protocol does not use."),
        # --- unforeseen observation ---
        r("begin_group", "trl_obs", "Unforeseen observation", relevant=SEL("observation")),
        r("text", "trl_observation", "Describe the unexpected events and their effects in the plot", required="yes", appearance="multiline"),
        r("date", "trl_observation_date", "Date of the unexpected event in the plot", required="yes", **PAST),
        r("end_group", "trl_obs"),
        # --- dates ---
        r("begin_group", "trl_dates", "Planting and replanting", relevant=f"{SEL('planting')} or {SEL('replanting')}"),
        r("date", "trl_plant_date", "Planting date", relevant=SEL("planting"), required="yes", **PAST),
        r("date", "trl_replant_date", "Replanting date", relevant=SEL("replanting"), required="yes", **PAST),
        r("select_multiple plant_slots", "trl_replant_plants", "Select all plants that have been replanted in this plot",
          relevant=SEL("replanting"), required="yes",
          constraint="not(selected(., 'none') and count-selected(.) > 1)", cmsg="'None' cannot be combined with plant numbers"),
        r("end_group", "trl_dates"),
        # --- per-plant ---
        r("begin_group", "trl_per_plant", "Per-plant measurements", relevant=f"{SEL('height')} or {SEL('stems')} or {SEL('leaves')}"),
        num("integer", "trl_plants_n", "How many plants are measured on this visit?", 1, 50, required="yes",
            hint="As the protocol specifies (the cassava protocol: 9 centre plants for height, 5 selected plants for stems and leaves)."),
        r("begin_repeat", "trl_plants", "Plant ${plant_no}", rcount="${trl_plants_n}"),
        r("calculate", "plant_no", calc="position(..)"),
        num("decimal", "plant_height_cm", "Plant ${plant_no}: height (cm)", 0, 500, SEL("height"), hint="0 = plant is dead", required="yes"),
        num("integer", "plant_stems_n", "Plant ${plant_no}: number of stems", 0, 50, SEL("stems"), required="yes"),
        num("integer", "plant_leaves_n", "Plant ${plant_no}: number of living leaves", 0, 500, SEL("leaves"), required="yes"),
        r("end_repeat", "trl_plants"),
        r("end_group", "trl_per_plant"),
        num("decimal", "trl_spad", "Leaf chlorophyll concentration (SPAD)", 0, 99.9, SEL("spad"), required="yes"),
        # --- harvest ---
        r("begin_group", "trl_hv", "Harvest in plot", relevant=SEL("harvest")),
        r("date", "trl_hv_date", "Harvest date in plot", required="yes", **PAST),
        r("select_one yes_no", "trl_hv_rot", "Presence of roots with rot", required="yes"),
        num("integer", "trl_hv_pest_roots_n", "Number of roots affected by pests", 0, 9999),
        r("begin_repeat", "trl_hv_fractions", "Harvest fraction: ${hv_fraction_label}", rcount=str(len(FRACTIONS)),
          hint="Default fractions: the cassava protocol. For another crop, edit the three calculates below, the repeat count and the "
               "count/sample relevance."),
        r("calculate", "hv_fraction", calc=by_position([f[0] for f in FRACTIONS])),
        r("calculate", "hv_fraction_label", calc=by_position([f[1] for f in FRACTIONS])),
        r("calculate", "hv_unit_hint", calc=by_position([f[2] for f in FRACTIONS])),
        r("note", "hv_fraction_note", "**${hv_fraction_label}**"),
        num("integer", "hv_count", "${hv_fraction_label}: number in plot", 0, 99999, IN("hv_fraction", counted)),
        num("decimal", "hv_mass", "${hv_fraction_label}: fresh mass in plot", 0, 99999, hint="The protocol records this fraction in ${hv_unit_hint}."),
        r("select_one mass_unit", "hv_mass_unit", "Unit of the fresh mass", required="yes"),
        num("decimal", "hv_sample_mass_g", "${hv_fraction_label}: fresh mass of the lab sample (g)", 0, 99999, IN("hv_fraction", sampled),
            hint="Weigh the sample, label it and send it to the lab."),
        r("end_repeat", "trl_hv_fractions"),
        r("date", "trl_hv_sample_date", "Harvest sampling date", hint="Date the lab samples were taken.", required="yes", **PAST),
        r("end_group", "trl_hv"),
        # --- pests and diseases ---
        r("begin_group", "trl_pd", "Pest and disease", relevant=SEL("pest_disease")),
        r("select_one yes_no", "trl_pd_any", "Are the plants in this plot suffering from any problem?", required="yes"),
        r("select_multiple pd_type", "trl_pd_type", "What are the plants suffering from?", relevant="${trl_pd_any}='yes'", required="yes"),
        *pd_repeat("disease", "disease"),
        *pd_repeat("pest", "pest"),
        num("integer", "trl_pd_shoots_cut_n", "Number of plants with shoots cut off by pests in this plot", 0, 9999, "selected(${trl_pd_type}, 'pest')"),
        r("end_group", "trl_pd"),
        # --- lab sampling ---
        r("begin_group", "trl_soil", "Soil sampling", relevant=SEL("soil")),
        r("note", "trl_soil_note", "Collect soil samples as per the protocol. Label each sample and send them to the soil lab."),
        r("date", "trl_soil_date", "Soil sample date", required="yes", **PAST),
        r("end_group", "trl_soil"),
        r("begin_group", "trl_micro", "Microbiological determinations", relevant=SEL("microbial")),
        r("note", "trl_micro_note", "Take a root sample in each plot, label it and send it to the microbial lab."),
        r("date", "trl_micro_date", "Date of sampling for the microbial lab", required="yes", **PAST),
        r("end_group", "trl_micro"),
        r("end_group", "trl"),
    ]
    choices = S["yes_no"] + S["s26"] + [
        c("entry_method", "scan", "Scan barcode"), c("entry_method", "manual", "Enter manually"),
        *[c("trl_rater", k, v) for k, v in [("enumerator", "Enumerator"), ("technician", "Field technician"),
                                             ("researcher", "Researcher / breeder"), ("farmer", "Farmer"), ("other", "Other")]],
        *[c("trl_measures", k, v) for k, v in [
            ("observation", "Unforeseen observation"), ("planting", "Planting date"), ("replanting", "Replanting date"),
            ("plants", "Plant number (recorded in plt_stand, PLT block)"), ("height", "Plant height"), ("stems", "Stem number"),
            ("leaves", "Leaf number"), ("spad", "SPAD"), ("harvest", "Harvest"), ("pest_disease", "Pest and disease"),
            ("soil", "Soil sampling"), ("microbial", "Microbiological determinations")]],
        c("plant_slots", "none", "None"), *[c("plant_slots", f"p{i}", f"Plant number {i}") for i in range(1, 10)],
        c("mass_unit", "kg", "kg"), c("mass_unit", "g", "g"),
        c("pd_type", "disease", "Disease"), c("pd_type", "pest", "Pest"),
        *[c("trl_diseases", f"opt_{i}", f"Disease {i} (replace with the crop's list)") for i in (1, 2, 3)], c("trl_diseases", "other", "Other (specify)"),
        *[c("trl_pests", f"opt_{i}", f"Pest {i} (replace with the crop's list)") for i in (1, 2, 3)], c("trl_pests", "other", "Other (specify)"),
    ]
    q = sum(1 for x in survey if x[0] not in ("begin_group", "end_group", "begin_repeat", "end_repeat", "note"))
    return survey, choices, {"questions": q, "placeholders": []}


# ========================================================== 4. build ========
CHANGES = {
    "ADM": "+ adm_ssv_version stamp, field_measurement mode, adm_date, adm_audio + adm_consent_record, adm_study_rep, enumerator scan pattern",
    "RSP": "+ rsp_group_size", "PRO": "+ pro_members_n, pro_pvam_share_pct, pro_referral_ok, pro_seed_sold_t_<year> pattern",
    "FSN": "+ fsn_maize_freq (S21)", "TRL": "new module",
}


def main():
    vocab = vocabulary_v13()
    with open(os.path.join(PILOT, "vocabulary_v1.3.json"), "w", encoding="utf-8") as fh:
        json.dump(vocab, fh, ensure_ascii=False, indent=1)
    print("written vocabulary_v1.3.json")
    B.VOCAB, B.VERSION = vocab, VERSION
    B.OVERRIDES.update(V13_OVERRIDES)
    os.makedirs(OUT, exist_ok=True)
    manifest = []
    for m in vocab["modules"]:
        grp = m["prefix"].rstrip("_")
        if m["code"] == "ADM":
            survey, choices, rep = adm_v13()
        elif m["code"] == "TRL":
            survey, choices, rep = trl_block()
        else:
            survey, choices, rep = B.build_module(m)
        fname = f"{m['order']:02d}_ssv_{grp}_block.xlsx"
        write_block(os.path.join(OUT, fname), survey, B.dedupe_choices(choices))
        manifest.append((m["order"], m["code"], m["title"], fname, rep))
    lines = [f"# Question Library blocks — Standardized Survey Vocabulary v{VERSION}", "",
             "One KoboToolbox Question Library block per module. Generated by `library/build_blocks_v1_3.py` from",
             "`vocabulary_v1.3.json`; do not edit the .xlsx files by hand. Every block validates with pyxform.",
             "What changed from v1.2 is in `CHANGELOG.md`; v1.2 blocks stay in `../library-blocks/` for forms already deployed.", "",
             "Upload: Library → New → Upload, one file at a time. Insert: form builder → Add from Library.", "",
             "| # | Module | File | Ready questions | Needs study-specific design | Change from v1.2 |", "|---|---|---|---|---|---|"]
    for order, code, title, fname, rep in manifest:
        ph = ", ".join(f"`{p}`" for p in rep["placeholders"]) or "—"
        lines.append(f"| {order} | {code} — {title} | `{fname}` | {rep['questions']} | {ph} | {CHANGES.get(code, '—')} |")
    lines += ["", "**Ready questions** carry canonical names and typed response sets. **[DESIGN REQUIRED]** and **[PATTERN]** notes",
              "document a structure the study builds itself under the same name prefix; delete the note afterwards.",
              "Placeholder choice lists (`opt_1 … opt_3`, enumerator roster, gazetteer, TRL pest and disease lists) must be",
              "replaced with the study's lists before deployment; keep the list names.", "",
              "**Audio-recorded open answers** take the suffix `_rec` (beside `_oth` and `_txt`): the question keeps its module",
              "and concept name, e.g. `use_motivation_rec`. Ask `adm_consent_record` first (set `adm_audio` to 'yes').",
              "Where several respondent roles are asked the same concept in different words, keep one question and put the",
              "role-specific wording in a calculate keyed on `rsp_role` (see `examples/build_pvam_form.py`)."]
    open(os.path.join(OUT, "README.md"), "w", encoding="utf-8").write("\n".join(lines) + "\n")
    print("totals:", sum(x[4]["questions"] for x in manifest), "questions,", sum(len(x[4]["placeholders"]) for x in manifest), "design placeholders")


if __name__ == "__main__":
    main()
