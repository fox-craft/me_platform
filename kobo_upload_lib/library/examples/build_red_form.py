#!/usr/bin/env python3
"""Assemble the REDAA project baseline survey, 2024 ("Restoring Degraded
Environments for Improved Livelihoods in Refugee Settlements and Host
Communities in Uganda"; vocabulary source code RED) from the Question Library
blocks.

The source (on KoboToolbox, v10) is a household baseline in four settlements
and their host communities: Rwamwanja (Kamwenge) and Kyangwali (Kikuube) in
the south-west, Pagirinya (Adjumani) and Bidi Bidi (Yumbe) in the north-west.
It covers consent, location and refugee/host status, the respondent and
household, land, crops, livestock and seasonal income (3), environmental
status and restoration assets (4), soil fertility, training, forest and
energy (5), drivers and impacts of degradation (6), climate-smart agriculture
(7), community engagement (8), and the mother-and-child dietary recall with
FIES (9).

How the source maps onto the vocabulary — this is the reference design for
the ENV module and for rsp_displaced, fsn_mdd, env_soil and env_trees:

  * rsp_displaced is a set of rsp_displaced_* questions asked right after the
    district (status, settlement, country of origin, years in Uganda, refugee
    ID, zone); the settlement list is filtered on the district. A host
    household's location is subcounty, parish and village (adm_adm3, adm_adm4,
    adm_adm5); a refugee household's is zone and cell/village
    (rsp_displaced_zone, adm_adm5);
  * the refugee biometric ID is personal data under the PII rule of §3.4: it
    is optional and belongs in the identifiers dataset, never the analysis
    export;
  * the respondent's position in the household is hhd_head plus hhd_position,
    as in Tracer II; "number of people you stay with" is the banded extension
    hhd_cohabit_band next to hhd_size;
  * land is frm_land (owned) with frm_land_hired, frm_land_cultivated and
    frm_land_other, in acres; area and harvest per crop for the last season of
    2024 are the frm_area_yield repeat, one instance per crop selected in
    frm_crops (the crop comes from the instance, ay_crop =
    selected-at(frm_crops, position - 1)), with ugo's ay_* field names;
  * livestock is the block repeat frm_livestock (lvstk_species, lvstk_n);
  * seasonal income is the eco_inc_seasonal repeat (opening the ECO group) with ugo's inc_season /
    inc_source / inc_amount fields and four fixed instances (on-farm and
    off-farm, January-May and June-December 2024);
  * ENV: env_land_status with the source's four labels on the S35 codes,
    env_land_change_seen + env_land_change_type, env_challenges and their
    causes env_drivers, env_forest (+ why, + uses), env_energy with the weekly
    cost per source (env_energy_cost_<source>), env_energy_change and the
    source market; the drivers section (6) is env_drivers_human (open),
    env_drivers_natural, then the impacts env_drivers_change (income) and
    env_impact_* (productivity, access, health, education, infrastructure,
    livelihood), the vulnerabilities, livelihood change and coping, the
    vulnerable groups, and env_response / env_response_effect;
  * env_trees: restoration assets (afforestation area, trees and species,
    beehives and bee species, woodlots) and garden-tree integration,
    management and reasons for not integrating;
  * env_soil: fertility trend, openness to regeneration practices, amendments
    used, and the organic-material grid as the env_soil_org repeat, one
    instance per source selected (mechanism, unit, kg, price), plus residues,
    who sources and applies them (gen_labor_role_amend), and the challenges;
  * who collects fuel is gen_labor_role_fuel; both use the canonical
    gen_labor_role list;
  * GAP training is exp_training (yes/no, as in SNS) with months since, the
    content, exp_training_n (times in the last year) and the provider;
  * CSA (7) is the USE module: use_csa_current, use_csa_practices, the
    use_csa_duration repeat (use_duration per practice selected),
    use_motivation, use_csa_challenges, use_csa_ease, out_change for the
    productivity change, out_csa_env_changes, out_csa_reverse, exp_csa_support
    with providers, nds_improve for the support needed, use_intent for
    continuing, use_csa_recommend and nds_improve_open;
  * group membership (8.1) is rsp_group_member with the multi-select
    extension rsp_group_types; capacity building is exp_capacity_any and
    adequate support nds_support_adeq;
  * fsn_mdd: the mother-of-a-child-under-23-months screen (fsn_mdd_mother),
    the meal-occasion recall as the fsn_mdd_recall repeat with six fixed
    occasions (what the mother and the child had), then the 22 food groups for
    mother and child (fsn_mdd_m_<group>, fsn_mdd_c_<group>);
  * fsn_fies: the eight FIES items fsn_fies_<item> with the published
    response set (1 yes, 0 no, 98 don't know, 99 refused).

Recodes against the source: three-point "increased / decreased / no change"
answers use the list s19_3, which carries the S19 codes 4 / 3 / 2 (+ -99 don't
know), so they pool with five-point S19 answers; the five-point productivity
change (7.5) is S19 itself; "improved / no change / worsened" use S6; the number of training sessions (once ... more than three)
is the integer exp_training_n with 4 for "more than three"; the district is a
list of the four settlement districts; sex keeps the source's "prefer not to
say" as the reserved code -98 (refused).

Output: red_from_blocks.xlsx   (validate: xls2xform red_from_blocks.xlsx /tmp/t.xml)
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from ssvlib import CODES, assemble_form, c, load_block, r  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
ORDER = ["01_ssv_adm", "02_ssv_rsp", "15_ssv_hhd", "16_ssv_frm", "11_ssv_eco", "21_ssv_env", "06_ssv_exp",
         "07_ssv_use", "09_ssv_out", "12_ssv_nds", "18_ssv_fsn", "13_ssv_cls"]
STRUCTURAL = {"begin_group", "end_group", "begin_repeat", "end_repeat"}
KEEP = {"adm_enum_id", "adm_mode", "adm_consent_script", "adm_consent", "adm_consent_decline", "adm_end_declined",
        "adm_adm1", "adm_adm2", "adm_adm3", "adm_adm4", "adm_gps",
        "rsp_name", "rsp_sex", "rsp_age", "rsp_phone1", "rsp_marital", "rsp_religion", "rsp_educ_years", "rsp_group_member",
        "hhd_head", "hhd_type", "hhd_size",
        "frm_land", "frm_crops", "frm_livestock_n", "frm_livestock", "lvstk_species", "lvstk_n", "frm_system",
        "frm_seed_system",
        "eco_income_main",
        "env_land_status", "env_land_change_type", "env_land_change_type_oth", "env_forest", "env_forest_why", "env_forest_oth",
        "env_energy", "env_energy_change", "env_drivers", "env_drivers_change", "env_response", "env_response_effect",
        "exp_training", "exp_training_n",
        "use_motivation", "use_motivation_oth", "use_intent",
        "out_change",
        "nds_improve", "nds_improve_oth", "nds_improve_open", "nds_support_adeq",
        "cls_enum_comment"}
NONNEG = (f"{CODES} or . >= 0", "0 or more, or -97 / -98 / -99")
ACRES = (f"{CODES} or (. >= 0 and . <= 500)", "0-500 acres, or -97 / -98 / -99")
UGX = (f"{CODES} or (. >= 0 and . <= 100000000)", "0-100,000,000 UGX, or -97 / -98 / -99")
HOST, REFUGEE = "${rsp_displaced}='host'", "${rsp_displaced}='refugee'"


def oth(name, label="If others, please specify", rel=None):
    return r("text", f"{name}_oth", label, relevant=rel or f"selected(${{{name}}}, 'other')")


def acres(name, label, rel=""):
    return r("decimal", name, label, hint="In acres", relevant=rel, constraint=ACRES[0], cmsg=ACRES[1])


# --- lists ------------------------------------------------------------------
CROPS = [("ofsp", "Orange-fleshed sweet potatoes"), ("iron_beans", "Iron-rich beans"), ("vegetables", "Vegetables"),
         ("coffee", "Coffee (host community members only)"), ("none", "None")]
ENERGY = [("firewood", "Firewood"), ("charcoal", "Charcoal"), ("kerosene", "Kerosene"), ("electricity", "Electricity"),
          ("biogas", "Biogas"), ("briquette", "Briquettes"), ("solar", "Solar"), ("other", "Others (specify)")]
CSA = [("soil_cons", "Soil conservation techniques (e.g. minimal tillage, cover crops)"), ("diversified", "Diversified cropping"),
       ("water_harvest", "Water harvesting and management (rainwater harvesting)"), ("drought_crops", "Use of drought-resistant crops"),
       ("cultural_pdm", "Cultural pest and disease management"), ("weed_mgmt", "Weed management"),
       ("chemical_pdm", "Chemical control of pests and diseases"), ("woodlot", "Woodlot restoration / agroforestry"),
       ("apiary", "Apiary"), ("agroforestry", "Agroforestry (trees in crop / coffee gardens)"), ("other", "Others (specify)")]
ORG_SOURCES = [("onfarm_residue", "On-farm crop residues"), ("onfarm_manure", "On-farm livestock manure"),
               ("offfarm_residue", "Off-farm crop residues"), ("offfarm_manure", "Off-farm livestock manure")]
OCCASIONS = ["when you woke up", "later in the morning", "at mid-day", "during the afternoon", "in the evening",
             "in the evening before going to bed or during the night"]
FOOD_GROUPS = [
    ("grains", "A. Foods made from grains", "Porridge, sorghum, millet, maize, rice, wheat (bread, spaghetti, noodles, scones, cakes, chapati), other grains"),
    ("roots", "B. White roots and tubers and plantains", "White sweet potatoes, Irish potatoes, plantains or green bananas, white yams, cocoyams, cassava"),
    ("pulses", "C. Pulses (beans, peas and lentils)", "Beans, peas (dried or fresh), soya beans, lentils"),
    ("nuts", "D. Nuts and seeds", "Groundnuts, peanuts, pumpkin seeds, other nuts or seeds"),
    ("milk", "E. Milk and milk products", "Milk, cheese, yoghurt; not butter, cream or sour cream"),
    ("organ", "F. Organ meat", "Liver, kidney, heart, other organ meats or blood-based foods, including from wild game"),
    ("meat", "G. Meat and poultry", "Beef, pork, lamb, goat, rabbit, wild game, chicken, duck or other birds"),
    ("fish", "H. Fish and seafood", "Fresh or dried fish, shellfish or seafood, small or large fish"),
    ("eggs", "I. Eggs", "Eggs from chickens or any other bird"),
    ("dglv", "J. Dark green leafy vegetables", "Cassava, pumpkin, bean or Irish potato leaves, amaranthus, spinach, black nightshade, spider plant"),
    ("vita_veg", "K. Vitamin A-rich vegetables, roots and tubers", "Pumpkin, carrots, squash, sweet potatoes yellow or orange inside"),
    ("vita_fruit", "L. Vitamin A-rich fruits", "Ripe mango, ripe papaya, passion fruit"),
    ("oth_veg", "M. Other vegetables", "Tomato, onion, eggplant, okra, cabbage, green beans, green pepper, bamboo shoots"),
    ("oth_fruit", "N. Other fruits", "Avocado, orange, tangerine, lemon, sweet banana, tamarind, unripe mango, berries, guava, jackfruit"),
    ("insects", "O. Insects and other small protein foods", "Insects, larvae / grubs, insect eggs, land snails"),
    ("palm_oil", "P. Palm oil", "Palm oil"),
    ("oils", "Q. Other oils and fats", "Oil, fat or butter added to food or used for cooking, extracted oils, animal fat"),
    ("snacks", "R. Savoury and fried snacks", "Crisps and chips, fried dough or other fried snacks"),
    ("sweets", "S. Sweets", "Chocolates, candies, sweet biscuits and cakes, sweet pastries, ice cream"),
    ("ssb", "T. Sugar-sweetened beverages", "Sweetened juices and juice drinks, soft drinks, chocolate or malt drinks, yoghurt drinks, sweet tea or coffee"),
    ("condiments", "U. Condiments and seasonings", "Chillies, spices, herbs, fish powder, tomato paste, flavour cubes or seeds"),
    ("oth_bev", "V. Other beverages and foods", "Unsweetened tea or coffee, clear broth, alcohol"),
]
FIES = [("worried", "You were worried you would not have enough food to eat?"),
        ("healthy", "You were unable to eat healthy and nutritious food?"),
        ("fewfoods", "You ate only a few kinds of foods?"), ("skipped", "You had to skip a meal?"),
        ("ateless", "You ate less than you thought you should?"), ("ranout", "Your household ran out of food?"),
        ("hungry", "You were hungry but did not eat?"), ("wholeday", "You went without eating for a whole day?")]
MOTHER = "${fsn_mdd_mother}='yes'"
SELECTED_ONE = lambda lst: f"selected-at(${{{lst}}}, position(..) - 1)"  # noqa: E731
LABEL_OF = lambda code, lst: f"jr:choice-name(${{{code}}}, '${{{lst}}}')"  # noqa: E731

# --- extensions -------------------------------------------------------------
EXTENSIONS = {
    "adm_adm2": [
        r("select_one rsp_displaced", "rsp_displaced", "2.2 Current status", required="yes"),
        r("select_one rsp_displaced_camp", "rsp_displaced_camp", "2.2.1 Refugee settlement (for a host: the settlement the community is affiliated to)",
          required="yes", cfilter="adm2=${adm_adm2}"),
        r("select_one rsp_displaced_origin", "rsp_displaced_origin", "2.2.2 Country of origin", relevant=REFUGEE),
        r("text", "rsp_displaced_origin_oth", "Other country (specify)", relevant="${rsp_displaced_origin}='other'"),
        r("integer", "rsp_displaced_years", "2.2.3 Number of years stayed in Uganda", relevant=REFUGEE,
          constraint=f"{CODES} or (. >= 0 and . <= 60)", cmsg="0-60, or -97 / -98 / -99"),
        r("text", "rsp_displaced_id", "2.2.4 Refugee biometric number or ID", relevant=REFUGEE,
          hint="Personal data: collect only if the respondent agrees. It is kept out of the analysis export."),
        r("text", "rsp_displaced_zone", "2.2.5 Zone", relevant=REFUGEE)],
    "adm_adm4": [r("text", "adm_adm5", "2.2.4 Village (host) or 2.2.6 cell / village (refugee)", required="yes")],
    "rsp_religion": [oth("rsp_religion", rel="${rsp_religion}='other'")],
    "hhd_head": [r("select_one hhd_position", "hhd_position", "2.11 Respondent's position in the household", relevant="${hhd_head}='no'")],
    "hhd_size": [r("select_one hhd_cohabit_band", "hhd_cohabit_band", "2.14 Number of people you stay with (eat and sleep under the same roof)")],
    "frm_land": [acres("frm_land_hired", "3.2 Total land area hired"), acres("frm_land_cultivated", "3.3 Total land cultivated"),
                 acres("frm_land_other", "3.4 Total land used for other activities")],
    "frm_crops": [
        r("text", "frm_veg_types", "What vegetables did you cultivate in the last season of 2024?", relevant="selected(${frm_crops}, 'vegetables')"),
        r("begin_repeat", "frm_area_yield", "Area and harvest, last season of 2024 — one per crop",
          rcount="if(selected(${frm_crops}, 'none'), 0, count-selected(${frm_crops}))"),
        r("calculate", "ay_crop", calc=SELECTED_ONE("frm_crops")),
        r("calculate", "ay_crop_label", calc=LABEL_OF("ay_crop", "frm_crops")),
        r("calculate", "ay_season", calc="'s2024b'"),
        r("calculate", "ay_area_unit", calc="'acre'"),
        r("decimal", "ay_area", "How many acres of ${ay_crop_label} did you cultivate in the last season of 2024?",
          hint="In acres", constraint=ACRES[0], cmsg=ACRES[1]),
        r("decimal", "ay_yield_kg", "How much (kg) did you harvest from ${ay_crop_label} in the last season of 2024?", hint="In kg",
          constraint=f"{CODES} or (. >= 0 and . <= 100000)", cmsg="0-100,000 kg, or -97 / -98 / -99"),
        r("end_repeat", "frm_area_yield"),
        r("select_one yes_no", "frm_livestock_any", "3.6 Do you rear animals?")],
    "frm_system": [
        r("select_multiple exp_demo_crops", "exp_demo_crops", "3.10 Are you open to testing or hosting demos for any of the following crops?"),
    ],
    "frm_seed_system": [
        oth("frm_seed_system"),
        r("select_one frm_seasons", "frm_seasons", "3.13 How many seasons are you cultivating?"),
        r("text", "frm_seed_business", "3.9 What local seed businesses exist in your community?", hint="Open-ended")],
    "eco_income_main": [
        oth("eco_income_main", rel="${eco_income_main}='other'"),
        r("text", "eco_nonfarm_activities", "3.7 Mention at most three major non-farm income activities you engage in, if any")],
    "eco": [
        r("begin_repeat", "eco_inc_seasonal", "Seasonal income, 2024", rcount="4"),
        r("calculate", "inc_season", calc="if(position(..) = 1 or position(..) = 3, 's2024a', 's2024b')"),
        r("calculate", "inc_source", calc="if(position(..) <= 2, 'on_farm', 'off_farm')"),
        r("calculate", "inc_label", calc=("if(position(..) = 1, 'on-farm income from January to May 2024', "
                                          "if(position(..) = 2, 'on-farm income from June to December 2024', "
                                          "if(position(..) = 3, 'non-farm income from January to May 2024', "
                                          "'non-farm income from June to December 2024')))")),
        r("decimal", "inc_amount", "What was your ${inc_label} (UGX)?",
          hint="On-farm: including sales from crops and livestock. Non-farm: income from off-farm activities.",
          constraint=UGX[0], cmsg=UGX[1]),
        r("end_repeat", "eco_inc_seasonal")],
    # 4. environmental status: land condition, challenges and their causes (env_drivers is moved here), trees, soil
    "env_land_status": [r("select_one yes_no", "env_land_change_seen", "4.3 Have you noticed any changes in the land condition over the past five (5) years?")],
    "env_drivers": [oth("env_drivers")],
    "env_land_change_type_oth": [
        r("select_multiple env_challenges", "env_challenges", "4.4 What are the main environmental challenges that you face?"),
        oth("env_challenges"),
        r("integer", "env_challenges_months", "4.6 For how long have you been facing these challenges (months)?",
          constraint=f"{CODES} or (. >= 0 and . <= 600)", cmsg="0-600 months, or -97 / -98 / -99"),
        r("select_one yes_no", "env_trees_integrated", "4.7 Do you have trees integrated in your crop gardens or plantations?"),
        r("text", "env_trees_garden_species", "4.7.1 What are the common tree species you integrate in your gardens?",
          hint="List at least 3 key species", relevant="${env_trees_integrated}='yes'"),
        r("select_multiple env_trees_mgmt", "env_trees_mgmt", "4.7.2 What form of management do you do to the trees in your garden?",
          relevant="${env_trees_integrated}='yes'", constraint="not(selected(., 'none') and count-selected(.) > 1)",
          cmsg="'None' cannot be combined"),
        oth("env_trees_mgmt"),
        r("select_multiple env_trees_noint", "env_trees_noint", "4.7.3 What could be the reasons for not integrating trees in your garden?",
          relevant="${env_trees_integrated}='no'"),
        oth("env_trees_noint"),
        # 5.1 soil fertility
        r("select_one s19_3", "env_soil_fertility", "5.1 How would you describe the fertility of the land you are cultivating over the past five years?",
),
        r("select_one yes_no", "env_soil_try_novel",
          "5.1.1 Are you open to trying out novel soil regeneration practices to improve the fertility of your land?",
          relevant="${env_soil_fertility}='2' or ${env_soil_fertility}='3'"),
        r("select_multiple env_soil_amend", "env_soil_amend", "5.1.2 Are you applying any of the following soil amendments / fertilizers in your field?",
          constraint="not(selected(., 'none') and count-selected(.) > 1)", cmsg="'None' cannot be combined"),
        r("text", "env_soil_none_why", "If none, why?", relevant="selected(${env_soil_amend}, 'none')"),
        r("select_multiple env_soil_org_src", "env_soil_org_src", "5.1.3 What are the sources of the organic amendments / fertilizers?",
          relevant="selected(${env_soil_amend}, 'organic')"),
        r("begin_repeat", "env_soil_org", "Organic materials — one per source",
          relevant="selected(${env_soil_amend}, 'organic')", rcount="count-selected(${env_soil_org_src})"),
        r("calculate", "org_src", calc=SELECTED_ONE("env_soil_org_src")),
        r("calculate", "org_src_label", calc=LABEL_OF("org_src", "env_soil_org_src")),
        r("text", "org_mechanism", "What is the quantifying mechanism for ${org_src_label}?",
          hint="For example wheelbarrow, lorry, heap, sacks. N/A if not used."),
        r("text", "org_unit", "What is the unit of measurement for ${org_src_label}?", hint="For example bags, basins, headloads."),
        r("decimal", "org_kg", "What is the estimated weight (kg) of ${org_src_label}?", hint="In kg",
          constraint=f"{CODES} or (. >= 0 and . <= 50000)", cmsg="0-50,000 kg, or -97 / -98 / -99"),
        r("decimal", "org_price", "What is the purchase price for ${org_src} (UGX)?", hint="0 if not bought", constraint=UGX[0], cmsg=UGX[1]),
        r("end_repeat", "env_soil_org"),
        r("text", "env_soil_residues", "5.1.4 If using crop residues, which residues are most frequently used as organic amendments?",
          relevant="selected(${env_soil_org_src}, 'onfarm_residue') or selected(${env_soil_org_src}, 'offfarm_residue')"),
        r("select_one gen_labor_role", "gen_labor_role_amend",
          "5.1.5 Who in the household is responsible for sourcing and applying the organic amendments?",
          relevant="selected(${env_soil_amend}, 'organic')"),
        r("text", "env_soil_org_chall", "5.1.6 What challenges are you experiencing with the use of organic amendments?",
          relevant="selected(${env_soil_amend}, 'organic')"),
        r("text", "env_soil_inorg_txt", "5.1.7 Mention the type, quantity and purchase price of the inorganic fertilizers you use",
          relevant="selected(${env_soil_amend}, 'inorganic')"),
        r("text", "env_soil_inorg_chall", "5.1.8 What challenges are you experiencing with the use of inorganic fertilizers?",
          relevant="selected(${env_soil_amend}, 'inorganic')")],
    "env_forest_oth": [r("select_multiple env_forest_use", "env_forest_use", "5.2.3 How do you use forest resources?"), oth("env_forest_use")],
    "env_energy": [oth("env_energy")] + [
        r("decimal", f"env_energy_cost_{code}", f"What is the weekly average cost for {label.lower().replace(' (specify)', '')} (UGX)?",
          relevant=f"selected(${{env_energy}}, '{code}')", constraint=UGX[0], cmsg=UGX[1]) for code, label in ENERGY],
    "env_energy_change": [
        r("select_one gen_labor_role", "gen_labor_role_fuel",
          "5.3.4 Who is responsible for collecting, gathering and buying the different fuel sources in the household / shelter?"),
        r("select_multiple env_energy_market", "env_energy_market", "5.3.5 Where do you get the main source of energy used in this community?"),
        oth("env_energy_market"),
        # 6. drivers of degradation
        r("text", "env_drivers_human", "6.1 What human activities do you think are contributing to environmental degradation in your community?",
          hint="Open-ended, e.g. charcoal burning, bush burning, over-use of inorganic fertilizers, overgrazing."),
        r("select_one yes_no", "env_drivers_natural", "6.2 Are there any natural factors (e.g. drought, floods) contributing to environmental degradation in your area?"),
        r("text", "env_drivers_natural_txt", "If yes, please specify", relevant="${env_drivers_natural}='yes'")],
    "env_drivers_change": [
        r("select_one s19_3", "env_impact_productivity",
          "6.4 Have you experienced any changes in agricultural productivity due to the human activities stated in 6.1?"),
        r("select_one s6", "env_impact_access", "6.5 How has access to natural resources (e.g. water, firewood) been affected by these activities?"),
        r("select_one s6", "env_impact_health", "6.6 How have these activities affected the health of your family members?"),
        r("select_one s6", "env_impact_education", "6.7 How have these activities affected educational opportunities for children in your community?"),
        r("select_multiple env_impact_infra", "env_impact_infra", "6.8 How have these activities affected your community's infrastructure?"),
        oth("env_impact_infra"),
        r("select_one s6", "env_impact_livelihood", "6.9 How have these activities affected your primary livelihood?"),
        r("select_multiple env_vulnerab", "env_vulnerab",
          "6.9.1 What are the main vulnerabilities faced by your household / shelter due to environmental degradation?",
          relevant="${env_impact_livelihood}='0'"),
        oth("env_vulnerab"),
        r("select_one yes_no", "env_livelihood_changed", "6.10 Have you had to change your livelihood due to environmental degradation?"),
        r("text", "env_livelihood_new", "6.10.1 Please specify the new livelihood", relevant="${env_livelihood_changed}='yes'"),
        r("select_multiple env_coping", "env_coping",
          "6.10.2 What coping mechanisms have you and your community adopted in response to environmental degradation?",
          relevant="${env_livelihood_changed}='no'"),
        oth("env_coping"),
        r("select_multiple env_vulnerable_groups", "env_vulnerable_groups",
          "6.11 Which groups do you think are most vulnerable to environmental degradation in your community?"),
        oth("env_vulnerable_groups")],
    "env_response": [oth("env_response")],
    # 5.2 training on good agronomic practices
    "exp_training": [
        r("integer", "exp_training_months", "5.2.1 When did you receive the training(s)? (months ago)", relevant="${exp_training}='yes'",
          constraint=f"{CODES} or (. >= 0 and . <= 240)", cmsg="0-240 months, or -97 / -98 / -99"),
        r("text", "exp_training_content", "5.2.2 What was the training content about?", relevant="${exp_training}='yes'")],
    "exp_training_n": [
        r("text", "exp_training_provider", "5.2.4 Which entity or organization(s) delivered the training(s)?", relevant="${exp_training}='yes'"),
        r("select_one yes_no", "exp_capacity_any",
          "8.2 Have you participated in any trainings or capacity-building activities related to agriculture or environmental conservation?")],
    "use_motivation_oth": [
        r("select_multiple use_csa_challenges", "use_csa_challenges", "7.3 What challenges have you faced in adopting CSA technologies / practices?",
          relevant="${use_csa_current}='yes'"),
        oth("use_csa_challenges"),
        r("select_one use_csa_ease", "use_csa_ease", "7.4 How do you rate the ease of use of the CSA technologies / practices you have adopted?",
          relevant="${use_csa_current}='yes'")],
    "use_intent": [r("select_one yes_no", "use_csa_recommend",
                     "7.10.1 Would you recommend CSA technologies to other farmers / colleagues in your community?",
                     relevant="${use_intent}='yes'")],
    "out_change": [
        r("select_multiple out_csa_env_changes", "out_csa_env_changes",
          "7.6 What environmental changes have you observed as a result of using CSA technologies / practices?",
          relevant="${use_csa_current}='yes'"),
        oth("out_csa_env_changes"),
        r("select_one yes_no", "out_csa_reverse",
          "7.7 Do you believe CSA technologies / practices have the potential to reverse environmental / resource degradation in your community?"),
        r("text", "out_csa_reverse_txt", "If yes, which CSA practices / technologies contribute to reversing environmental degradation?",
          relevant="${out_csa_reverse}='yes'"),
        r("select_one yes_no", "exp_csa_support", "7.8 Have you received any training or support in implementing CSA technologies?"),
        r("select_multiple exp_csa_provider", "exp_csa_provider", "If yes, who provided the training / support?",
          relevant="${exp_csa_support}='yes'"),
        oth("exp_csa_provider")],
}
# CSA practices and their duration open the USE group
CSA_ROWS = [
    r("select_one yes_no", "use_csa_current",
      "7.1 Are you currently using any CSA technologies or practices to improve your resilience to climate change?",
      hint="CSA technologies include agroforestry, soil conservation, diversified cropping, pest and disease control, among others.",
      required="yes"),
    r("select_multiple use_csa_practices", "use_csa_practices", "7.1.1 If yes, what CSA practices are you using?",
      relevant="${use_csa_current}='yes'"),
    oth("use_csa_practices"),
    r("begin_repeat", "use_csa_duration", "7.1.2 For how long have you been using these CSA technologies / practices?",
      relevant="${use_csa_current}='yes'", rcount="count-selected(${use_csa_practices})"),
    r("calculate", "csa_practice", calc=SELECTED_ONE("use_csa_practices")),
    r("calculate", "csa_practice_label", calc=LABEL_OF("csa_practice", "use_csa_practices")),
    r("select_one s31", "use_duration", "How long have you been using: ${csa_practice_label}?"),
    r("end_repeat", "use_csa_duration"),
]
RESTORATION_ROWS = [
    r("note", "env_trees_intro", "4.1 Sustainable management practices: how many acres do you have under the following?"),
    acres("env_trees_afforest_area", "Under afforestation"),
    r("integer", "env_trees_afforest_n", "4.1.1 How many trees are under afforestation?", constraint=NONNEG[0], cmsg=NONNEG[1]),
    r("text", "env_trees_afforest_species", "4.1.1.1 Tree / shrub species under afforestation", hint="List at least two major types",
      relevant="${env_trees_afforest_n} > 0"),
    r("integer", "env_trees_beehives", "4.1.2 How many beehives do you have?", constraint=NONNEG[0], cmsg=NONNEG[1]),
    r("text", "env_trees_bee_species", "4.1.2.1 Specify the bee species", relevant="${env_trees_beehives} > 0"),
    acres("env_trees_woodlot_area", "4.1.3 Under woodlots"),
    r("text", "env_trees_woodlot_species", "4.1.3.1 Tree / shrub species under woodlots", hint="List at least two major types",
      relevant="${env_trees_woodlot_area} > 0"),
    acres("frm_improved_coffee", "4.1.4 Under improved coffee varieties", rel=HOST),
    r("text", "frm_varieties_coffee", "4.1.4.1 Specify the improved coffee varieties present", relevant="${frm_improved_coffee} > 0"),
    acres("frm_improved_beans", "4.1.5 Under iron-rich beans"),
    r("text", "frm_varieties_beans", "4.1.5.1 Specify the varieties of iron-rich beans", hint="e.g. red in colour, NARO Bean 6",
      relevant="${frm_improved_beans} > 0"),
    acres("frm_improved_ofsp", "4.1.6 Under orange-fleshed sweet potatoes"),
    r("text", "frm_varieties_ofsp", "4.1.6.1 Specify the varieties of orange-fleshed sweet potatoes", relevant="${frm_improved_ofsp} > 0"),
]
MDD_ROWS = (
    [r("select_one yes_no", "fsn_mdd_mother", "Are you a mother with a child under 23 months of age?",
       hint="This section is for the mother of a child under 23 months of age."),
     r("note", "fsn_mdd_intro", ("Now I'd like you to describe everything that you and your child ate or drank yesterday, during the day or "
                                 "night, at home or anywhere else. Probe for all ingredients of mixed dishes, and for biofortified foods "
                                 "(iron-rich beans, orange-fleshed sweet potatoes, vitamin A maize)."), relevant=MOTHER),
     r("begin_repeat", "fsn_mdd_recall", "9.1 Part one: meals and drinks yesterday", relevant=MOTHER, rcount=str(len(OCCASIONS))),
     r("calculate", "mdd_occasion", calc="if(position(..) = 1, 'when you woke up', if(position(..) = 2, 'later in the morning', "
                                         "if(position(..) = 3, 'at mid-day', if(position(..) = 4, 'during the afternoon', "
                                         "if(position(..) = 5, 'in the evening', 'before going to bed or during the night')))))"),
     r("select_one yes_no", "mdd_ate", "Did you have anything to eat or drink ${mdd_occasion}?", required="yes"),
     r("text", "mdd_items_m", "If yes, what? Anything else? (mother)", relevant="${mdd_ate}='yes'"),
     r("text", "mdd_items_c", "If yes, what about your child? List all (child)", relevant="${mdd_ate}='yes'"),
     r("end_repeat", "fsn_mdd_recall"),
     r("note", "fsn_mdd_groups_intro", ("9.2 Part two: mark the food groups of the foods and drinks listed above. If a group has no item "
                                        "marked, check again whether the mother ate food from it yesterday."), relevant=MOTHER)]
    + [row for code, label, hint in FOOD_GROUPS for row in (
        r("select_one yes_no", f"fsn_mdd_m_{code}", f"{label} — mother", hint=hint, relevant=MOTHER),
        r("select_one yes_no", f"fsn_mdd_c_{code}", f"{label} — child", hint=hint, relevant=MOTHER))]
    + [r("note", "fsn_fies_intro", ("9.3 Part three, Food Insecurity Experience Scale. During the last 12 months, was there a time when, "
                                    "because of lack of money or other resources:"))]
    + [r("select_one fsn_fies", f"fsn_fies_{code}", f"9.3.{i} {label}", required="yes") for i, (code, label) in enumerate(FIES, 1)]
)

EXTENSION_CHOICES = (
    [c("rsp_displaced", n, lbl) for n, lbl in [("refugee", "Refugee"), ("host", "Member of the host community")]]
    + [c("rsp_displaced_camp", n, lbl, "", d) for n, lbl, d in [("rwamwanja", "Rwamwanja", "kamwenge"), ("kyangwali", "Kyangwali", "kikuube"),
                                                               ("pagirinya", "Pagirinya", "adjumani"), ("bidibidi", "Bidi Bidi", "yumbe")]]
    + [c("rsp_displaced_origin", n, lbl) for n, lbl in [("ssd", "South Sudan"), ("cod", "DR Congo"), ("bdi", "Burundi"),
                                                       ("rwa", "Rwanda"), ("som", "Somalia"), ("other", "Other (specify)")]]
    + [c("hhd_position", n, lbl) for n, lbl in [("joint_head", "Joint household head"), ("spouse", "Spouse of head"),
                                               ("family_member", "Another family member"), ("non_family", "Other non-family member")]]
    + [c("hhd_cohabit_band", n, lbl) for n, lbl in [("lt3", "Less than 3"), ("3_5", "3 - 5"), ("6_8", "6 - 8"), ("gt8", "More than 8 people")]]
    + [c("exp_demo_crops", n, lbl) for n, lbl in CROPS]
    + [c("frm_seasons", n, lbl) for n, lbl in [("1", "One season"), ("2", "Two seasons")]]
    + [c("env_challenges", n, lbl) for n, lbl in [("erosion", "Soil erosion"), ("deforestation", "Deforestation"),
                                                 ("biodiversity", "Loss of biodiversity"), ("water", "Water scarcity"), ("other", "Others (specify)")]]
    + [c("env_trees_mgmt", n, lbl) for n, lbl in [("canopy_prune", "Canopy pruning"), ("root_prune", "Root pruning"), ("thinning", "Thinning"),
                                                 ("none", "None"), ("other", "Others (specify)")]]
    + [c("env_trees_noint", n, lbl) for n, lbl in [("no_seedlings", "No seedlings"), ("no_land", "I don't own the land"),
                                                  ("slow", "Trees take long to mature, so I am not sure I will use the trees myself"),
                                                  ("environment", "Environment not favourable"), ("other", "Others (specify)")]]
    + [c("env_soil_amend", n, lbl) for n, lbl in [("organic", "Organic"), ("inorganic", "Inorganic"), ("none", "None")]]
    + [c("env_soil_org_src", n, lbl) for n, lbl in ORG_SOURCES]
    + [c("gen_labor_role", n, lbl) for n, lbl in [("head", "Household head"), ("spouse", "Spouse"), ("adult_male", "Adult male"),
                                                 ("adult_female", "Adult female"), ("male_youth", "Male youth"), ("female_youth", "Female youth"),
                                                 ("children", "Children"), ("all", "All household members"), ("other", "Other")]]
    + [c("env_forest_use", n, lbl) for n, lbl in [("fuelwood", "Fuelwood"), ("timber", "Timber"),
                                                 ("non_timber", "Non-timber products, e.g. honey, fruits, mushrooms"), ("other", "Others (specify)")]]
    + [c("env_energy_market", n, lbl) for n, lbl in [("local", "Local market"), ("host", "Nearby host community"),
                                                    ("regional", "Regional market"), ("other", "Others (specify)")]]
    + [c("env_impact_infra", n, lbl) for n, lbl in [("roads", "Damaged roads"), ("water", "Contaminated water sources"),
                                                   ("energy", "Reduced energy supply"), ("other", "Others (specify)")]]
    + [c("env_vulnerab", n, lbl) for n, lbl in [("income", "Loss of income"), ("productivity", "Reduced agricultural productivity"),
                                               ("water", "Decreased access to clean water"), ("health", "Increased health issues"),
                                               ("migration", "Forced migration"), ("food", "Food insecurity"), ("other", "Others (specify)")]]
    + [c("env_coping", n, lbl) for n, lbl in [("diversify", "Diversification of income sources"), ("migration", "Migration"),
                                             ("sustainable", "Sustainable farming practices (afforestation, intercropping, apiary ...)"),
                                             ("other", "Others (specify)")]]
    + [c("env_vulnerable_groups", n, lbl) for n, lbl in [("children", "Children"), ("elderly", "Elderly"), ("women", "Women"),
                                                        ("disabled", "People with disabilities"), ("low_income", "Low-income families"),
                                                        ("other", "Others (specify)")]]
    + [c("use_csa_practices", n, lbl) for n, lbl in CSA]
    + [c("use_csa_challenges", n, lbl) for n, lbl in [("info", "Lack of information / knowledge"), ("cost", "High initial cost"),
                                                     ("inputs", "Lack of access to inputs (seeds, tools)"), ("labour", "Labour intensity"),
                                                     ("support", "Inadequate technical support"), ("benefits", "Uncertain benefits"),
                                                     ("other", "Others (specify)")]]
    + [c("use_csa_ease", n, lbl) for n, lbl in [("5", "Very easy"), ("4", "Easy"), ("3", "Moderate"), ("2", "Difficult"), ("1", "Very difficult")]]
    + [c("out_csa_env_changes", n, lbl) for n, lbl in [("soil", "Improved soil quality"), ("erosion", "Reduced soil erosion"),
                                                      ("water", "Better water retention"), ("biodiversity", "Increased biodiversity"),
                                                      ("pests", "Reduced pest / disease incidence"), ("other", "Others (specify)")]]
    + [c("exp_csa_provider", n, lbl) for n, lbl in [("government", "Government extension services"), ("ngo", "NGOs"),
                                                   ("community", "Local community groups"), ("research", "Agricultural research institutions"),
                                                   ("other", "Others (specify)")]]
    + [c("rsp_group_types", n, lbl) for n, lbl in [("cooperative", "Farmer cooperatives"), ("women", "Women's groups"),
                                                  ("youth", "Youth groups"), ("conservation", "Environmental conservation groups"),
                                                  ("other", "Others (specify)")]]
    + [c("s19_3", n, lbl) for n, lbl in [("4", "Increased"), ("3", "No change / remained the same"), ("2", "Decreased"),
                                       ("-99", "I don't know")]]
    + [c("fsn_fies", n, lbl) for n, lbl in [("1", "Yes"), ("0", "No"), ("98", "Don't know"), ("99", "Refused")]]
    + [c("season", "s2024a", "January - May 2024"), c("season", "s2024b", "June - December 2024")]
    + [c("inc_source", "on_farm", "On-farm income"), c("inc_source", "off_farm", "Off-farm income")]
)
REPLACE_LISTS = {
    "adm1": [("southwest", "Southwestern Uganda"), ("northwest", "Northwestern Uganda")],
    "adm2": [("kamwenge", "Kamwenge", "southwest"), ("kikuube", "Kikuube", "southwest"),
             ("adjumani", "Adjumani", "northwest"), ("yumbe", "Yumbe", "northwest")],
    "sex": [("female", "Female"), ("male", "Male"), ("-98", "Prefer not to say")],
    "rsp_marital": [("married", "Married"), ("single", "Single (bachelor / spinster)"), ("separated", "Separated"),
                    ("widowed", "Widowed"), ("divorced", "Divorced")],
    "rsp_religion": [("muslim", "Muslim"), ("christian", "Christian"), ("pentecostal", "Pentecostal"), ("none", "No religious affiliation"),
                     ("traditional", "Traditional / African"), ("other", "Others (specify)")],
    "hhd_type": [("live_together", "Live together"), ("single_parent", "Single, divorced or widowed"),
                 ("spouse_away", "Spouse works away"), ("other_adult", "Another adult in charge"), ("child_headed", "Child headed")],
    "eco_income_main": [("casual", "Casual jobs"), ("business", "Business"), ("agriculture", "Agriculture"), ("other", "Others (specify)")],
    "frm_crops": CROPS,
    "lvstk_species": [("cattle", "Cows"), ("goats", "Goats"), ("sheep", "Sheep"), ("poultry", "Poultry (chicken, ducks etc.)"),
                      ("beehives", "Apiary beehives"), ("pigs", "Pigs"), ("other", "Others")],
    "frm_system": [("monocrop", "Monocrop"), ("intercrop", "Mixed cropping / intercropping")],
    "frm_seed_system": [("agrovet", "Purchased from an agro-vet shop"), ("own_stock", "Stock from the previous season"),
                        ("neighbour", "From a neighbour / relative"), ("other", "Others (specify)")],
    "s35": [("4", "Very degraded (the land may be barren or unable to support agricultural activities)"),
            ("3", "Degraded (agricultural productivity reduced, noticeable loss of vegetation cover and soil health)"),
            ("2", "Moderately degraded (moderate signs of vegetation loss and soil erosion)"),
            ("1", "Not degraded (agricultural productivity and water resources are stable)")],
    "env_land_change_type": [("fertility", "Decreased soil fertility"), ("erosion", "Soil erosion"), ("deforest", "Deforestation"),
                             ("overused", "Overly used"), ("waste", "Waste disposal"), ("biodiv", "Few plants and animals"),
                             ("improvement", "Improvement"), ("other", "Other (specify)")],
    "env_drivers": [("climate", "Climate change"), ("waste", "Waste disposal"), ("population", "Population growth"),
                    ("agriculture", "Agricultural practices"), ("other", "Others (specify)")],
    "env_forest_why": [("deforestation", "Deforestation"), ("overgrazing", "Overgrazing"), ("climate", "Climate change"),
                       ("other", "Others (specify)")],
    "env_energy": ENERGY,
    "env_response": [("education", "Community education programmes"), ("waste", "Waste management initiatives"),
                     ("reforestation", "Reforestation programmes"), ("policy", "Policy implementation"), ("none", "None"),
                     ("other", "Others (specify)")],
    "use_motivation": [("yield", "Increased crop yield"), ("water", "Better water management"), ("soil", "Soil fertility improvement"),
                       ("training", "Training and support from NGOs / government"), ("peer", "Peer influence"),
                       ("conservation", "Environmental conservation"), ("other", "Others (specify)")],
    "nds_improve": [("training", "More training and education"), ("finance", "Access to financial resources (grants, loans)"),
                    ("inputs", "Better access to inputs (seeds, tools)"), ("technical", "Technical assistance"),
                    ("peer", "Peer support groups"), ("other", "Others (specify)")],
}
RELABEL = {
    "adm_enum_id": "1.2 Name of enumerator / interviewer",
    "adm_consent_script": ("Confidentiality: this survey generates information for the baseline of \"Restoring Degraded Environments for "
                           "Improved Livelihoods in Refugee Settlements and Host Communities in Uganda\". The information will be used "
                           "strictly for planning, monitoring and evaluating the project. No reference will be made to the identity of "
                           "the people interviewed, during or after the survey. The survey takes about 45 minutes. We kindly request "
                           "your consent to proceed."),
    "adm_consent": "Are you willing to participate in this interview?",
    "adm_consent_decline": "If no, give reason(s) for declining",
    "adm_adm1": "2.1.1 Region", "adm_adm2": "2.1.2 District", "adm_adm3": "2.2.2 Subcounty", "adm_adm4": "2.2.3 Parish",
    "adm_gps": "2.3 GPS location",
    "rsp_name": "2.4 Respondent name", "rsp_sex": "2.5 Respondent gender", "rsp_age": "2.6 Respondent age",
    "rsp_phone1": "2.7 Phone number of the respondent / closest person in the household",
    "rsp_marital": "2.8 Respondent marital status", "rsp_religion": "2.9 Respondent religion",
    "rsp_educ_years": "2.10 Highest level of education of the respondent (number of years attended school)",
    "rsp_group_member": "8.1 Are you involved in any community groups or cooperatives related to farming or environmental conservation?",
    "hhd_head": "2.11 Are you the household head?", "hhd_type": "2.12 Household type of the respondent",
    "hhd_size": "2.13 Total number of household members",
    "eco_income_main": "2.15 Main source of income for the household",
    "frm_land": "3.1 Total land owned",
    "frm_crops": "3.5 What types of crops do you cultivate?",
    "frm_livestock_n": "3.6.1 How many kinds of animals do you rear?",
    "frm_livestock": "Animals reared — one per kind", "lvstk_species": "Which animal?", "lvstk_n": "How many do you rear?",
    "frm_system": "3.11 Under what system are you cultivating your crops?",
    "frm_seed_system": "3.12 What is the source of your planting materials?",
    "env_land_status": "4.2 How would you describe the current condition of land in your area?",
    "env_land_change_type": "4.3.1 How would you describe the changes in the land condition over the past 5 years?",
    "env_land_change_type_oth": "If others, please specify",
    "env_drivers": "4.5 What are the primary causes of these challenges in your area?",
    "env_forest": "5.2.1 How has the forest cover or vegetation around your community changed over the past five years?",
    "env_forest_why": "5.2.2 What are the main reasons for these changes?", "env_forest_oth": "If others, please specify",
    "env_energy": "5.3.1 What are the primary sources of energy for your household?",
    "env_energy_change": "5.3.3 How have the fuel consumption patterns changed over the past five years?",
    "env_drivers_change": "6.3 How have the human activities stated in 6.1 affected your household income?",
    "env_response": "6.12 What measures have been taken by local authorities to address environmental degradation in your area?",
    "env_response_effect": "6.12.1 How effective are these strategies?",
    "exp_training": "5.2 Have you received any training(s) on good agronomic practices (GAPs)?",
    "exp_training_n": "5.2.3 How many times did you attend these trainings in the last one year?",
    "use_motivation": "7.2 What motivated you to adopt the CSA technologies?", "use_motivation_oth": "If others, please specify",
    "out_change": "7.5 What changes have you noticed in your farm productivity since you adopted CSA technologies / practices?",
    "nds_improve": "7.9 What additional support or resources do you need to implement CSA technologies effectively?",
    "nds_improve_oth": "If others, please specify",
    "use_intent": "7.10 Do you plan to continue using CSA technologies in the future?",
    "nds_improve_open": ("7.10.1.1 What recommendations do you have for improving the adoption and effectiveness of CSA technologies / "
                         "practices in your community?"),
    "nds_support_adeq": "8.3 Do you feel there is adequate support from local authorities or NGOs in addressing environmental and livelihood issues?",
    "cls_enum_comment": "Enumerator: note any additional observations or comments made by the respondent",
}
REHINT = {
    "adm_enum_id": "If a question is not applicable write NA (not applicable). Please do not leave it blank.",
    "adm_gps": "Wait for the GPS signal to reach an accuracy below 10 metres.",
    "rsp_phone1": ("Ask for a working number. It can be for any person in the house. Do not start with 0 or +256; "
                   "start like 785532537."),
    "rsp_educ_years": "Number of years attended school.",
    "hhd_size": "", "frm_land": "In acres", "frm_crops": "List major crops.",
    "env_land_status": "Choose only one option.",
    "exp_training_n": "Once = 1, twice = 2, thrice = 3, more than three times = 4.",
    "use_intent": "",
}
RELEVANT = {
    "adm_consent_script": "", "adm_consent": "", "adm_gps": "",
    "adm_adm3": HOST, "adm_adm4": HOST,
    "frm_livestock_n": "${frm_livestock_any}='yes'", "frm_livestock": "${frm_livestock_any}='yes'",
    "env_land_change_type": "${env_land_change_seen}='yes'",
    "env_forest_why": "${env_forest}!='' and ${env_forest}!='3'",
    "env_response_effect": "${env_response} != '' and not(selected(${env_response}, 'none'))",
    "exp_training_n": "${exp_training}='yes'",
    "use_motivation": "${use_csa_current}='yes'",
    "out_change": "${use_csa_current}='yes'",
    "nds_improve_open": "${use_csa_recommend}='yes'",
}
GROUP_LABELS = {"adm": "1.0 Survey information and location", "rsp": "2.0 Socio-demographic characteristics",
                "hhd": "2.11 Household", "frm": "3.0 Land, crops and livestock", "eco": "3.0 Income",
                "env": "4.0-6.0 Environmental status, resource degradation and its drivers",
                "exp": "5.2 Training on good agronomic practices", "use": "7.0 Climate-smart agriculture (CSA)",
                "out": "7.5 Perceived impacts of CSA, and support", "nds": "7.9 Support needs and community engagement",
                "fsn": "9.0 Food security and nutrition", "cls": "Closing"}
SETTINGS = {"form_title": "REDAA Baseline Survey 2024 (built from SSV blocks)", "form_id": "red_ssv",
            "version": "2026100501", "default_language": "English (en)", "style": "pages"}


def drop_set():
    """Every block question not kept, and every repeat not kept."""
    rows = [row for stem in ORDER for row in load_block(stem)[0]]
    return ({row[1] for row in rows if row[0] not in STRUCTURAL and row[1] not in KEEP}
            | {row[1] for row in rows if row[0] == "begin_repeat" and row[1] not in KEEP})


def main():
    ext = dict(EXTENSIONS)
    # rows that open a group are keyed on the group's name
    ext["env"], ext["use"], ext["fsn"] = RESTORATION_ROWS, CSA_ROWS, MDD_ROWS
    ext["rsp_group_member"] = [r("select_multiple rsp_group_types", "rsp_group_types", "8.1.1 If yes, what type of groups are you involved in?",
                                 relevant="${rsp_group_member}='yes'"), oth("rsp_group_types")]
    assemble_form(ORDER, os.path.join(HERE, "red_from_blocks.xlsx"), SETTINGS, drop=drop_set(),
                  replace_lists=REPLACE_LISTS, extensions=ext, extension_choices=EXTENSION_CHOICES,
                  relabel=RELABEL, rehint=REHINT, relevant_edits=RELEVANT, group_labels=GROUP_LABELS,
                  set_cols={"adm_mode": {"default": "in_person"}, "adm_enum_id": {"type": "text", "required": "yes"},
                            "adm_adm1": {"required": "yes"}, "adm_adm2": {"choice_filter": "adm1=${adm_adm1}", "required": "yes"},
                            "adm_adm3": {"type": "text", "choice_filter": ""}, "adm_adm4": {"type": "text", "choice_filter": ""},
                            "rsp_phone1": {"constraint": "regex(., '^[1-9][0-9]{8}$')",
                                           "constraint_message::English (en)": "9 digits, without the leading 0 or +256"},
                            "rsp_sex": {"required": "yes"}, "hhd_size": {"required": "yes"},
                            "frm_land": {"constraint": ACRES[0], "constraint_message::English (en)": ACRES[1]},
                            "frm_crops": {"constraint": "not(selected(., 'none') and count-selected(.) > 1)",
                                          "constraint_message::English (en)": "'None' cannot be combined"},
                            "frm_system": {"type": "select_one frm_system"},
                            "frm_livestock_n": {"constraint": ". >= 1 and . <= 7", "constraint_message::English (en)": "1-7 kinds"},
                            "exp_training": {"type": "select_one yes_no"},
                            "exp_training_n": {"constraint": f"{CODES} or (. >= 1 and . <= 4)",
                                               "constraint_message::English (en)": "1-4, or -97 / -98 / -99"},
                            "env_response": {"constraint": "not(selected(., 'none') and count-selected(.) > 1)",
                                             "constraint_message::English (en)": "'None' cannot be combined"},
                            "env_forest": {"type": "select_one s19_3"}, "env_energy_change": {"type": "select_one s19_3"},
                            "env_drivers_change": {"type": "select_one s19_3"}},
                  move={"env_drivers": "env_challenges_oth", "env_drivers_oth": "env_drivers",
                        "use_intent": "use_csa_ease", "use_csa_recommend": "use_intent"})


if __name__ == "__main__":
    main()
