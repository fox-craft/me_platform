#!/usr/bin/env python3
"""Assemble the ICT4BXW Analogue campaign feedback survey (Rwanda, materials
distribution to sector and district agronomists) from the Question Library
blocks — questionnaire B of docs/From_Questionnaire_to_KPI.docx.

The original's 35 province/district/sector selects become one three-level
cascade (rw_gazetteer_ac.json holds the lists as the form had them); consent
moves to the front; the receiver's sex is added so the form can feed KPI 6a if
the KPI owner adopts the inclusive reading of KPI 6; the receiver's register
ID (rsp_program_id, else their phone number) is the respondent key.

Output: ac_from_blocks.xlsx   (validate: xls2xform ac_from_blocks.xlsx /tmp/t.xml)
"""
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from ssvlib import assemble_form, load_block, r, c  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
ORDER = ["01_ssv_adm", "02_ssv_rsp", "06_ssv_exp", "12_ssv_nds", "07_ssv_use", "13_ssv_cls"]

KEEP = {
    "adm_enum_id", "adm_enum_id_oth", "adm_mode", "adm_consent_script", "adm_consent", "adm_consent_decline", "adm_end_declined",
    "adm_adm1", "adm_adm2", "adm_adm3", "adm_site_type", "adm_gps",
    "rsp_name", "rsp_role", "rsp_sex", "rsp_phone1",
    "exp_registered",          # becomes the exp_materials_received calculate; the anchor for the materials questions
    "nds_useful", "nds_useful_why", "nds_useful_oth", "nds_more", "nds_freq_needed", "nds_open",
    "use_intent",
    "cls_enum_comment",
}
STRUCTURAL = {"begin_group", "end_group", "begin_repeat", "end_repeat"}


def drop_set():
    # a begin_repeat name is droppable (assemble_form then drops the whole repeat); groups are not
    return {row[1] for stem in ORDER for row in load_block(stem)[0]
            if (row[0] == "begin_repeat" or row[0] not in STRUCTURAL) and row[1] not in KEEP}


slug = lambda s: s.lower().replace(" ", "_").replace("'", "")
G = json.load(open(os.path.join(HERE, "rw_gazetteer_ac.json"), encoding="utf-8"))
PROVINCES = [("kigali", "City of Kigali"), ("north", "Northern Province"), ("south", "Southern Province"),
             ("east", "Eastern Province"), ("west", "Western Province")]
DISTRICTS = [(slug(d), d, p) for d, p in G["districts"].items()]
SECTORS = [(f"{slug(d)}_{slug(s)}", s, "", slug(d)) for d, ss in G["sectors"].items() for s in ss]

REPLACE_LISTS = {
    "enumerators": [("charles", "Charles"), ("immacule", "Immacule"), ("alfred", "Alfred"), ("frank", "Frank"), ("other", "Other (specify)")],
    "adm1": PROVINCES, "adm2": DISTRICTS, "adm3": SECTORS,
    "rsp_role": [("agronomist_sector", "Sector agronomist"), ("agronomist_district", "District agronomist"),
                 ("psf_member", "PSF member"), ("other", "Other (specify)")],
    "nds_useful_why": [("educate", "Educate farmers on banana agronomy"), ("training", "Support us in training farmers on BXW disease"),
                       ("calendar", "Guide for the banana agronomic calendar"), ("digital", "Guide for digital tools"), ("other", "Other (specify)")],
    "nds_freq_needed": [("7", "Daily"), ("5", "Weekly"), ("4", "Every two weeks"), ("3", "Monthly"), ("2", "Once in 3-6 months"),
                        ("1", "Once a year"), ("one_time", "One time"), ("0", "Never")],
}
EXTENSION_CHOICES = [c("area_unit", "ha", "Hectares"), c("area_unit", "acre", "Acres")]

EXTENSIONS = {
    "rsp_role": [r("text", "rsp_role_oth", "Specify the position", relevant="${rsp_role}='other'")],
    # EXP: the distribution record (the vocabulary's exp_receiver and exp_materials_qty, designed for this form)
    "exp_registered": [
        r("select_one yes_no", "exp_receiver_present", "Is the sector or district agronomist available to receive the materials?", required="yes"),
        r("integer", "exp_materials_qty_booklet", "Number of booklets handed over", constraint=". >= 0", cmsg="0 or more"),
        r("integer", "exp_materials_qty_poster_small", "Number of small posters handed over", constraint=". >= 0", cmsg="0 or more"),
        r("integer", "exp_materials_qty_poster_large", "Number of big posters handed over", constraint=". >= 0", cmsg="0 or more"),
    ],
    # NDS: planning figures (the vocabulary's nds_reach_known / nds_reach_est by population)
    "nds_freq_needed": [
        r("integer", "nds_reach_est_farmers", "How many farmers in your working area need to be reached by these materials?", constraint=". >= 0", cmsg="0 or more"),
        r("select_one yes_no", "nds_reach_known_farms", "Do you know the number of banana farms in your working area (in estimation)?"),
        r("integer", "nds_reach_est_farms", "How many banana farms are in your working area?", relevant="${nds_reach_known_farms}='yes'", constraint=". >= 0", cmsg="0 or more"),
        r("select_one yes_no", "nds_reach_known_area", "Do you know the total area of those banana farms (in estimation)?"),
        r("decimal", "nds_reach_est_area", "What is the total area of those farms?", relevant="${nds_reach_known_area}='yes'", constraint=". >= 0", cmsg="0 or more"),
        r("select_one area_unit", "nds_reach_area_unit", "Unit", relevant="${nds_reach_known_area}='yes'"),
    ],
}

RELABEL = {
    "adm_consent_script": ("Read: I am visiting on behalf of the ICT4BXW project, implemented by RAB and IITA, to distribute booklets, small posters "
                           "and big posters with content to teach and guide farmers, farmer promoters and sector and district agronomists on banana "
                           "agronomy and BXW prevention and control. The materials also present the digital tools (BXW App and 845 services) that carry "
                           "the same information together with BXW diagnosis procedures. Your comments and concerns are welcome. Thank you."),
    "adm_consent": "Does the respondent agree?",
    "adm_adm1": "Select province", "adm_adm2": "Select district", "adm_adm3": "Select sector",
    "adm_site_type": "Where does the visit take place?",
    "adm_gps": "Record the GPS coordinates of the sector or district office",
    "rsp_name": "Name of the person who received the materials", "rsp_role": "Position of the person who received the materials",
    "rsp_sex": "Sex of the person who received the materials",
    "rsp_phone1": "Primary phone number of the sector or district agronomist or person who received the materials",
    "nds_useful": "Are these materials useful to you and farmers in your sector?",
    "nds_useful_why": "Indicate the importance of these paper-based materials for banana cultivation",
    "nds_useful_oth": "Specify other importance that you think these paper-based materials can offer to farmers",
    "nds_more": "Do you wish to receive more of such paper-based materials in future?",
    "nds_freq_needed": "How often do you think these materials will be useful?",
    "nds_open": "Do you have any other needs for developing banana production in this location?",
    "use_intent": "Do you plan to use the information on the materials?",
    "cls_enum_comment": "Enumerator comment",
}
REHINT = {"adm_gps": "This should be the office location. The coordinates are used to retrace the office during subsequent visits.",
          "rsp_phone1": "Omit the country code and start with zero (e.g. 0732901692); this is the reception number.",
          "rsp_name": "", "nds_freq_needed": ""}
RELEVANT = {"adm_consent_script": "", "adm_consent": "", "adm_gps": "",
            "nds_useful_why": "${nds_useful}='yes'", "nds_useful_oth": "selected(${nds_useful_why}, 'other')",
            "adm_adm2": "", "adm_adm3": ""}
GROUP_LABELS = {"adm": "Visit setup, consent and location", "rsp": "Receiver of the materials", "exp": "Materials handed over",
                "nds": "Agronomist feedback and planning figures", "use": "Intention to use", "cls": "Closing"}
SETTINGS = {"form_title": "ICT4BXW Analogue campaign feedback survey (built from SSV blocks)", "form_id": "ac_ssv",
            "version": "2026092201", "default_language": "English (en)", "style": "pages"}


def main():
    out = os.path.join(HERE, "ac_from_blocks.xlsx")
    assemble_form(ORDER, out, SETTINGS, drop=drop_set(), replace_lists=REPLACE_LISTS, extensions=EXTENSIONS,
                  extension_choices=EXTENSION_CHOICES, relabel=RELABEL, rehint=REHINT, relevant_edits=RELEVANT,
                  group_labels=GROUP_LABELS,
                  set_cols={"adm_mode": {"default": "in_person"}, "adm_site_type": {"default": "office"},
                            "adm_adm2": {"choice_filter": "adm1=${adm_adm1}"}, "adm_adm3": {"choice_filter": "adm2=${adm_adm2}"},
                            "nds_freq_needed": {"type": "select_one nds_freq_needed"},        # S9 variant + one_time
                            "rsp_phone1": {"required": "yes"}, "rsp_sex": {"required": "yes"},
                            # a derived flag the KPI map can use if the inclusive reading of KPI 6 is adopted; it is NOT exp_registered
                            "exp_registered": {"type": "calculate", "name": "exp_materials_received",
                                               "calculation": "if(coalesce(${exp_materials_qty_booklet}, 0) + coalesce(${exp_materials_qty_poster_small}, 0) + coalesce(${exp_materials_qty_poster_large}, 0) > 0, 'yes', 'no')"}},
                  move={"rsp_sex": "rsp_name"})


if __name__ == "__main__":
    main()
