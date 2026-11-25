#!/usr/bin/env python3
"""Assemble the Tracer II livelihoods survey (GIZ E4D / IITA–OLAM, Sironko &
Bulambuli districts, Uganda) from the Question Library blocks — the worked
example in the tutorial "Building a survey from the library blocks".

The script does programmatically what the tutorial does in the KoboToolbox form
builder: pick blocks, drop questions the study does not need, replace the
placeholder choice lists with the study's real lists, fill the script
placeholders, add the study's own extension questions under the same module
prefixes, gate everything after ADM on consent, and add a settings sheet.

Output: tracer_ii_from_blocks.xlsx (validate: xls2xform tracer_ii_from_blocks.xlsx /tmp/t.xml)

Content — enumerator names, districts, trainings, income sources, services,
foods — is taken from the Tracer II questionnaire itself; sub-county, parish and
village lists are examples to be replaced with the official gazetteer.
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from ssvlib import r, c, CODES, assemble_form  # noqa: E402

# ------------------------------------------------------------ 1. blocks ----
# Tracer II sections -> module blocks, in the order the interview runs
ORDER = ["01_ssv_adm", "02_ssv_rsp", "15_ssv_hhd", "16_ssv_frm", "11_ssv_eco", "06_ssv_exp",
         "09_ssv_out", "05_ssv_kno", "07_ssv_use", "18_ssv_fsn", "13_ssv_cls"]




# ------------------------------------------------- 2. what the study drops ----
DROP = {
    # ADM: no phone mode, no study arm, no anonymous mode in a tracer study
    "adm_cati_time_ok", "adm_cati_battery_ok", "adm_study_arm", "adm_anon_notice", "adm_id_scan",
    # RSP: identity comes from the Olam register; no religion/language/marital in this study
    "rsp_roster_id", "rsp_verify", "rsp_religion", "rsp_lang", "rsp_marital_oth", "rsp_role",
    "rsp_prior_contact", "rsp_is_beneficiary_design", "rsp_displaced_design", "rsp_phone2",
    "rsp_educ_years", "rsp_group_member", "rsp_group_type", "rsp_group_name",
    # HHD: composition and education are rebuilt below as extensions
    "hhd_migrant", "hhd_comp_design", "hhd_max_educ_design",
    # FRM: the tracer does not take a plot/yield inventory
    "frm_area_yield_design", "frm_varieties", "frm_varieties_oth", "frm_typology", "frm_inputs",
    "frm_labor_src", "frm_seed_system", "frm_system", "frm_trees_design",
    # ECO: keep sources, shares, expenditure, income use; drop the rest
    "eco_income_nonfarm", "eco_inc_seasonal_design", "eco_incsrc_matrix_design", "eco_cost_design",
    "eco_credit", "eco_credit_type", "eco_assets", "eco_farming_type", "eco_income_main",
    # EXP: the tracer asks about named trainings only
    "exp_registered", "exp_reg_place", "exp_reg_place_oth", "exp_visited", "exp_visit_farms",
    "exp_visit_times", "exp_accompanied", "exp_info_received", "exp_info_received_oth",
    "exp_video_shown", "exp_session_problems", "exp_session_problems_oth", "exp_materials_qty_design",
    "exp_receiver", "exp_training", "exp_training_n", "exp_training_recency", "exp_demo_design", "exp_support_12m",
    # OUT: income change, income use before/after, practice audit (rebuilt), impacts
    "out_ability_change", "out_timeliness", "out_practice_prevent", "out_practice_prevent_oth",
    "out_practice_control", "out_practice_control_oth", "out_new_learned", "out_new_learned_oth",
    "out_new_applied_design", "out_impact_production", "out_impact_nutrition", "out_impact_othercrops",
    "out_contrib_pct", "out_adopt_year", "out_adopt_extent", "out_adopt_extent_unit", "out_yield_change",
    "out_attrib", "out_attrib_oth", "out_problem_status", "out_practice_audit_design", "out_skills_applied", "out_change",
    # KNO: only media behaviour (radio) and what was heard
    "kno_problem_seen_12m", "kno_3y", "kno_symptoms", "kno_symptoms_oth", "kno_tool_aware", "kno_tool_aware_oth",
    "kno_tool_functions", "kno_tool_functions_oth", "kno_shared_symptoms_12m", "kno_shared_control_12m",
    "kno_self_level", "kno_incidence", "kno_incidence_n", "kno_advice_content", "kno_advice_content_oth",
    "kno_media_why", "kno_media_oth", "kno_media_txt", "kno_event_aware",
    # USE: only contracted youth services
    "use_ever_own", "use_ever_others", "use_count_band", "use_freq", "use_purpose_field", "use_purpose_field_oth",
    "use_purpose_general", "use_purpose_general_oth", "use_services_30d", "use_nonuse_reason",
    "use_nonuse_reason_oth", "use_barrier_device", "use_barrier_service", "use_barrier_service_oth",
    "use_last", "use_pathway", "use_intent", "use_duration", "use_motivation", "use_motivation_oth",
    "use_adherence", "use_supported_n", "use_supported_n_names",
    # FSN: hunger months, HDDS (rebuilt), food environment (rebuilt); no FCS/FIES/HFIAS/MDD
    "fsn_hdds_design", "fsn_fcs", "fsn_mdd_design", "fsn_fies", "fsn_hfias", "fsn_meals", "fsn_food_env_design",
    # CLS: no incentive in this study; debrief rebuilt from S32
    "cls_incentive_script", "cls_incentive_confirm", "cls_debrief_design", "cls_recruit_partner", "cls_recruit_train",
}

# --------------------------------------------- 3. the study's real lists ----
REPLACE_LISTS = {
    "enumerators": [("brian", "Brian"), ("flavia", "Flavia"), ("hellen", "Hellen"), ("scovia", "Scovia"),
                    ("raymond", "Raymond"), ("maimunah", "Maimunah"), ("joseph", "Joseph"), ("derrick", "Derrick"),
                    ("john_paul", "John Paul"), ("david", "David"), ("other", "Other (specify)")],
    "adm1": [("sironko", "Sironko"), ("bulambuli", "Bulambuli")],
    # sub-counties: EXAMPLES — replace with the official list
    "adm2": [("buyobo", "Buyobo", "sironko"), ("busulani", "Busulani", "sironko"), ("butandiga", "Butandiga", "sironko"),
             ("buginyanya", "Buginyanya", "bulambuli"), ("muyembe", "Muyembe", "bulambuli"), ("bunambutye", "Bunambutye", "bulambuli")],
    "adm3": [("buyobo_p1", "Parish A (example)", "", "buyobo"), ("buginyanya_p1", "Parish B (example)", "", "buginyanya")],
    "adm4": [("buyobo_p1_v1", "Village A1 (example)", "", "", "buyobo_p1"), ("buginyanya_p1_v1", "Village B1 (example)", "", "", "buginyanya_p1")],
    "rsp_marital": [("married", "Married"), ("single", "Single"), ("widowed", "Widowed(er)"), ("divorced", "Divorced / separated")],
    "hhd_type": [("live_together", "Live together"), ("single_parent", "Single, divorced or widowed"),
                 ("spouse_away", "Spouse works away"), ("other_adult", "Another adult in charge"), ("child_headed", "Child headed")],
    "rsp_farmer_type": [("a", "Typology A"), ("b", "Typology B"), ("c", "Typology C"), ("d", "Typology D")],
    "frm_crops": [("coffee", "Coffee (Arabica)"), ("matooke", "Matooke (cooking banana)"), ("maize", "Maize"),
                  ("beans", "Beans (incl. iron-rich beans)"), ("sukuma", "Sukuma wiki / collards"), ("irish_potato", "Irish potatoes"),
                  ("sweet_potato", "Sweet potatoes"), ("cassava", "Cassava"), ("pasture", "Pasture grasses"), ("other", "Other (specify)")],
    "frm_land_unit": [("acre", "Acres"), ("ha", "Hectares")],
    "lvstk_species": [("cattle", "Cattle"), ("goats", "Goats"), ("sheep", "Sheep"), ("pigs", "Pigs"),
                      ("chickens", "Chickens"), ("rabbits", "Rabbits"), ("other", "Other")],
    "eco_income_sources": [("coffee", "Coffee"), ("other_crops", "Other crops"), ("livestock", "Livestock"),
                           ("livestock_products", "Livestock products"), ("casual_ag", "Casual labour in agriculture"),
                           ("casual_offfarm", "Casual labour off-farm"), ("trade", "Trade / other business"),
                           ("salary", "Salaried job"), ("pension", "Pension"), ("remittances", "Remittances"), ("other", "Other (specify)")],
    "eco_incuse": [("saving", "Saving"), ("food", "Food"), ("health", "Health"), ("education", "Education"),
                   ("housing", "Shelter / decent housing"), ("transport", "Transport"), ("clothing", "Clothing"),
                   ("land", "Land acquired"), ("livestock", "Livestock"), ("emergency", "Unexpected events / emergency"),
                   ("other", "Other (specify)")],
    "exp_training_named": [("stepwise", "Stepwise (coffee GAP)"), ("pasture", "Pasture grasses"), ("sukuma", "Sukuma wiki / collards"),
                           ("iron_beans", "Iron-rich beans"), ("youth", "Youth training"), ("100weeks", "100 Weeks"),
                           ("biochar", "Biochar"), ("none", "None")],
    "kno_info_source": [("radio", "Radio"), ("friend", "Friend / neighbour"), ("olam_staff", "Olam extension staff"),
                       ("iita_tech", "IITA field technician"), ("none", "None"), ("other", "Other (specify)")],
    "use_paid_service": [("pruning", "Pruning"), ("stumping", "Stumping"), ("spraying", "Spraying"),
                         ("weeding", "Weeding"), ("harvesting", "Harvesting"), ("other", "Other (specify)")],
    "fsn_hunger_months": [(m.lower()[:3], m) for m in ["January", "February", "March", "April", "May", "June", "July",
                                                        "August", "September", "October", "November", "December"]],
}

# ---------------------------------------------- 4. the study's extensions ----
# Named under the module prefix, following the vocabulary's conventions.
HDD_ITEMS = [("cereals", "Starchy staples: posho, bread, chapati, rice, biscuits"),
             ("tubers", "Potatoes, yams, cassava or other roots and tubers"),
             ("vegetables", "Vegetables"), ("fruits", "Fruits"), ("meat", "Meat (including chicken and pork)"),
             ("eggs", "Eggs"), ("fish", "Fresh or dried fish, silver fish"), ("legumes", "Beans, peas, groundnuts, sesame"),
             ("milk", "Milk or milk products"), ("oils", "Oil, fat, butter, ghee"), ("sugar", "Sugar or honey"),
             ("condiments", "Condiments, coffee, tea")]
PHA_ITEMS = [("timely_harvest", "Picks only red cherries (coffee) / yellowish pods (beans) at harvest"),
             ("processing_18h", "Processes red cherries within 18 hours of picking"),
             ("clean_store", "Cleans and disinfects the storage facility"),
             ("dry_raised", "Dries on raised stands, tarpaulin or trays to the recommended moisture"),
             ("sort_grade", "Sorts and grades out husks, foreign material and damaged parchment")]

EXTENSIONS = {
    # after hhd_head: the tracer's "position in household" and the head's name
    "hhd_head": [
        r("select_one hhd_position", "hhd_position", "Position of the respondent in the household",
          relevant="${hhd_head}='no'"),
        r("text", "hhd_head_name", "Name of the household head", relevant="${hhd_head}='no'"),
    ],
    # after frm_land_unit: land under coffee
    "frm_land_unit": [
        r("decimal", "frm_land_coffee", "Of that, how much is under coffee?", hint="Same unit as the total.",
          constraint=f"{CODES} or (. >= 0 and . <= ${{frm_land}})", cmsg="cannot exceed the total land cultivated"),
    ],
    # after hhd_size
    "hhd_size": [
        r("integer", "hhd_n_m", "How many of them are male?", constraint=". >= 0 and . <= ${hhd_size}", cmsg="cannot exceed household size"),
        r("integer", "hhd_n_f", "How many of them are female?", constraint=". + ${hhd_n_m} = ${hhd_size}", cmsg="male + female must equal household size"),
        r("integer", "hhd_age_u7", "Aged under 7", constraint=". >= 0", cmsg="0 or more"),
        r("integer", "hhd_age_7_14", "Aged 7 to 14", constraint=". >= 0", cmsg="0 or more"),
        r("integer", "hhd_age_15_24", "Aged 15 to 24", constraint=". >= 0", cmsg="0 or more"),
        r("integer", "hhd_age_25_64", "Aged 25 to 64", constraint=". >= 0", cmsg="0 or more"),
        r("integer", "hhd_age_65p", "Aged 65 and above",
          constraint=". >= 0 and (. + ${hhd_age_u7} + ${hhd_age_7_14} + ${hhd_age_15_24} + ${hhd_age_25_64}) = ${hhd_size}",
          cmsg="age bands must add up to the household size"),
        r("select_one hhd_max_educ", "hhd_max_educ", "Highest level of education of the household head"),
    ],
    # after eco_incuse: before/after the program
    "eco_incuse": [
        r("select_multiple eco_incuse", "eco_incuse_after", "And after the project trainings: the three most important uses of income",
          constraint="count-selected(.) <= 3", cmsg="Select at most 3"),
        r("text", "eco_incuse_oth", "Other use (specify)", relevant="selected(${eco_incuse}, 'other') or selected(${eco_incuse_after}, 'other')"),
    ],
    # after exp_training_named: the tracer's per-training income question, as an extension
    "exp_training_named": [
        r("select_one yes_no", "exp_training_income_up", "Has your income from these trained activities increased since you started participating?",
          relevant="not(selected(${exp_training_named}, 'none'))"),
    ],
    # OUT: the green-jobs practice audit (probed, verified), replaces out_practice_audit
    "out_impact_income": [
        r("select_one yes_no", "out_income_up", "Has your household income increased since you started participating in the project?"),
    ] + [r("select_one yes_no", f"out_pha_{code}", f"Post-harvest audit: {label}", hint="Probe and verify; do not simply ask.") for code, label in PHA_ITEMS],
    # KNO media: what was heard
    "kno_media": [
        r("text", "kno_media_station", "Which radio station do you prefer for agricultural information?", relevant="${kno_media}='yes'"),
        r("select_one yes_no", "kno_media_heard_youth", "Have you heard radio messages about Olam-trained youth groups offering farm services in Bulambuli and Sironko?",
          relevant="${kno_media}='yes'"),
        r("select_multiple kno_media_gap", "kno_media_gap", "Which radio messages on good agronomic practices in coffee did you hear?",
          relevant="${kno_media}='yes'"),
        r("text", "kno_media_gap_oth", "Other message (specify)", relevant="selected(${kno_media_gap}, 'other')"),
    ],
    # FSN: HDDS 24-hour recall as twelve yes/no items, and food environment
    "fsn_hunger_months": [
        r("note", "fsn_hdds_intro", "Now I would like to ask about the types of foods that you or anyone else in your household ate yesterday, during the day and at night."),
    ] + [r("select_one yes_no", f"fsn_hdds_{code}", f"In the last 24 hours, did anyone in the household eat: {label}?") for code, label in HDD_ITEMS] + [
        r("calculate", "fsn_hdds_score", calc=" + ".join(f"if(${{fsn_hdds_{code}}}='yes', 1, 0)" for code, _ in HDD_ITEMS)),
        r("select_multiple fsn_food_avail", "fsn_food_avail", "Which foods are naturally available in your area?"),
        r("select_one fsn_food_source", "fsn_food_source", "Where do you mainly get your food from?"),
    ],
    # CLS: the S32 debrief as three questions
    "cls_enum_comment": [
        r("select_one cls_rapport", "cls_debrief_rapport", "Enumerator (private): how did you establish rapport with this respondent?"),
        r("select_one cls_willing", "cls_debrief_willing", "Enumerator (private): overall, how did the respondent give answers?"),
        r("select_one cls_truth", "cls_debrief_truth", "Enumerator (private): how often do you think the respondent was telling the truth?"),
        r("select_one yes_no", "cls_enum_checked", "I certify that I have checked the questionnaire twice and all questions are answered", required="yes"),
    ],
}
EXTENSION_CHOICES = (
    [c("hhd_position", "joint_head", "Joint household head"), c("hhd_position", "spouse", "Spouse of head"),
     c("hhd_position", "family_member", "Another family member"), c("hhd_position", "non_family", "Other non-family member")]
    + [c("hhd_max_educ", "none", "Cannot read or write"), c("hhd_max_educ", "literate", "Can read and write"),
     c("hhd_max_educ", "primary", "Primary"), c("hhd_max_educ", "secondary", "Secondary"), c("hhd_max_educ", "post_secondary", "Post-secondary")]
    + [c("kno_media_gap", "gap_filling", "Gap filling — replacing old and diseased coffee plants"),
       c("kno_media_gap", "swc", "Soil and water conservation: terracing, trenches, water basins"),
       c("kno_media_gap", "desuckering", "Desuckering"), c("kno_media_gap", "pruning", "Pruning"),
       c("kno_media_gap", "fertilizer_rain", "Fertilizer application during the rainy season"),
       c("kno_media_gap", "fertilizer", "Fertilizer application"), c("kno_media_gap", "other", "Other")]
    + [c("fsn_food_avail", k, v) for k, v in [("maize", "Maize"), ("rice", "Rice"), ("sorghum", "Sorghum"), ("millet", "Millet"),
       ("cassava", "Cassava"), ("sweet_potato", "Sweet potatoes"), ("irish_potato", "Irish potatoes"), ("yams", "Yams"),
       ("bread", "Bread, mandazi, chapati"), ("matooke", "Matooke"), ("beans_peas", "Beans and peas"), ("vegetables", "Vegetables"),
       ("groundnuts", "Groundnuts, sesame"), ("fruits", "Fresh fruits"), ("fish", "Fresh or dried fish, silver fish"),
       ("meat", "Meat (including chicken and pork)"), ("eggs", "Eggs"), ("oils", "Oil, fat, butter, ghee"), ("sugar", "Sugar"),
       ("milk", "Milk"), ("condiments", "Condiments (coffee, tea, etc.)")]]
    + [c("fsn_food_source", "own_farm", "Own farm"), c("fsn_food_source", "market", "Market"), c("fsn_food_source", "both", "Both farm and market"),
       c("fsn_food_source", "other", "Other")]
    + [c("cls_rapport", "ease", "With ease"), c("cls_rapport", "persuasion", "With some persuasion"),
       c("cls_rapport", "difficulty", "With difficulty"), c("cls_rapport", "impossible", "It was impossible")]
    + [c("cls_willing", "willingly", "Willingly"), c("cls_willing", "reluctantly", "Reluctantly"),
       c("cls_willing", "persuasion", "With persuasion"), c("cls_willing", "hard", "It was hard to get answers")]
    + [c("cls_truth", "rarely", "Rarely"), c("cls_truth", "sometimes", "Sometimes"), c("cls_truth", "mostly", "Most of the time"),
       c("cls_truth", "always", "All the time")]
)

# ------------------------------------------------------ 5. text edits ----
RELABEL = {
    "adm_adm1": "District", "adm_adm2": "Sub-county", "adm_adm3": "Parish", "adm_adm4": "Village",
    "rsp_name": "Name of the respondent",
    "rsp_phone1": "Phone number of the respondent or the closest person in the household",
    "hhd_head": "Is the respondent the household head (or joint head)?",
    "hhd_size": "How many people live in your household?",
    "frm_crops": "Which crops did the household grow in the last 12 months? (select all that apply)",
    "frm_livestock": "Livestock kept",
    "lvstk_species": "Which animal?",
    "lvstk_n": "How many of them does the household keep?",
    "cls_enum_comment": "Enumerator: observations about the interview",
    "cls_resp_comment": "Does the respondent have any comment or question about the survey?",
    "rsp_program_id": "Olam farmer ID number",
    "rsp_farmer_type": "Farmer typology (from the Olam register)",
    "frm_land": "Total land cultivated by the household in the last 12 months",
    "frm_livestock_n": "How many kinds of livestock does the household keep?",
    "eco_rev_product_12m": "Revenue from selling coffee in the last 12 months (UGX)",
    "eco_share_ag_12m": "Roughly what share of household income came from agriculture and livestock in the last 12 months?",
    "eco_share_nonag_12m": "And what share from sources other than agriculture and livestock?",
    "eco_expenditure_1w": "How much did the household spend in the last 7 days (UGX)?",
    "eco_incuse": "Before the project trainings: what were the three most important uses of household income?",
    "eco_income_sources": "What were the main sources of cash income for the household in the last 18 months?",
    "exp_training_named": "Which of these project trainings have you attended?",
    "out_impact_income": "To what extent has the project affected your household income?",
    "out_impact_food": "To what extent has the project affected your household's food availability?",
    "kno_media": "Do you listen to the radio?",
    "kno_info_source": "How else have you heard about the Olam youth farm services?",
    "use_paid_service": "After hearing about the youth services, which services have you contracted for your farm?",
    "use_paid_service_amount": "How much did you pay for these services in total (UGX)?",
    "fsn_hunger_months": "In which months of the past year did the household have too little food?",
    "adm_consent_script": ("Read to the respondent: My name is [say your name] and I work with IITA on the GIZ E4D / Olam "
                           "livelihoods project. We are conducting a follow-up survey with coffee-farming households in "
                           "Sironko and Bulambuli to understand how your income, farming and food situation have changed. "
                           "The interview takes about 60 minutes. Your answers are confidential and reported only in "
                           "combination with others'. Participation is voluntary; you may skip any question or stop at any "
                           "time without affecting any service you receive from Olam or IITA. Do you have any questions?"),
    "adm_eligible": "Is the respondent the household head, spouse, or another adult able to answer for the household?",
}
CONSTRAINT_EDITS = {"eco_incuse": ("count-selected(.) <= 3", "Select at most 3")}
REHINT = {
    "rsp_phone1": "Ask for a working number; it can be any person in the house. Enter with the country code, e.g. +256 7xx xxx xxx.",
    "hhd_size": "Include only members who live there for at least 3 months per year.",
    "frm_land": "In the unit chosen below (the tracer used acres).",
}


GROUP_LABELS = {"adm": "Section A — Administration and consent", "rsp": "Household identification",
                "hhd": "Household roster", "frm": "Farm profile", "eco": "Household income and its use",
                "exp": "Project trainings", "out": "Outcomes: income and post-harvest practices",
                "kno": "Youth services and radio", "use": "Contracted youth services",
                "fsn": "Food security and dietary diversity", "cls": "Closing and quality assurance"}
SETTINGS = {"form_title": "Tracer II — livelihoods follow-up (built from SSV blocks)", "form_id": "tracer_ii_ssv",
            "version": "2026090801", "default_language": "English (en)", "style": "pages"}


def main():
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "tracer_ii_from_blocks.xlsx")
    assemble_form(ORDER, out, SETTINGS,
                  drop=DROP | {"adm_anon"},                      # tracer never runs anonymous
                  replace_lists=REPLACE_LISTS, extensions=EXTENSIONS, extension_choices=EXTENSION_CHOICES,
                  relabel=RELABEL, rehint=REHINT, constraint_edits=CONSTRAINT_EDITS,
                  relevant_edits={"adm_consent_script": "", "adm_consent": ""},   # no anon flag -> always shown
                  group_labels=GROUP_LABELS)


if __name__ == "__main__":
    main()
