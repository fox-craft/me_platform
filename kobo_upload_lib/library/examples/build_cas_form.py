#!/usr/bin/env python3
"""Assemble "BioSSA Season 02 WB3 Cassava 2024 CAS1" (vocabulary source code
CAS), a cassava field-trial plot-measurement form, from the Question Library
blocks (Standardized Survey Vocabulary v1.2).

The source (on KoboToolbox) is not an interview: an enumerator scans an
enumerator barcode and a plot barcode, picks which measurements are taken on
this visit, and records them for the plot. The plot register (country, year,
season, crop, plot number, treatment, replicate, unique ID) is looked up
from the plot ID. There is no respondent, no consent and no sex.

How the source maps onto the vocabulary:

  * ADM: adm_mode is 'monitoring' (administrative, consent waived, as the
    agent follow-up forms); adm_consent is exempted with that reason. The
    enumerator identity is adm_enum_id, filled by a barcode scan or typed
    (adm_enum_entry / adm_enum_scan / adm_enum_typed are study companions).
    adm_adm1 is the trial site (replace the placeholder list); adm_gps is
    the plot's GPS; adm_study_arm is the treatment and adm_study_rep the
    replicate, both pulled from the plot register (section 3.4: study-design
    metadata is recorded explicitly). adm_date is the data-collection date,
    defaulting to today, for back-entered field sheets.
  * RSP: no human respondent, so rsp_sex and the respondent ID are exempted;
    the unit of observation is the plot, identified by plt_plot_id (scan or
    typed, 3 digits) and the register's plt_unique_id.
  * PLT: the whole measurement protocol is a specialist extension of PLT.
    plt_stand (plants in the plot) and plt_observation (unexpected events)
    are block variables; every other measurement is new and proposed for
    v1.3 under the plt_ prefix: visit (plt_wap, plt_measures), dates
    (plt_plant_date, plt_replant_date, plt_soil_date, plt_micro_date), the
    per-plant repeat plt_plants (height, stems, living leaves: one repeat
    over the centre plants replaces 19 pre-allocated slots, section 3.1),
    plt_spad, the harvest group (plt_hv_*, with the eight biomass fractions
    as one repeat carrying value + unit, section 3.4) and the pest and
    disease group (plt_pd_*, each disease or pest named from a codelist and
    scored on S26 by the enumerator; rater recorded in plt_rater).
  * CLS: cls_enum_comment only.

Recodes against the source: "yam" wording in the planting-date and
plant-height prompts is corrected to cassava (copy-paste in the source);
"soil sampling date" inside the harvest group is the harvest-sampling date
(plt_hv_sample_date); the soil-sampling section keeps its own date.
Numeric measurements admit the reserved codes -97/-98/-99 and 0 is a true
zero (a dead plant has height 0).

Deployment: attach plots.csv (columns plot_id, country, year, season, crop,
plot_number, treatment, rep, unique_id) as a form media file; the register
fields are pulldata() calculates.

Output: cas_from_blocks.xlsx   (validate: xls2xform cas_from_blocks.xlsx /tmp/t.xml)
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from ssvlib import CODES, S, assemble_form, c, load_block, r  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
ORDER = ["01_ssv_adm", "17_ssv_plt", "13_ssv_cls"]
STRUCTURAL = {"begin_group", "end_group", "begin_repeat", "end_repeat"}
KEEP = {"adm_enum_id", "adm_mode", "adm_adm1", "adm_gps", "adm_study_arm",
        "plt_stand", "plt_observation",
        "cls_enum_comment"}
EXEMPT = {"adm_consent": "field-measurement form (adm_mode monitoring): no respondent, consent waived",
          "rsp_sex": "no respondent; the unit of observation is a trial plot",
          "rsp_id": "no respondent; the plot is identified by plt_plot_id"}

M = "${plt_measures}"
SEL = lambda code: f"selected({M}, '{code}')"  # noqa: E731
NUM = lambda lo, hi: (f"{CODES} or (. >= {lo} and . <= {hi})", f"{lo}-{hi}, or -97 / -98 / -99")  # noqa: E731
REG = lambda col: f"pulldata('plots', '{col}', 'plot_id', ${{plt_plot_id}})"  # noqa: E731


def by_position(values):
    expr = f"'{values[-1]}'"
    for i in range(len(values) - 2, -1, -1):
        expr = f"if(position(..) = {i + 1}, '{values[i]}', {expr})"
    return expr


def num(type_, name, label, lo, hi, relevant, hint="", required="yes"):
    cons, msg = NUM(lo, hi)
    return r(type_, name, label, hint, required=required, relevant=relevant, constraint=cons, cmsg=msg)


# Harvest biomass fractions: code, label, unit asked in the source, counted?, sub-sampled for the lab?
FRACTIONS = [
    ("leaves", "Leaves (including petioles)", "kg", False, True),
    ("green_stem", "Green stem", "kg", False, True),
    ("lign_stem", "Lignified stem", "kg", False, True),
    ("stakes", "Planting stakes", "kg", False, True),
    ("feeder_roots", "Feeder roots", "g", False, True),
    ("roots_mkt", "Marketable roots (tubers)", "kg", True, True),
    ("roots_small", "Small or useless roots (tubers)", "kg", True, False),
    ("roots_rot", "Rotten or rot-affected roots (tubers)", "kg", True, False),
]
COUNTED = [f for f, *_ in FRACTIONS if FRACTIONS[[x[0] for x in FRACTIONS].index(f)][3]]
SAMPLED = [f for f, *_ in FRACTIONS if FRACTIONS[[x[0] for x in FRACTIONS].index(f)][4]]
IN = lambda var, codes: " or ".join(f"${{{var}}}='{x}'" for x in codes)  # noqa: E731

PLANT_REPEAT_ON = f"{SEL('height')} or {SEL('stems')} or {SEL('leaves')}"

ADM_EXT = {
    "adm_enum_id": [   # adm_enum_id itself becomes the calculate (set_cols below); these feed it
        r("select_one entry_method", "adm_enum_entry", "How will you enter the enumerator ID?",
          hint="Choose 'Enter manually' only if scanning the barcode is not possible.", required="yes"),
        r("barcode", "adm_enum_scan", "Scan the enumerator barcode", hint="If scanning fails, go back and choose manual entry.",
          relevant="${adm_enum_entry}='scan'", required="yes"),
        r("text", "adm_enum_typed", "Enter the enumerator ID", hint="3 digits (001, 010, 050).",
          relevant="${adm_enum_entry}='manual'", required="yes", constraint="regex(., '^[0-9]{3}$')", cmsg="3 digits, e.g. 007"),
        r("note", "adm_enum_welcome", "Welcome, enumerator ${adm_enum_id}."),
    ],
    "adm_adm1": [
        r("date", "adm_date", "Data collection date", hint="Defaults to today. Change it only when entering a field sheet from an earlier day.",
          required="yes", default="today()", constraint=". <= today()", cmsg="Cannot be in the future"),
    ],
    "adm_study_arm": [r("calculate", "adm_study_rep", calc=REG("rep"))],
}

PLOT_ID = [
    r("begin_group", "plt_id", "Plot identification"),
    r("select_one entry_method", "plt_id_entry", "How will you enter the plot ID?",
      hint="Choose 'Enter manually' only if scanning the barcode is not possible.", required="yes"),
    r("barcode", "plt_id_scan", "Scan the plot barcode", hint="If scanning fails, go back and choose manual entry.",
      relevant="${plt_id_entry}='scan'", required="yes"),
    r("text", "plt_id_typed", "Enter the plot ID", hint="3 digits (001, 010, 100).", relevant="${plt_id_entry}='manual'",
      required="yes", constraint="regex(., '^[0-9]{3}$')", cmsg="3 digits, e.g. 042"),
    r("calculate", "plt_plot_id", calc="if(${plt_id_entry}='scan', ${plt_id_scan}, ${plt_id_typed})"),
    r("calculate", "plt_country", calc=REG("country")),
    r("calculate", "plt_year", calc=REG("year")),
    r("calculate", "plt_season", calc=REG("season")),
    r("calculate", "plt_crop", calc=REG("crop")),
    r("calculate", "plt_plot_number", calc=REG("plot_number")),
    r("calculate", "plt_unique_id", calc=REG("unique_id")),
    r("note", "plt_register_note", "Plot details — country: ${plt_country}; year: ${plt_year}; season: ${plt_season}; "
      "crop: ${plt_crop}; plot number: ${plt_plot_number}; treatment: ${adm_study_arm}; rep: ${adm_study_rep}; "
      "unique ID: ${plt_unique_id}", hint="Looked up from the plot register (plots.csv). If blank, the plot ID is not on the register."),
    r("end_group", "plt_id"),
    r("calculate", "plt_rater", calc="'enumerator'"),
    num("integer", "plt_wap", "Weeks after planting (WAP)", 0, 104, ""),
    r("select_multiple plt_measures", "plt_measures", "What data will you collect today?", required="yes"),
]

OBS = [
    r("begin_group", "plt_obs", "Unforeseen observation", relevant=SEL("observation")),
    # plt_observation (block) is moved in here by `move`
    r("date", "plt_observation_date", "Date of the unexpected event in the plot", required="yes", constraint=". <= today()", cmsg="Cannot be in the future"),
    r("end_group", "plt_obs"),
    r("begin_group", "plt_dates", "Planting and replanting", relevant=f"{SEL('planting')} or {SEL('replanting')}"),
    r("date", "plt_plant_date", "What day was the cassava planted?", relevant=SEL("planting"), required="yes", constraint=". <= today()", cmsg="Cannot be in the future"),
    r("date", "plt_replant_date", "Replanting date", relevant=SEL("replanting"), required="yes", constraint=". <= today()", cmsg="Cannot be in the future"),
    r("select_multiple plant_slots", "plt_replant_plants", "Select all plants that have been replanted in this plot",
      relevant=SEL("replanting"), required="yes",
      constraint="not(selected(., 'none') and count-selected(.) > 1)", cmsg="'None' cannot be combined with plant numbers"),
    r("end_group", "plt_dates"),
]

PLANTS = [
    r("begin_group", "plt_per_plant", "Per-plant measurements", relevant=PLANT_REPEAT_ON),
    r("note", "plt_plants_intro", "Plant height is measured on the 9 centre plants of the net plot; stem number and living leaves on 5 "
      "selected plants. Put 0 if the plant is dead."),
    r("begin_repeat", "plt_plants", "Plant ${plant_no}", rcount=f"if({SEL('height')}, 9, 5)"),
    r("calculate", "plant_no", calc="position(..)"),
    num("decimal", "plant_height_cm", "Plant ${plant_no}: height (cm)", 0, 500, SEL("height"), hint="0 = plant is dead"),
    num("integer", "plant_stems_n", "Plant ${plant_no}: number of stems", 0, 50, f"{SEL('stems')} and position(..) <= 5"),
    num("integer", "plant_leaves_n", "Plant ${plant_no}: number of living leaves", 0, 500, f"{SEL('leaves')} and position(..) <= 5"),
    r("end_repeat", "plt_plants"),
    r("end_group", "plt_per_plant"),
    num("decimal", "plt_spad", "Leaf chlorophyll concentration (SPAD)", 0, 99.9, SEL("spad")),
]

HARVEST = [
    r("begin_group", "plt_hv", "Harvest in plot", relevant=SEL("harvest")),
    r("date", "plt_hv_date", "Harvest date in plot", required="yes", constraint=". <= today()", cmsg="Cannot be in the future"),
    r("select_one yes_no", "plt_hv_rot", "Presence of roots with rot", required="yes"),
    num("integer", "plt_hv_pest_roots_n", "Number of roots affected by pests", 0, 9999, ""),
    r("begin_repeat", "plt_hv_fractions", "Harvest fraction: ${hv_fraction_label}", rcount=str(len(FRACTIONS))),
    r("calculate", "hv_fraction", calc=by_position([f[0] for f in FRACTIONS])),
    r("calculate", "hv_fraction_label", calc=by_position([f[1] for f in FRACTIONS])),
    r("calculate", "hv_unit_hint", calc=by_position([f[2] for f in FRACTIONS])),
    r("note", "hv_fraction_note", "**${hv_fraction_label}**"),
    num("integer", "hv_count", "${hv_fraction_label}: number in plot", 0, 99999, IN("hv_fraction", COUNTED)),
    num("decimal", "hv_mass", "${hv_fraction_label}: fresh mass in plot", 0, 99999, "", hint="The source protocol records this fraction in ${hv_unit_hint}."),
    r("select_one mass_unit", "hv_mass_unit", "Unit of the fresh mass", required="yes"),
    num("decimal", "hv_sample_mass_g", "${hv_fraction_label}: fresh mass of the sample sent to the agronomy lab (g)", 0, 99999,
        IN("hv_fraction", SAMPLED), hint="Take a sample, weigh it, label it and send it to the agronomy lab."),
    r("end_repeat", "plt_hv_fractions"),
    r("date", "plt_hv_sample_date", "Harvest sampling date", hint="Date the lab samples were taken.", required="yes", constraint=". <= today()", cmsg="Cannot be in the future"),
    r("end_group", "plt_hv"),
]


def pd_repeat(kind, word, lst):
    cnt = f"plt_pd_{kind}_n"
    return [
        num("integer", cnt, f"How many plant {word}s are present in the plot?", 0, 20, f"selected(${{plt_pd_type}}, '{kind}')"),
        r("note", f"plt_pd_{kind}_intro", f"Now name and rate the most important {word}s present in this plot (up to 5).",
          relevant=f"${{{cnt}}} > 0"),
        r("begin_repeat", f"plt_pd_{kind}s", f"{word.capitalize()} ${{pd_{kind}_no}}", relevant=f"${{{cnt}}} > 0",
          rcount=f"if(${{{cnt}}} > 5, 5, ${{{cnt}}})"),
        r("calculate", f"pd_{kind}_no", calc="position(..)"),
        r(f"select_one {lst}", f"pd_{kind}", f"{word.capitalize()} ${{pd_{kind}_no}}", required="yes"),
        r("text", f"pd_{kind}_oth", "Other (specify)", relevant=f"selected(${{pd_{kind}}}, 'other')", required="yes"),
        r("select_one s26", f"pd_{kind}_level", f"Severity of this {word} in the plot (rated by the enumerator)", required="yes"),
        r("end_repeat", f"plt_pd_{kind}s"),
    ]


PEST = [
    r("begin_group", "plt_pd", "Pest and disease", relevant=SEL("pest_disease")),
    r("select_one yes_no", "plt_pd_any", "Are the plants in this plot suffering from any problem?", required="yes"),
    r("select_multiple pd_type", "plt_pd_type", "What are the plants suffering from?", relevant="${plt_pd_any}='yes'", required="yes"),
    *pd_repeat("disease", "disease", "cas_diseases"),
    *pd_repeat("pest", "pest", "cas_pests"),
    num("integer", "plt_pd_shoots_cut_n", "Number of plants with shoots cut off by pests in this plot", 0, 9999, "selected(${plt_pd_type}, 'pest')"),
    r("end_group", "plt_pd"),
    r("begin_group", "plt_soil", "Soil sampling", relevant=SEL("soil")),
    r("note", "plt_soil_note", "Collect soil samples as per the protocol. Label each sample and send them to the soil lab."),
    r("date", "plt_soil_date", "Soil sample date", required="yes", constraint=". <= today()", cmsg="Cannot be in the future"),
    r("end_group", "plt_soil"),
    r("begin_group", "plt_micro", "Microbiological determinations", relevant=SEL("microbial")),
    r("note", "plt_micro_note", "Take a root sample in each plot, label it and send it to the microbial lab."),
    r("date", "plt_micro_date", "Date of sampling for the microbial lab", required="yes", constraint=". <= today()", cmsg="Cannot be in the future"),
    r("end_group", "plt_micro"),
]

EXTENSIONS = {
    **ADM_EXT,
    "plt": PLOT_ID + OBS,      # after begin_group plt; block row plt_stand is relabelled and moved after the dates
    "plt_stand": PLANTS + HARVEST + PEST,
}
EXTENSION_CHOICES = [
    *S["s26"],
    c("entry_method", "scan", "Scan barcode"), c("entry_method", "manual", "Enter manually"),
    *[c("plt_measures", code, label) for code, label in [
        ("observation", "Unforeseen observation"), ("planting", "Planting date"), ("replanting", "Replanting date"),
        ("plants", "Plant number"), ("height", "Plant height"), ("leaves", "Leaf number"), ("spad", "SPAD"),
        ("harvest", "Harvest"), ("pest_disease", "Pest and disease"), ("soil", "Soil sampling"),
        ("microbial", "Microbiological determinations"), ("stems", "Stem number")]],
    c("plant_slots", "none", "None"), *[c("plant_slots", f"p{i}", f"Plant number {i}") for i in range(1, 10)],
    c("mass_unit", "kg", "kg"), c("mass_unit", "g", "g"),
    c("pd_type", "disease", "Disease"), c("pd_type", "pest", "Pest"),
    *[c("cas_diseases", k, v) for k, v in [("cmd", "Cassava mosaic disease (CMD)"), ("cbsd", "Cassava brown streak disease (CBSD)"),
                                           ("cbb", "Cassava bacterial blight (CBB)"), ("anthracnose", "Cassava anthracnose disease"),
                                           ("root_rot", "Root rot"), ("other", "Other (specify)")]],
    *[c("cas_pests", k, v) for k, v in [("whitefly", "Whitefly"), ("mealybug", "Cassava mealybug"), ("green_mite", "Cassava green mite"),
                                        ("grasshopper", "Grasshoppers"), ("termites", "Termites"), ("rodents", "Rodents"),
                                        ("other", "Other (specify)")]],
]
REPLACE_LISTS = {
    "adm1": [("site_1", "Trial site 1 (replace with the trial's sites)"), ("site_2", "Trial site 2"), ("site_3", "Trial site 3")],
    "arm": [("t1", "Treatment 1 (replace with the trial's treatments)"), ("t2", "Treatment 2"), ("t3", "Treatment 3")],
    "mode": [("monitoring", "Field measurement / administrative (no respondent; consent waived)")],
}
RELABEL = {
    "adm_adm1": "Trial site",
    "adm_gps": "Record GPS for the plot",
    "plt_stand": "Number of plants in this plot",
    "cls_enum_comment": "Enumerator comments on this visit (optional)",
}
REHINT = {"adm_gps": "Wait for the accuracy to drop below 10 m where possible.", "plt_stand": "", "plt_observation": "",
          "cls_enum_comment": ""}
GROUP_LABELS = {"adm": "Enumerator details and visit", "plt": "Plot measurements", "cls": "Closing"}
SETTINGS = {"form_title": "BioSSA Season 02 WB3 Cassava 2024 CAS1 (built from SSV v1.2 blocks)",
            "form_id": "biossa_cas1_ssv", "version": "2026110201", "default_language": "English (en)", "style": "pages"}


def drop_set():
    rows = [row for stem in ORDER for row in load_block(stem)[0]]
    return ({row[1] for row in rows if row[0] not in STRUCTURAL and row[1] not in KEEP}
            | {row[1] for row in rows if row[0] == "begin_repeat" and row[1] not in KEEP})


def main():
    assemble_form(ORDER, os.path.join(HERE, "cas_from_blocks.xlsx"), SETTINGS, drop=drop_set(), exempt=EXEMPT,
                  replace_lists=REPLACE_LISTS, extensions=EXTENSIONS, extension_choices=EXTENSION_CHOICES,
                  relabel=RELABEL, rehint=REHINT, group_labels=GROUP_LABELS, gate="",
                  relevant_edits={"adm_gps": "", "plt_observation": SEL("observation"), "plt_stand": SEL("plants")},
                  set_cols={"adm_mode": {"type": "calculate", "calculation": "'monitoring'", "required": "", "label::English (en)": ""},
                            "adm_enum_id": {"type": "calculate", "required": "", "label::English (en)": "",
                                            "calculation": "if(${adm_enum_entry}='scan', ${adm_enum_scan}, ${adm_enum_typed})"},
                            "adm_adm1": {"required": "yes"},
                            "adm_gps": {"required": "yes"},
                            "adm_study_arm": {"type": "calculate", "calculation": REG("treatment"), "label::English (en)": ""},
                            "plt_observation": {"label::English (en)": "Describe the unexpected events and their effects in the plot",
                                                "required": "yes", "appearance": "multiline"},
                            "plt_stand": {"required": "yes", "constraint": NUM(0, 9999)[0], "constraint_message::English (en)": NUM(0, 9999)[1]}},
                  move={"adm_enum_id": "adm_enum_typed", "adm_enum_welcome": "adm_enum_id",
                        "plt_observation": "plt_obs"})


if __name__ == "__main__":
    main()
