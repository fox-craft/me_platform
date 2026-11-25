#!/usr/bin/env python3
"""Assemble the Uganda annual outcome and practice-adoption survey (the form
titled "Online Survey to Assess the Extent of Use of ICT Decision Support
Tools/apps by User") from the Question Library blocks — questionnaire C of
docs/From_Questionnaire_to_KPI.docx.

The original asks, for coffee, beans and maize, whether each of some
twenty-five practices was applied in each of two seasons, who decided and on
what area — about 290 questions. Here they are one repeat group, frm_practice,
with eight variables; the enumerator adds a row per practice actually
discussed (a practice once per crop and season). Seasonal income and
area/yield are repeats too, their crop, season and source calculated from the
instance so that none can be entered twice (see season_repeats). Two blocks the
original lacks are appended and labelled as recommended additions: the tool
questions its title promises (KN + USE, feeding KPI 12 for the apps) and the
training questions that feed KPI 6 (EXP).

The enumerator's name is typed, as in the source. The training list (a
recommended addition) names trainings on the three tools and on CSA practices.

Location: region is a select; district, subcounty, parish and village are
text until the Uganda gazetteer cascade is loaded (see README).

Output: ugo_from_blocks.xlsx   (validate: xls2xform ugo_from_blocks.xlsx /tmp/t.xml)
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from ssvlib import assemble_form, load_block, r, c, CODES  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
ORDER = ["01_ssv_adm", "02_ssv_rsp", "15_ssv_hhd", "16_ssv_frm", "11_ssv_eco", "19_ssv_res",
         "05_ssv_kno", "07_ssv_use", "06_ssv_exp", "13_ssv_cls"]

KEEP = {
    "adm_enum_id", "adm_mode", "adm_consent_script", "adm_consent", "adm_consent_decline", "adm_end_declined",
    "adm_adm1", "adm_adm2", "adm_adm3", "adm_adm4", "adm_gps",
    "rsp_group_member", "rsp_group_type", "rsp_group_name", "rsp_program_id", "rsp_name", "rsp_phone1", "rsp_sex", "rsp_age", "rsp_educ_years",
    "hhd_head",
    "frm_land_unit", "frm_crops",
    "res_shock_12m", "res_severity", "res_coping", "res_ability_now", "res_ability_next",
    "kno_tool_aware", "kno_tool_aware_oth", "use_ever_own", "use_freq",
    "exp_registered", "exp_training_named",
    "cls_enum_comment",
}
STRUCTURAL = {"begin_group", "end_group", "begin_repeat", "end_repeat"}


def drop_set():
    names = {row[1] for stem in ORDER for row in load_block(stem)[0] if row[0] not in STRUCTURAL and row[1] not in KEEP}
    return names | {"frm_livestock"}          # the livestock repeat group is not asked in this survey


PRACTICES = [  # canonical practice codelist for this study (a code, not ninety questions)
    ("improved_variety", "Improved varieties"), ("pest_traps", "Pest traps"), ("phytosanitary", "Phytosanitary measures (plucking and burning infected parts)"),
    ("pesticide", "Pesticides / fungicides"), ("mech_weeding", "Mechanical weeding"), ("herbicide", "Chemical weed control (herbicides)"),
    ("manure", "Manure"), ("inorganic_fert", "Inorganic fertilizers"), ("other_fertility", "Other soil-fertility management"),
    ("pruning", "Pruning and/or desuckering"), ("cover_crop", "Cover crops"), ("gap_filling", "Gap filling to recommended densities"),
    ("line_planting", "Line planting to recommended densities"), ("intercrop", "Intercropping"), ("stumping", "Stumping"),
    ("bottle_irrig", "Bottle irrigation"), ("drip_irrig", "Drip irrigation"), ("sprinkler_irrig", "Sprinkler irrigation"),
    ("mulching", "Mulching"), ("trenches", "Trenches"), ("grass_bunds", "Grass bunds"), ("water_tank", "Water-harvesting tank(s)"),
    ("underground_catchment", "Underground water catchment"), ("shade_trees", "Shade trees"),
    ("ph_sorting", "Post-harvest: sorting"), ("ph_grading", "Post-harvest: grading"), ("ph_storage", "Post-harvest: storage facility"),
    ("ph_drying", "Post-harvest: drying"), ("other", "Other practice (specify)"),
]
SHOCKS = [("rain_much", "Too much rain"), ("rain_little", "Too little rain"), ("erosion", "Erosion of land"), ("land_loss", "Loss of land"),
          ("food_price", "Sharp increase in the price of food"), ("theft_belongings", "Someone stealing or destroying belongings"),
          ("no_crop_inputs", "Not being able to access inputs for crops"), ("crop_disease", "Disease affecting crops"), ("crop_pests", "Pests affecting crops"),
          ("crop_theft", "Theft of crops"), ("no_lvstk_inputs", "Not being able to access inputs for livestock"), ("lvstk_disease", "Disease affecting livestock"),
          ("animal_theft", "Someone stealing animals"), ("no_fair_price", "Not being able to sell crops, livestock or other products at a fair price"),
          ("illness", "Severe illness in the family"), ("death", "Death in the household")]

REPLACE_LISTS = {
    "adm1": [("central", "Central"), ("western", "Western"), ("eastern", "Eastern"), ("northern", "Northern")],
    "rsp_group_type": [("po", "Production organisation (PO)"), ("cooperative", "Cooperative"), ("farmer_group", "Farmer group"), ("other", "Other")],
    "frm_land_unit": [("acre", "Acres"), ("ha", "Hectares")],
    "frm_crops": [("coffee", "Coffee"), ("beans", "Beans"), ("maize", "Maize"), ("other", "Other")],
    "res_shock_12m": SHOCKS + [("none", "None of these")],
    "kno_tool_aware": [("stepwise", "Stepwise smartphone app"), ("shade_tree_advice", "Shade Tree Advice smartphone app"),
                      ("seasonal_tool", "Seasonal Characteristic Tool"), ("none", "None"), ("other", "Other (specify)")],
    "exp_training_named": [("stepwise", "Stepwise smartphone app training"), ("shade_tree", "Shade Tree Advice app training"),
                           ("seasonal_tool", "Seasonal Characteristic Tool training"),
                           ("csa_gap", "CSA / good agronomic practices for coffee, beans and maize"), ("none", "None")],
}
EXTENSION_CHOICES = (
    [c("bnf_marital", n, l) for n, l in [("married", "Married"), ("single", "Single"), ("widowed", "Widow / widower"), ("divorced", "Divorced"),
                                         ("separated", "Separated"), ("other", "Other (specify)")]]
    + [c("season", "s2021b", "July - December 2021"), c("season", "s2022a", "January - May 2022")]
    + [c("inc_source", "on_farm", "On-farm income"), c("inc_source", "off_farm", "Off-farm income")]
    + [c("prc_code", n, l) for n, l in PRACTICES]
    + [c("gen_decider", n, l) for n, l in [("husband", "Husband"), ("wife", "Wife"), ("joint", "Both husband and wife"), ("child", "Son / daughter"), ("other", "Other")]]
    + [c("tree_species", n, l) for n, l in [("grevillea", "Grevillea"), ("albizia", "Albizia"), ("ficus", "Ficus"), ("cordia", "Cordia"), ("other", "Other (specify)")]]
    + [c("res_ability", "4", "Better than before these difficult times"), c("res_ability", "3", "The same as before these difficult times"),
       c("res_ability", "2", "Worse than before these difficult times")]
)
NONNEG = (f"{CODES} or . >= 0", "0 or more, or -97 / -98 / -99")


def season_repeats(seasons, year):
    """The area/yield and seasonal-income repeats for two seasons, given as ((code, label), (code, label)).

    Their keys are calculated from the instance, so no crop, season or income source can be entered
    twice: area/yield is one instance per crop grown and season (crops in the order ticked, the two
    seasons in turn), and income is four fixed instances (on-farm then off-farm, each for both seasons).
    """
    (s1, l1), (s2, l2) = seasons
    first = "(position(..) - 1) mod 2 = 0"
    area_yield = [
        r("begin_repeat", "frm_area_yield", "Area and yield — one per crop grown and season", rcount="count-selected(${frm_crops}) * 2"),
        r("calculate", "ay_crop", calc="selected-at(${frm_crops}, int((position(..) - 1) div 2))"),
        r("calculate", "ay_crop_label", calc="jr:choice-name(${ay_crop}, '${frm_crops}')"),
        r("calculate", "ay_season", calc=f"if({first}, '{s1}', '{s2}')"),
        r("calculate", "ay_season_label", calc=f"if({first}, '{l1}', '{l2}')"),
        r("decimal", "ay_area", "What area of land was cultivated with ${ay_crop_label} in the season of ${ay_season_label}?",
          hint="For coffee, the area under coffee (the same in both seasons).", constraint=NONNEG[0], cmsg=NONNEG[1]),
        r("select_one frm_land_unit", "ay_area_unit", "Unit"),
        r("decimal", "ay_yield_kg", "What was your ${ay_crop_label} yield from the season of ${ay_season_label} (kg)?",
          hint="Convert the unit reported by the farmer to kg.", constraint=NONNEG[0], cmsg=NONNEG[1]),
        r("end_repeat", "frm_area_yield"),
    ]
    income = [
        r("begin_repeat", "eco_inc_seasonal", f"Seasonal income, {year}", rcount="4"),
        r("calculate", "inc_season", calc=f"if(position(..) = 1 or position(..) = 3, '{s1}', '{s2}')"),
        r("calculate", "inc_source", calc="if(position(..) <= 2, 'on_farm', 'off_farm')"),
        r("calculate", "inc_label", calc=(f"if(position(..) = 1, 'on-farm income from the season of {l1}', "
                                          f"if(position(..) = 2, 'on-farm income from the season of {l2}', "
                                          f"if(position(..) = 3, 'off-farm income from the season of {l1}', "
                                          f"'off-farm income from the season of {l2}')))")),
        r("decimal", "inc_amount", "What was your ${inc_label} (UGX)?", constraint=NONNEG[0], cmsg=NONNEG[1]),
        r("end_repeat", "eco_inc_seasonal"),
    ]
    return area_yield, income


AREA_YIELD, INCOME = season_repeats((("s2021b", "July to December 2021"), ("s2022a", "January to May 2022")), "2021/22")
# a practice is asked once per crop and season, a shade-tree species once (the "other" codes may repeat)
PRC_UNIQUE = ("starts-with(., 'other') or count(../../frm_practice[prc_crop = current()/../prc_crop and "
              "prc_season = current()/../prc_season and prc_code = current()]) = 1",
              "This practice is already recorded for this crop and season")
TREE_UNIQUE = ". = 'other' or count(../../frm_trees[tree_species = current()]) = 1", "This species already has a row"

EXTENSIONS = {
    # location: village is a fifth level in Uganda (per-country extension of the four-level core)
    "adm_adm4": [r("text", "adm_adm5", "Village", hint="Text until the Uganda gazetteer cascade is loaded.")],
    # the beneficiary / respondent distinction (the vocabulary's rsp_is_beneficiary and bnf_ mirror)
    "rsp_group_name": [
        r("select_one yes_no", "rsp_is_beneficiary", "Is the person answering the registered beneficiary?", required="yes"),
        r("text", "bnf_name", "Beneficiary name", relevant="${rsp_is_beneficiary}='no'"),
        r("select_one sex", "bnf_sex", "Beneficiary sex", relevant="${rsp_is_beneficiary}='no'"),
        r("integer", "bnf_age", "Beneficiary age", relevant="${rsp_is_beneficiary}='no'", constraint=f"{CODES} or (. >= 16 and . <= 120)", cmsg="16-120"),
        r("select_one bnf_marital", "bnf_marital", "Beneficiary marital status", relevant="${rsp_is_beneficiary}='no'"),
        r("text", "bnf_marital_oth", "Specify other marital status", relevant="${bnf_marital}='other'"),
        r("integer", "bnf_educ_years", "Beneficiary: number of years attended school", relevant="${rsp_is_beneficiary}='no'", constraint=f"{CODES} or (. >= 0 and . <= 25)", cmsg="0-25"),
    ],
    "hhd_head": [r("text", "hhd_head_name", "Name of the household head", relevant="${hhd_head}='no'")],
    # land tenure decomposition (the vocabulary's frm_land as five values + one unit)
    "frm_land_unit": [
        r("decimal", "frm_land_owned", "Total land owned", constraint=NONNEG[0], cmsg=NONNEG[1]),
        r("decimal", "frm_land_leased_in", "Total land leased in", constraint=NONNEG[0], cmsg=NONNEG[1]),
        r("decimal", "frm_land_leased_out", "Total land leased out", constraint=NONNEG[0], cmsg=NONNEG[1]),
        r("decimal", "frm_land_cultivated", "Total land cultivated", constraint=NONNEG[0], cmsg=NONNEG[1]),
        r("decimal", "frm_land_other", "Total land used for other activities (pastures, forestry, fish farming; excluding the homestead)", constraint=NONNEG[0], cmsg=NONNEG[1]),
    ],
    # area and yield per crop and season; practices; shade trees
    "frm_crops": [
        *AREA_YIELD,
        r("note", "frm_practice_intro", "Practices: for each crop and season, add one row per practice the farmer discusses. A practice not applied is a row with 'No', not a missing row, when the project needs the denominator."),
        r("begin_repeat", "frm_practice", "Practice — one row per practice, crop and season"),
        r("select_one frm_crops", "prc_crop", "Crop", required="yes"),
        r("select_one season", "prc_season", "Season", required="yes"),
        r("select_one prc_code", "prc_code", "Practice", required="yes", constraint=PRC_UNIQUE[0], cmsg=PRC_UNIQUE[1]),
        r("select_one yes_no", "prc_applied", "Did you apply this practice for this crop in this season?", required="yes"),
        r("decimal", "prc_area", "On what area of land?", relevant="${prc_applied}='yes'", constraint=NONNEG[0], cmsg=NONNEG[1]),
        r("select_one frm_land_unit", "prc_area_unit", "Unit", relevant="${prc_applied}='yes'"),
        r("select_one gen_decider", "prc_dm", "Who in your household made the decision on this practice?", relevant="${prc_applied}='yes'"),
        r("text", "prc_detail", "Details (variety names, product names, other practice)",
          relevant="${prc_applied}='yes' and (${prc_code}='improved_variety' or ${prc_code}='pesticide' or ${prc_code}='other_fertility' or ${prc_code}='ph_storage' or ${prc_code}='other')"),
        r("end_repeat", "frm_practice"),
        r("begin_repeat", "frm_trees", "Shade trees in the coffee garden — one row per species"),
        r("select_one tree_species", "tree_species", "Type of shade tree", constraint=TREE_UNIQUE[0], cmsg=TREE_UNIQUE[1]),
        r("text", "tree_species_oth", "Other species (specify)", relevant="${tree_species}='other'"),
        r("integer", "tree_n", "Number of trees of this type", constraint=NONNEG[0], cmsg=NONNEG[1]),
        r("end_repeat", "frm_trees"),
    ],
    # seasonal income: the four season x source instances
    "eco": [
        *INCOME,
    ],
    # tool use per named tool (recommended addition): which tool was used most
    "use_freq": [r("select_one kno_tool_aware", "use_tool_main", "Which of the tools do you use most?", relevant="${use_ever_own}='yes'")],
}

RELABEL = {
    "adm_consent_script": ("Read: We are inviting you to participate in this survey on the extent of use of ICT decision-support tools and on your "
                           "farm practices this year. Completing the survey takes about 40 minutes. Participation is voluntary and answers are confidential."),
    "adm_enum_id": "1.2 Name of enumerator",
    "adm_consent": "Are you willing to participate in this survey?", "adm_consent_decline": "If no, give reason(s) for declining",
    "adm_adm1": "Region", "adm_adm2": "District", "adm_adm3": "Subcounty", "adm_adm4": "Parish", "adm_gps": "GPS location",
    "rsp_group_member": "Is the respondent a member of a production organisation, group or cooperative?", "rsp_group_type": "Type of organisation",
    "rsp_group_name": "PO / group / cooperative name",
    "rsp_program_id": "PO member number of the beneficiary", "rsp_name": "Name of the primary respondent",
    "rsp_phone1": "Phone number of the respondent or the closest person in the household",
    "rsp_sex": "Respondent's sex", "rsp_age": "Respondent's age", "rsp_educ_years": "Number of years spent in formal education by the respondent",
    "hhd_head": "Are you the head of the household?",
    "frm_land_unit": "Unit for the land questions", "frm_crops": "What major crops did you grow this year?",
    "res_shock_12m": "Did you experience any of these shocks during the past 12 months?",
    "res_severity": "How severe was the impact of these shocks on household food consumption?",
    "res_coping": "What technologies and/or control measures did you use to cope with the above climate extremes?",
    "res_ability_now": "After experiencing the above-mentioned shocks, would you say that right now your household's ability to meet its food needs is:",
    "res_ability_next": "Looking ahead over the next year, do you believe your household's ability to meet its food needs will be:",
    "kno_tool_aware": "Recommended addition — which of these decision-support tools do you know?",
    "use_ever_own": "Recommended addition — have you used any of these tools for decisions on your own farm?",
    "use_freq": "Recommended addition — how often do you use it?",
    "exp_registered": "Recommended addition — are you registered as a participant of the project?",
    "exp_training_named": "Recommended addition — which of the project's trainings have you attended?",
    "cls_enum_comment": "Enumerator comment",
}
REHINT = {"adm_adm2": "Text until the Uganda gazetteer cascade is loaded.", "adm_adm3": "Text until the Uganda gazetteer cascade is loaded.",
          "adm_adm4": "Text until the Uganda gazetteer cascade is loaded.",
          "rsp_phone1": "Ask for a working number; it can be for any person in the house (no leading 0 or +256).",
          "rsp_program_id": "From the PO register; this is the key that joins survey rounds.", "frm_land_unit": "Acres in this study.",
          "res_coping": "", "rsp_educ_years": "", "rsp_age": ""}
RELEVANT = {"adm_consent_script": "", "adm_consent": "", "adm_gps": "",
            "rsp_group_type": "${rsp_group_member}='yes'", "rsp_group_name": "${rsp_group_member}='yes'",
            "res_severity": "not(selected(${res_shock_12m}, 'none'))", "res_coping": "not(selected(${res_shock_12m}, 'none'))",
            "use_ever_own": "not(selected(${kno_tool_aware}, 'none'))", "use_freq": "${use_ever_own}='yes'",
            "kno_tool_aware_oth": "selected(${kno_tool_aware}, 'other')"}
GROUP_LABELS = {"adm": "1. Survey information and consent", "rsp": "2. Socio-demographic characteristics", "hhd": "2b. Household",
                "frm": "3-4. Land, crops, area and yield, practices", "eco": "3b. Seasonal income", "res": "5. Resilience — ability to recover from shocks",
                "kno": "6. Decision-support tools (recommended addition)", "use": "6b. Use of the tools (recommended addition)",
                "exp": "7. Project participation and training (recommended addition — feeds KPI 6)", "cls": "Closing"}
SETTINGS = {"form_title": "Annual outcome and practice-adoption survey, Uganda (built from SSV blocks)", "form_id": "ugo_ssv",
            "version": "2026100502", "default_language": "English (en)", "style": "pages"}


def main():
    out = os.path.join(HERE, "ugo_from_blocks.xlsx")
    assemble_form(ORDER, out, SETTINGS, drop=drop_set(), replace_lists=REPLACE_LISTS, extensions=EXTENSIONS,
                  extension_choices=EXTENSION_CHOICES, relabel=RELABEL, rehint=REHINT, relevant_edits=RELEVANT,
                  group_labels=GROUP_LABELS,
                  set_cols={"adm_mode": {"default": "in_person"}, "adm_enum_id": {"type": "text", "required": "yes"},
                            "adm_adm2": {"type": "text", "choice_filter": ""}, "adm_adm3": {"type": "text", "choice_filter": ""},
                            "adm_adm4": {"type": "text", "choice_filter": ""},
                            "frm_land_unit": {"default": "acre"},
                            "res_coping": {"type": "text"},
                            "res_ability_now": {"type": "select_one res_ability"}, "res_ability_next": {"type": "select_one res_ability"},
                            "rsp_program_id": {"required": "yes"}, "rsp_sex": {"required": "yes"},
                            "rsp_phone1": {"constraint": "regex(., '^[1-9][0-9]{8}$')",
                                           "constraint_message::English (en)": "9 digits, without the leading 0 or +256"}},
                  move={"rsp_program_id": "rsp_group_name", "rsp_is_beneficiary": "rsp_program_id"})


if __name__ == "__main__":
    main()
