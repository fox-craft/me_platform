#!/usr/bin/env python3
"""Assemble the BioSSA cassava trial form (CAS) from the SSV v1.2 Question Library blocks:
ADM + TRL + CLS (vocabulary/v1.2/library-blocks/). Same configuration as build_cas_form_v13.py;
TRL is unchanged in v1.2, so the form differs only in its blocks' version (adm_ssv_version = 1.2.0).

(v1.3 notes follow.)

v1.2 build (build_cas_form.py) for comparison: the trial measurements were
study extensions under plt/...; in v1.3 they are the TRL block (trl/...), so
this builder only configures the blocks:
  * ADM: adm_mode is a calculate 'field_measurement' (no respondent, consent
    waived; the core exemption is declared in ssv_exempt); enumerator ID by
    barcode scan or typed (the [PATTERN] in the ADM block); adm_date (block);
    adm_adm1 = trial site; adm_study_arm / adm_study_rep from the plot
    register; adm_ssv_version stamps '1.3'.
  * TRL: plot ID 3 digits; measures as in the source protocol; per-plant
    repeat over 9 plants when height is measured, else 5, and stems / leaves on
    the first 5 only; cassava diseases and pests; rater = enumerator.
  * plt_stand (PLT, "plants in plot") is asked inside the TRL group when the
    'plants' measure is chosen (path trl/plt_stand, in the v1.3 crosswalk).
  * CLS: cls_enum_comment.
Attach plots.csv (plot_id, country, year, season, crop, plot_number, treatment,
rep, unique_id) as form media before previewing or deploying.

Output: ../../forms/cassava-trial-CAS/v1.2/cas_from_blocks.xlsx
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
from ssvlib import CODES, assemble_form, c, load_block, r  # noqa: E402

ROOT = os.path.join(HERE, "..", "..")
BLOCKS = os.path.join(ROOT, "vocabulary", "v1.2", "library-blocks")
ORDER = ["01_ssv_adm", "24_ssv_trl", "13_ssv_cls"]
STRUCTURAL = {"begin_group", "end_group", "begin_repeat", "end_repeat"}
KEEP_ADM_CLS = {"adm_enum_id", "adm_mode", "adm_ssv_version", "adm_date", "adm_adm1", "adm_gps",
                "adm_study_arm", "adm_study_rep", "cls_enum_comment"}
EXEMPT = {"adm_consent": "field-measurement form (adm_mode field_measurement): no respondent, consent waived",
          "rsp_sex": "no respondent; the unit of observation is a trial plot",
          "rsp_id": "no respondent; the plot is identified by trl_plot_id"}
M = "${trl_measures}"
SEL = lambda code: f"selected({M}, '{code}')"  # noqa: E731
REG = lambda col: f"pulldata('plots', '{col}', 'plot_id', ${{trl_plot_id}})"  # noqa: E731
NUM = lambda lo, hi: (f"{CODES} or (. >= {lo} and . <= {hi})", f"{lo}-{hi}, or -97 / -98 / -99")  # noqa: E731
L, CM = "label::English (en)", "constraint_message::English (en)"

EXTENSIONS = {
    "adm_enum_id": [
        r("select_one entry_method", "adm_enum_entry", "How will you enter the enumerator ID?",
          hint="Choose 'Enter manually' only if scanning the barcode is not possible.", required="yes"),
        r("barcode", "adm_enum_scan", "Scan the enumerator barcode", hint="If scanning fails, go back and choose manual entry.",
          relevant="${adm_enum_entry}='scan'", required="yes"),
        r("text", "adm_enum_typed", "Enter the enumerator ID", hint="3 digits (001, 010, 050).",
          relevant="${adm_enum_entry}='manual'", required="yes", constraint="regex(., '^[0-9]{3}$')", cmsg="3 digits, e.g. 007"),
        r("note", "adm_enum_welcome", "Welcome, enumerator ${adm_enum_id}."),
    ],
    "trl_plants_n": [
        r("note", "trl_plants_intro", "Plant height is measured on the 9 centre plants of the net plot; stem number and living "
          "leaves on the first 5 of them. Put 0 if the plant is dead."),
    ],
    "trl_measures": [
        r("integer", "plt_stand", "Number of plants in this plot", relevant=SEL("plants"), required="yes",
          constraint=NUM(0, 9999)[0], cmsg=NUM(0, 9999)[1]),
    ],
}
REPLACE_LISTS = {
    "adm1": [("site_1", "Trial site 1 (replace with the trial's sites)"), ("site_2", "Trial site 2"), ("site_3", "Trial site 3")],
    "arm": [("t1", "Treatment 1 (replace with the trial's treatments)"), ("t2", "Treatment 2"), ("t3", "Treatment 3")],
    "trl_diseases": [("cmd", "Cassava mosaic disease (CMD)"), ("cbsd", "Cassava brown streak disease (CBSD)"),
                     ("cbb", "Cassava bacterial blight (CBB)"), ("anthracnose", "Cassava anthracnose disease"),
                     ("root_rot", "Root rot"), ("other", "Other (specify)")],
    "trl_pests": [("whitefly", "Whitefly"), ("mealybug", "Cassava mealybug"), ("green_mite", "Cassava green mite"),
                  ("grasshopper", "Grasshoppers"), ("termites", "Termites"), ("rodents", "Rodents"), ("other", "Other (specify)")],
}
RELABEL = {"adm_adm1": "Trial site", "adm_gps": "Record GPS for the plot",
           "cls_enum_comment": "Enumerator comments on this visit (optional)"}
REHINT = {"adm_gps": "Wait for the accuracy to drop below 10 m where possible.", "cls_enum_comment": "",
          "trl_id_typed": "3 digits (001, 010, 100).",
          # designer notes from the blocks, cleared as the guide's Step 6 requires (24 Nov 2026)
          "trl_measures": "", "pd_disease": "", "pd_pest": ""}
GROUP_LABELS = {"adm": "Enumerator details and visit", "trl": "Plot measurements", "cls": "Closing"}
SETTINGS = {"form_title": "BioSSA Season 02 WB3 Cassava 2024 CAS1 (built from SSV v1.2 blocks)",
            "form_id": "biossa_cas1_ssv12", "version": "2026112401", "default_language": "English (en)", "style": "pages"}


def drop_set():
    rows = [row for stem in ("01_ssv_adm", "13_ssv_cls") for row in load_block(stem, BLOCKS)[0]]
    return {row[1] for row in rows if row[0] not in STRUCTURAL and row[1] not in KEEP_ADM_CLS}


def main():
    assemble_form(ORDER, os.path.join(ROOT, "forms", "cassava-trial-CAS", "v1.2", "cas_from_blocks.xlsx"), SETTINGS, drop=drop_set(), exempt=EXEMPT,
                  blocks_dir=BLOCKS, replace_lists=REPLACE_LISTS, extensions=EXTENSIONS,
                  extension_choices=[c("entry_method", "scan", "Scan barcode"), c("entry_method", "manual", "Enter manually")],
                  relabel=RELABEL, rehint=REHINT, group_labels=GROUP_LABELS, gate="",
                  constraint_edits={"trl_id_typed": ("regex(., '^[0-9]{3}$')", "3 digits, e.g. 042")},
                  relevant_edits={"adm_gps": "",
                                  "plant_stems_n": f"{SEL('stems')} and position(..) <= 5",
                                  "plant_leaves_n": f"{SEL('leaves')} and position(..) <= 5"},
                  set_cols={"adm_mode": {"type": "calculate", "calculation": "'field_measurement'", "required": "", L: "", "hint::English (en)": ""},
                            "adm_enum_id": {"type": "calculate", "required": "", L: "", "hint::English (en)": "",
                                            "calculation": "if(${adm_enum_entry}='scan', ${adm_enum_scan}, ${adm_enum_typed})"},
                            "adm_adm1": {"required": "yes"},
                            "adm_gps": {"required": "yes"},
                            "adm_study_arm": {"type": "calculate", "calculation": REG("treatment"), L: "", "hint::English (en)": ""},
                            "adm_study_rep": {"type": "calculate", "calculation": REG("rep"), L: "", "hint::English (en)": "",
                                              "constraint": "", CM: ""},
                            "trl_rater": {"type": "calculate", "calculation": "'enumerator'", L: "", "hint::English (en)": "",
                                          "required": "", "default": ""},
                            "trl_plants_n": {"type": "calculate", "calculation": f"if({SEL('height')}, 9, 5)", L: "",
                                             "hint::English (en)": "", "required": "", "constraint": "", CM: ""}},
                  move={"adm_enum_id": "adm_enum_typed", "adm_enum_welcome": "adm_enum_id"})


if __name__ == "__main__":
    main()
