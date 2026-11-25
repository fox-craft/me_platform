#!/usr/bin/env python3
"""Assemble the GSTIC "Safeguarding Carbon Sinks and their Sequestration with
Agro-Tech Solutions in Western Uganda" protocol P01, plot characterization for
selecting coffee demo plots (Kabarole, Kasese, Kamwenge; vocabulary source
code GST), from the Question Library blocks.

The source (on KoboToolbox) is a short field protocol: consent, enumerator and
location with GPS, the farmer's socio-demographics, then an observed plot
characterization (land, coffee area and the area offered for the demo, number
of bushes and spacing, varieties, age, intercrops, canopy closure, surrounding
land use, management status, connecting plot, access, general observation).

How the source maps onto the vocabulary — this is the reference design for
the PLT module:

  * plt_area is the area offered for the demo (acres), plt_stand the number of
    coffee bushes and plt_stand_value their spacing in metres; plt_age, the
    observed plt_intercrops, plt_canopy (S36) and plt_mgmt (S37) follow the
    block;
  * the [DESIGN REQUIRED] plt_context becomes three questions with the
    variable's prefix: plt_context_landuse (crops around the plot),
    plt_context_adjacent (a connecting plot outside the demo) and
    plt_context_access;
  * total land owned is frm_land and land under coffee frm_land_coffee (as in
    Tracer II and SNS), both in acres;
  * the location follows SNS: region and district are lists, subcounty and
    parish are typed, and the village is the typed extension adm_adm5;
  * "has the farmer hosted a demo garden before?" has no vocabulary variable
    and is the study extension gst_demo_hosted.

Recodes against the source: varieties (free text) are a list of the Arabica
and Robusta types grown in the three districts, with "other"; education is the
number of years in school, as the source asks; "membership of a group, or
none" is rsp_group_member with the group's name.

Output: gst_from_blocks.xlsx   (validate: xls2xform gst_from_blocks.xlsx /tmp/t.xml)
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from ssvlib import CODES, assemble_form, load_block, r  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
ORDER = ["01_ssv_adm", "02_ssv_rsp", "11_ssv_eco", "16_ssv_frm", "17_ssv_plt"]
STRUCTURAL = {"begin_group", "end_group", "begin_repeat", "end_repeat"}
KEEP = {"adm_enum_id", "adm_mode", "adm_consent_script", "adm_consent", "adm_consent_decline", "adm_end_declined",
        "adm_adm1", "adm_adm2", "adm_adm3", "adm_adm4", "adm_gps",
        "rsp_group_member", "rsp_group_name", "rsp_name", "rsp_sex", "rsp_age", "rsp_marital", "rsp_marital_oth",
        "rsp_educ_years", "rsp_phone1",
        "eco_farming_type",
        "frm_land", "frm_varieties", "frm_varieties_oth",
        "plt_area", "plt_stand", "plt_stand_value", "plt_age", "plt_intercrops", "plt_canopy", "plt_mgmt", "plt_observation"}
LAND = (f"{CODES} or (. >= 0 and . <= ${{frm_land}})", "cannot exceed the total land owned")
DEMO = (f"{CODES} or (. >= 0 and . <= ${{frm_land_coffee}})", "cannot exceed the land under coffee")

EXTENSIONS = {
    "adm_adm4": [r("text", "adm_adm5", "1.3.5 Village", required="yes")],
    "rsp_name": [r("select_one yes_no", "gst_demo_hosted", "2.4 Has the farmer hosted a demo garden before?")],
    "frm_land": [r("decimal", "frm_land_coffee", "3.2 Total land under coffee (acres)", constraint=LAND[0], cmsg=LAND[1])],
    "plt_canopy": [
        r("select_multiple plt_context_landuse", "plt_context_landuse", "3.10 Land use around the plot",
          hint="Record if and which other crops are cultivated around the plot."),
        r("text", "plt_context_landuse_oth", "Other land use (specify)", relevant="selected(${plt_context_landuse}, 'other')")],
    "plt_mgmt": [
        r("select_one yes_no", "plt_context_adjacent", "4.1 Does the farmer have a connecting plot which is not part of the demo plot?"),
        r("select_one yes_no", "plt_context_access", "4.2 Is the plot accessible?")],
}
REPLACE_LISTS = {
    "adm1": [("western", "Western")],
    "adm2": [("kabarole", "Kabarole", "western"), ("kasese", "Kasese", "western"), ("kamwenge", "Kamwenge", "western")],
    "rsp_marital": [("married", "Married"), ("single", "Single"), ("widow", "Widow"), ("widower", "Widower"),
                    ("divorced", "Divorced"), ("separated", "Separated"), ("other", "Other (specify)")],
    "eco_farming_type": [("subsistence", "Subsistence"), ("commercial", "Commercial"), ("both", "Subsistence and commercial")],
    "frm_varieties": [("robusta_clonal", "Robusta, clonal (KR lines)"), ("robusta_seedling", "Robusta, traditional seedlings"),
                      ("arabica_sl", "Arabica SL14 / SL28"), ("arabica_nyasaland", "Arabica Nyasaland"),
                      ("arabica_ruiru", "Arabica Ruiru 11 / Batian"), ("other", "Other (specify)")],
    "plt_intercrops": [("bananas", "Bananas"), ("legumes", "Legumes"), ("cover_crops", "Cover crops"),
                       ("shade_trees", "Shade trees"), ("other", "Others"), ("none", "None")],
    "plt_context_landuse": [("annuals", "Annuals"), ("coffee", "Coffee"), ("other", "Others")],
}
RELABEL = {
    "adm_enum_id": "1.2 Name of enumerator",
    "adm_consent_script": ("Read to the farmer: we are selecting coffee demo plots for the GSTIC project on safeguarding "
                           "carbon sinks with agro-tech solutions in Western Uganda. We would like to ask about you and "
                           "your coffee and to look at the plot. Participation is voluntary."),
    "adm_consent": "Are you willing to participate in this survey?",
    "adm_consent_decline": "If no, give the reason(s) for declining",
    "adm_adm1": "1.3.1 Region", "adm_adm2": "1.3.2 District", "adm_adm3": "1.3.3 Subcounty", "adm_adm4": "1.3.4 Parish",
    "adm_gps": "1.3.6 GPS location",
    "rsp_group_member": "2.1 Is the farmer a member of any producer organization, cooperative or farmer group?",
    "rsp_group_name": "Name of the organization, cooperative or group",
    "eco_farming_type": "2.2 Type of farming involved in",
    "rsp_name": "2.3 Farmer's name", "rsp_sex": "2.5 Farmer's sex", "rsp_age": "2.6 Farmer's age",
    "rsp_marital": "2.7 Farmer's marital status", "rsp_educ_years": "2.8 Farmer's education background (years in school)",
    "rsp_phone1": "2.9 Farmer's phone number",
    "frm_land": "3.1 Total land owned by the farmer (acres)",
    "plt_area": "3.3 Total land under coffee the farmer is willing to offer for the coffee demo (acres)",
    "plt_stand": "3.4 Total number of coffee bushes",
    "plt_stand_value": "3.5 Estimated spacing between coffee stems (metres)",
    "frm_varieties": "3.6 Major coffee varieties planted",
    "plt_age": "3.7 Average age of the coffee bushes (years)",
    "plt_intercrops": "3.8 Intercrops present in the coffee",
    "plt_canopy": "3.9 Assess canopy closure",
    "plt_mgmt": "3.11 General management status of the plot",
    "plt_observation": "4.3 General observation of the plot",
}
REHINT = {
    "adm_enum_id": "If a question is not applicable write NA. Do not leave it blank.",
    "adm_gps": "Wait for the GPS signal to reach an accuracy below 10 metres.",
    "rsp_educ_years": "Enter the number of years spent in school.",
    "rsp_phone1": ("Ask for a working number. It can be for any person in the house, not necessarily the respondent or "
                   "household head. Do not start with 0 or +256."),
    "plt_stand": "Ask the farmer, or count the bushes if the number is not known.",
    "plt_stand_value": "Ask the farmer for an estimate of the spacing between the coffee stems in metres.",
    "frm_varieties": "Ask the farmer which varieties are planted.",
    "plt_age": "Ask the farmer the age of the planted bushes (for mixed ages, the average).",
    "plt_intercrops": "Note the intercrops present.",
    "plt_canopy": "Roughly estimate how the plot is shaded.",
    "plt_mgmt": "Estimate the current management status: vigour of the coffee plants, pruning status, productivity.",
}
GROUP_LABELS = {"adm": "1. Introduction and location", "rsp": "2. Socio-demographic characteristics",
                "eco": "2. Type of farming", "frm": "3. Land and varieties", "plt": "3-4. Plot characterization"}
SETTINGS = {"form_title": "GSTIC Carbon Sinks, Western Uganda: plot characterization (built from SSV blocks)",
            "form_id": "gst_ssv", "version": "2026100501", "default_language": "English (en)", "style": "pages"}


def drop_set():
    """Every block question not kept, and every repeat not kept."""
    rows = [row for stem in ORDER for row in load_block(stem)[0]]
    return ({row[1] for row in rows if row[0] not in STRUCTURAL and row[1] not in KEEP}
            | {row[1] for row in rows if row[0] == "begin_repeat" and row[1] not in KEEP})


def main():
    assemble_form(ORDER, os.path.join(HERE, "gst_from_blocks.xlsx"), SETTINGS, drop=drop_set(),
                  replace_lists=REPLACE_LISTS, extensions=EXTENSIONS, relabel=RELABEL, rehint=REHINT,
                  relevant_edits={"adm_consent_script": "", "adm_consent": "", "adm_gps": ""},
                  group_labels=GROUP_LABELS,
                  set_cols={"adm_mode": {"default": "in_person"}, "adm_enum_id": {"type": "text", "required": "yes"},
                            "adm_adm1": {"required": "yes", "default": "western"},
                            "adm_adm2": {"choice_filter": "adm1=${adm_adm1}", "required": "yes"},
                            "adm_adm3": {"type": "text", "choice_filter": ""}, "adm_adm4": {"type": "text", "choice_filter": ""},
                            "rsp_phone1": {"constraint": "regex(., '^[1-9][0-9]{8}$')",
                                           "constraint_message::English (en)": "9 digits, without the leading 0 or +256"},
                            "plt_area": {"constraint": DEMO[0], "constraint_message::English (en)": DEMO[1]}},
                  move={"rsp_group_member": "rsp", "rsp_group_name": "rsp_group_member"})


if __name__ == "__main__":
    main()
