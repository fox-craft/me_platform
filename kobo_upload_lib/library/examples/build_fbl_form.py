#!/usr/bin/env python3
"""Assemble the ICT4BXW Baseline Survey of banana farmers (Rwanda; vocabulary
source code FBL) from the Question Library blocks.

The source (on Ona, in Kinyarwanda, about one hour) is the farmer baseline of
the ICT4BXW project in the eight districts of the farmer-promoter baseline
(FPB). The labels here are English translations; add the Kinyarwanda as
label::Kinyarwanda (rw) columns. Sections:

  * consent with a comprehension check, the 16-or-older eligibility check,
    district, village and household GPS;
  * the respondent and the household head, household composition by sex and
    age band, electricity, transport, credit;
  * the farm: land and tenure, who works it, livestock, main crops, inputs,
    and banana (tenure, number of plots, walking time, area, who owns the
    banana land, types and cultivars, intercrops);
  * non-farm income, the share of income from sales, weekly spending, hunger
    months and household dietary diversity (24-hour recall);
  * BXW: other banana diseases, how often BXW was seen, symptoms and how it
    spreads, how it was and will be controlled, the cost of each control
    method, daily prevention, self-rated ability, barriers, planting material;
  * reporting BXW, the people the farmer discusses BXW with and advises (up to
    five of each, by name and role), extension received, group membership,
    dependence on others for knowledge, information sources;
  * ICT: devices, the phone, SIM and operator, borrowing, airtime, internet,
    spending, network quality at the farm, how often each phone function is
    used, apps, mobile agricultural services, usefulness, how ICT could help,
    barriers, preferred channels, willingness to pay, an 11-item benefit
    battery, recontact and the enumerator's ratings.

How the source maps onto the vocabulary:

  * household composition by sex and age band is the hhd_comp design in ten
    counts (hhd_f_u4 ... hhd_m_61p); hhd_size, hhd_n_f and hhd_n_m are
    calculated from them; the head's sex, age, marital status and the
    respondent's relation to the head are hhd_head companions, the last as
    Tracer II's hhd_position;
  * the graded "BXW in your fields in the last 12 months" is kno_incidence,
    with kno_incidence_n the number of times in 2 years;
  * the cost of controlling BXW is one repeat with a fixed instance per
    method (fbl_control_cost: single diseased stem removal, uprooting a whole
    field, uprooting diseased mats), the per-practice pattern of SNS;
  * the reporting questions are per_report_willing with suffixes (_nbr, _other)
    and per_report_norm; dependence on others is per_autonomy with suffixes;
    the benefit battery is the [DESIGN REQUIRED] per_benefit_* as one S3
    question per statement;
  * the people discussed with are the NET name generator (net_gen_n,
    net_alters with alter_name and alter_role, at most five); the people
    advised are use_supported_n with a second roster (use_advised), as in EF0
    and FPB;
  * the dietary-diversity items are Tracer II's fsn_hdds_* and fsn_hdds_score;
  * how often each phone function is used is one S21 question per function
    (fbl_freq_*); other questions with no vocabulary variable are fbl_ study
    extensions.

Recodes against the source: the 999 "don't know" code is -99 and "advised
nobody" is 0; the household devices asked with the assets are folded into
tec_hh_devices; banana land ownership (several owners possible in the source)
is the main owner, gen_land_owner; "have you had BXW problems" and the graded
12-month question are kept as fbl_bxw_ever and kno_incidence.

Output: fbl_from_blocks.xlsx   (validate: xls2xform fbl_from_blocks.xlsx /tmp/t.xml)
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ssvlib import CODES, assemble_form, c, r  # noqa: E402
from build_fpb_form import (ALTER_ROLE, BRANDS, CHANNELS, CROPS, DEBRIEF_EASE, DEBRIEF_TRUST, DEVICES,  # noqa: E402
                            DISTRICTS, EDUC, ENUMERATORS, ICT_USECASE, LANGS, OPERATORS, PROVINCES, SERVICE_BARRIERS,
                            SYMPTOMS, drop_set, village_choices)

HERE = os.path.dirname(os.path.abspath(__file__))
ORDER = ["01_ssv_adm", "02_ssv_rsp", "15_ssv_hhd", "11_ssv_eco", "16_ssv_frm", "22_ssv_gen", "18_ssv_fsn", "05_ssv_kno",
         "09_ssv_out", "08_ssv_per", "20_ssv_net", "06_ssv_exp", "04_ssv_tec", "07_ssv_use", "12_ssv_nds", "13_ssv_cls"]
NONNEG = (f"{CODES} or . >= 0", "0 or more, or -97 / -98 / -99")
COUNT = (". >= 0 and . <= 20", "0-20")
KEEP = {
    "adm_enum_id", "adm_enum_id_oth", "adm_mode", "adm_consent_script", "adm_consent", "adm_consent_undstd",
    "adm_consent_reexplain", "adm_consent_decline", "adm_end_declined", "adm_eligible", "adm_eligible_end",
    "adm_adm1", "adm_adm2", "adm_adm3", "adm_gps",
    "rsp_name", "rsp_sex", "rsp_age", "rsp_lang", "rsp_group_member", "rsp_group_type", "rsp_recontact",
    "rsp_recontact_sms", "rsp_recontact_number",
    "hhd_head", "hhd_size", "hhd_migrant",
    "eco_assets", "eco_credit", "eco_credit_type", "eco_income_nonfarm", "eco_income_sources", "eco_income_sources_oth",
    "eco_share_ag_12m", "eco_expenditure_1w",
    "frm_land", "frm_land_unit", "frm_labor_src", "frm_livestock_n", "frm_livestock", "lvstk_species", "lvstk_n",
    "frm_crops", "frm_inputs", "frm_varieties", "frm_varieties_oth", "frm_seed_system",
    "gen_land_owner", "fsn_hunger_months",
    "kno_incidence", "kno_incidence_n", "kno_symptoms", "kno_symptoms_oth", "kno_info_source", "kno_info_source_oth",
    "out_practice_control", "out_practice_control_oth", "out_practice_prevent", "out_practice_prevent_oth",
    "per_report_willing", "per_report_norm", "per_autonomy", "per_useful_ext", "per_wtp", "per_wtp_amount",
    "net_gen_n", "net_alters", "alter_name", "alter_role",
    "exp_training", "exp_training_n",
    "tec_hh_devices", "tec_dev_used_ever", "tec_dev_used_30d", "tec_phone_own", "tec_phone_type", "tec_airtime_1w",
    "tec_net_voice", "tec_net_data_use", "tec_net_data_quality", "tec_electricity", "tec_electricity_rating",
    "tec_phone_brand", "tec_hh_phone_n", "tec_borrow_source", "tec_borrow_source_oth", "tec_spend_month",
    "use_supported_n", "use_services_30d", "use_barrier_service", "use_barrier_service_oth",
    "nds_ict_usecase",
}

BANDS = [("u4", "aged 3 or under", "born in 2015 or later"), ("4_15", "aged 4 to 15", "born 2003 to 2014"),
         ("16_30", "aged 16 to 30", "born 1988 to 2004"), ("31_60", "aged 31 to 60", "born 1958 to 1987"),
         ("61p", "over 60", "born before 1958")]
SEXES = [("f", "girls or women"), ("m", "boys or men")]
COMP = [f"hhd_{s}_{b}" for b, _, _ in BANDS for s, _ in SEXES]
HDD_ITEMS = [("cereals", "ugali, maize flour, banana, porridge, bread, pasta, rice, maize, sorghum, millet, wheat or dessert banana"),
             ("tubers", "Irish potatoes, taro, cassava or sweet potatoes"), ("vegetables", "vegetables"), ("fruits", "fruits"),
             ("meat", "meat (beef, pork, mutton, goat, rabbit, game, chicken, duck or other birds, liver, kidney, heart or other organs)"),
             ("eggs", "eggs"), ("fish", "fish, sardines (indagara) or isambaza"), ("legumes", "beans, peas or groundnuts"),
             ("milk", "cheese, yoghurt, milk or other milk products"), ("oils", "food cooked with oil, butter or animal fat"),
             ("sugar", "sugar or honey"), ("condiments", "anything else, such as biscuits, coffee or tea")]
METHODS = [("sdsr", "single diseased stem removal (uprooting one diseased plant)"),
           ("field", "uprooting the whole banana field"), ("mat", "uprooting the diseased mats")]
PHONE_FUNCS = [("call", "Making calls"), ("receive", "Receiving calls"), ("missed", "Seeing missed calls"),
               ("sms_send", "Sending text messages"), ("sms_read", "Receiving text messages"), ("internet", "Using the internet"),
               ("im", "Sending messages over the internet"), ("facebook", "Using Facebook"), ("twitter", "Using Twitter"),
               ("momo_in", "Receiving money by mobile money"), ("momo_out", "Sending money by mobile money"),
               ("social", "Sharing messages, calls or photos with apps such as Skype, WhatsApp or Telegram"),
               ("radio", "Listening to the radio or music"), ("photo", "Taking photos"), ("games", "Playing games")]
BENEFITS = [("labour", "It makes it easier for me to find workers for my farm every day"), ("time", "It saves me time"),
            ("money", "It helps me not to lose money"), ("efficient", "It helps me do my farm work well"),
            ("learning", "It makes learning modern farming easy and makes me more knowledgeable"),
            ("info_fast", "It speeds up getting the latest agricultural information"),
            ("social", "It has improved my relations with others"), ("extension", "It has brought extension closer to me"),
            ("hazards", "It is easier to learn about hazards such as drought, pests and diseases"),
            ("sharing", "It is easier to share knowledge and information with other farmers"),
            ("autonomy", "I feel more independent in what I do as a farmer")]


def by_position(values):
    expr = f"'{values[-1]}'"
    for i in range(len(values) - 2, -1, -1):
        expr = f"if(position(..) = {i + 1}, '{values[i]}', {expr})"
    return expr


def num(type_, name, label, cons=NONNEG, **kw):
    return r(type_, name, label, constraint=cons[0], cmsg=cons[1], **kw)


USED, HIRED = "${cc_used}='yes'", "${cc_hired}='yes'"
CONTROL_COST = [
    r("begin_repeat", "fbl_control_cost", "Cost of controlling BXW, per method", rcount=str(len(METHODS))),
    r("calculate", "cc_method", calc=by_position([m for m, _ in METHODS])),
    r("calculate", "cc_label", calc=by_position([lbl for _, lbl in METHODS])),
    r("note", "cc_note", "**Control by ${cc_label}**"),
    r("select_one yes_no", "cc_used", "Have you ever controlled BXW in your banana by ${cc_label}?", required="yes"),
    num("integer", "cc_times_6y", "How many times in the past 6 years did you have to do this?", relevant=USED,
        hint="Enter -99 if the respondent does not know."),
    num("integer", "cc_plots", "The last time, how many of your banana plots had BXW?", relevant=USED,
        hint="Enter -99 if the respondent does not know."),
    num("integer", "cc_stems", "The last time, how many plants or mats did you uproot?", relevant=USED,
        hint="Enter -99 if the respondent does not know."),
    num("integer", "cc_hh_people", "How many household members took part in uprooting?", relevant=USED,
        hint="Enter 0 if no household members took part."),
    num("integer", "cc_hh_days", "For how many days did they work on it?", relevant=f"{USED} and ${{cc_hh_people}} > 0"),
    r("select_one yes_no", "cc_hired", "Did you hire paid workers to uproot the diseased plants?", relevant=USED),
    num("integer", "cc_hired_n", "How many workers did you hire?", relevant=f"{USED} and {HIRED}"),
    num("integer", "cc_hired_days", "How many days did they work in total?", relevant=f"{USED} and {HIRED}"),
    num("integer", "cc_wage", "How much did you pay each worker per day (RWF)?", relevant=f"{USED} and {HIRED}"),
    num("integer", "cc_months_harvest", "How many months after uprooting did you harvest a bunch again from the same mat or field?",
        relevant=USED),
    r("select_one yes_no", "cc_replaced", "After uprooting the whole field, did you replace the banana with another crop?",
      relevant=f"{USED} and ${{cc_method}}='field'"),
    r("text", "cc_replaced_crop", "Which crop?", relevant="${cc_replaced}='yes'"),
    r("end_repeat", "fbl_control_cost"),
]
ADVISED = [
    r("begin_repeat", "use_advised", "The people you advised on BXW most often (up to five)",
      rcount="if(${use_supported_n} > 5, 5, ${use_supported_n})", relevant="${use_supported_n} > 0"),
    r("text", "alter_name_adv", "Name of a person you advised about BXW in the last 3 months",
      hint="First name and family name; if unknown, a description, e.g. the cell executive secretary in Gatsibo."),
    r("select_one alter_role", "alter_role_adv", "Which kind of person is this?"),
    r("text", "alter_role_adv_oth", "Other (specify)", relevant="${alter_role_adv}='other'"),
    r("end_repeat", "use_advised"),
]

EXTENSIONS = {
    "rsp_age": [r("select_one educ_level", "fbl_educ_level", "What level of schooling has the respondent completed?")],
    "rsp_lang": [r("text", "rsp_lang_oth", "Other language (specify)", relevant="selected(${rsp_lang}, 'other')")],
    "rsp_group_type": [r("text", "rsp_group_type_oth", "Other group (specify)", relevant="${rsp_group_type}='other'")],
    "hhd_head": [
        r("select_one hhd_position", "hhd_position", "What is the respondent's relation to the household head?",
          relevant="${hhd_head}='no'"),
        r("select_one sex", "hhd_head_sex", "Is the household head male or female?", relevant="${hhd_head}='no'"),
        num("integer", "hhd_head_age", "How old is the household head?", cons=(f"{CODES} or (. >= 16 and . <= 110)", "16-110"),
            relevant="${hhd_head}='no'"),
        r("select_one hhd_head_marital", "hhd_head_marital", "Is the household head married or single?"),
        r("select_one educ_level", "hhd_max_educ", "What is the highest level of schooling of anyone in the household?")],
    "hhd_size": ([r("note", "hhd_comp_intro", "Now I will ask how many people live in this household and their ages: people "
                    "who sleep and eat here for more than six months of the year, family and relatives included.")]
                 + [num("integer", f"hhd_{s}_{b}", f"How many {sl} {bl} live in this household?", cons=COUNT, hint=bh)
                    for b, bl, bh in BANDS for s, sl in SEXES]
                 + [r("calculate", "hhd_n_f", calc=" + ".join(f"${{hhd_f_{b}}}" for b, _, _ in BANDS)),
                    r("calculate", "hhd_n_m", calc=" + ".join(f"${{hhd_m_{b}}}" for b, _, _ in BANDS))]),
    "eco_credit_type": [
        r("select_one eco_credit_noreason", "eco_credit_noreason", "What is the main reason your household did not borrow?",
          relevant="${eco_credit}='no'")],
    "frm_land_unit": [
        r("select_multiple fbl_land_tenure", "fbl_land_tenure", "Does your household farm its own land, rented land, or communal land?")],
    "frm_inputs": [
        r("note", "fbl_banana_intro", "Now some questions about your banana. Include all types of banana."),
        r("select_multiple fbl_land_tenure", "fbl_banana_tenure", "Does your household grow banana on its own land, rented land, or communal land?"),
        num("integer", "fbl_banana_plots", "How many plots does your household grow banana on?",
            hint="Whole number; include pure stands and intercrops."),
        num("integer", "fbl_banana_walk_near", "How long does it take to walk to your nearest banana plot (minutes)?"),
        num("integer", "fbl_banana_walk_far", "How long does it take to walk to your farthest banana plot (minutes)?",
            hint="Enter -97 if it is too far to walk."),
        num("decimal", "frm_land_banana", "How much land does your household have under banana?", hint="In the land unit chosen above.",
            cons=(f"{CODES} or (. >= 0 and . <= ${{frm_land}})", "cannot exceed the land cultivated")),
        r("select_multiple fbl_banana_types", "fbl_banana_types", "Which types of banana are grown on your land?")],
    "frm_varieties_oth": [
        r("select_multiple fbl_intercrops", "fbl_intercrops", "Which crops did you intercrop with banana in the last 12 months?"),
        r("text", "fbl_intercrops_oth", "Other (specify)", relevant="selected(${fbl_intercrops}, 'other')"),
        r("select_one yes_no", "fbl_seed_exchange", "In the past 24 months, have you received or given banana planting material?")],
    "fsn_hunger_months": (
        [r("note", "fsn_hdds_intro", "Now I will ask about the foods that you or anyone else in this household ate yesterday, "
           "during the day and at night. Answer yes if anyone ate any food in the group.")]
        + [r("select_one yes_no", f"fsn_hdds_{code}", f"Yesterday, did anyone eat {label}?") for code, label in HDD_ITEMS]
        + [r("calculate", "fsn_hdds_score", calc=" + ".join(f"if(${{fsn_hdds_{code}}}='yes', 1, 0)" for code, _ in HDD_ITEMS))]),
    "kno": [
        r("select_one yes_no", "fbl_bxw_ever", "Have you had BXW problems in your banana?"),
        r("select_multiple fbl_diseases", "fbl_diseases", "Have you ever had any of these diseases or pests in your banana?"),
        r("text", "fbl_diseases_oth", "Other (specify)", relevant="selected(${fbl_diseases}, 'other')")],
    "kno_incidence_n": [
        num("integer", "fbl_bxw_6y_n", "In total, how many times did you see BXW in one or more of your banana plots in the past 6 years?",
            hint="Enter -99 if the respondent does not know."),
        r("select_one yes_no", "fbl_nbr_bxw_24m", "As far as you remember, have any of your neighbours had BXW in their banana in the past 24 months?")],
    "kno_symptoms_oth": [
        r("select_multiple fbl_bxw_spread", "fbl_bxw_spread", "Can you tell me what causes BXW to spread?"),
        r("text", "fbl_bxw_spread_oth", "Other (specify)", relevant="selected(${fbl_bxw_spread}, 'other')")],
    "out": [
        r("select_multiple fbl_control", "fbl_control_plan", "How do you plan to control the BXW in your banana now?",
          relevant="${kno_incidence}='one_now' or ${kno_incidence}='several_now'"),
        r("text", "fbl_control_plan_oth", "Other (specify)", relevant="selected(${fbl_control_plan}, 'other')")],
    "out_practice_control_oth": (
        [r("select_multiple fbl_control_known", "fbl_control_known", "Which methods of controlling BXW do you know?"),
         r("text", "fbl_control_known_oth", "Other (specify)", relevant="selected(${fbl_control_known}, 'other')")]
        + CONTROL_COST
        + [r("select_one fbl_ability", "fbl_ability_control", "On a scale of 1 to 5, how would you rate your ability to control "
             "BXW in your household?")]),
    "out_practice_prevent_oth": [
        r("select_multiple out_practice_prevent", "fbl_prevent_known", "Which other measures to prevent BXW do you know?"),
        r("text", "fbl_prevent_known_oth", "Other (specify)", relevant="selected(${fbl_prevent_known}, 'other')"),
        r("select_one fbl_ability", "fbl_ability_prevent", "On a scale of 1 to 5, how would you rate your ability to prevent "
          "BXW in your household?"),
        r("select_multiple fbl_barriers", "fbl_barriers", "What are the 3 main barriers you face in controlling and preventing "
          "BXW in your banana?", constraint="count-selected(.) <= 3", cmsg="Select at most 3"),
        r("text", "fbl_barriers_oth", "Other (specify)", relevant="selected(${fbl_barriers}, 'other')")],
    "per_report_willing": [
        r("select_one s29", "per_report_willing_nbr", "Would you quickly tell your neighbours if you saw BXW in their banana?"),
        r("select_one s29", "per_report_willing_other", "Would you quickly tell the ministry or district authorities if you saw "
          "BXW in another farmer's banana?")],
    "per_autonomy": [
        r("select_one s33", "per_autonomy_control", "On a scale of 1 to 5, how much do you depend on others for knowledge and "
          "information on controlling BXW?"),
        r("select_one s33", "per_autonomy_prevent", "On a scale of 1 to 5, how much do you depend on others for knowledge and "
          "information on preventing BXW?")],
    "per_wtp_amount": [r("note", "per_benefit_intro", "How much do you agree with these statements about using a phone in your life?")]
    + [r("select_one s3", f"per_benefit_{code}", label) for code, label in BENEFITS],
    "alter_role": [r("text", "alter_role_oth", "Other (specify)", relevant="${alter_role}='other'")],
    "exp_training_n": [
        r("select_one exp_training", "fbl_ext_info", "In the past 2 years, have you received extension information on banana "
          "farming from the government or private sector? Who gave it to you?")],
    "tec_phone_type": [
        r("select_one yes_no", "fbl_hh_other_phone", "Does anyone else in your household have a mobile phone?"),
        r("select_one yes_no", "fbl_phone_used_3m", "Have you used a mobile phone in the past 3 months?",
          relevant="${tec_phone_own}='no'")],
    "tec_phone_brand": [
        r("text", "tec_phone_brand_oth", "Other brand (specify)", relevant="selected(${tec_phone_brand}, 'other')"),
        r("select_one yes_no", "tec_sim_own", "Do you have a SIM card?"),
        r("select_multiple tec_operator", "tec_operator", "Which network operator is your SIM card (or your household's) from?",
          relevant="${tec_sim_own}='yes'"),
        r("text", "tec_operator_oth", "Other operator (specify)", relevant="selected(${tec_operator}, 'other')")],
    "tec_borrow_source_oth": [
        r("select_multiple fbl_borrow_relative", "fbl_borrow_relative", "Which friend or household member lent it to you?",
          relevant="${tec_borrow_source}='household' or ${tec_borrow_source}='relative'")],
    "tec_spend_month": ([r("note", "fbl_freq_intro", "How often do you use your phone for each of the following?")]
                        + [r("select_one s21", f"fbl_freq_{code}", label, relevant="${tec_phone_own}='yes' or ${fbl_phone_used_3m}='yes'")
                           for code, label in PHONE_FUNCS]
                        + [r("select_multiple fbl_apps_used", "fbl_apps_used", "Do you use any agricultural or other apps on your "
                             "phone, or one you borrow?", relevant="${tec_phone_own}='yes' or ${fbl_phone_used_3m}='yes'")]),
    "use_supported_n": ADVISED,
    "nds_ict_usecase": [
        r("text", "nds_ict_usecase_oth", "Other (specify)", relevant="selected(${nds_ict_usecase}, 'other')"),
        r("select_multiple fbl_pref_channel", "fbl_pref_channel", "Which communication channel would you prefer for exchanging "
          "ideas and knowledge on banana diseases in your village?"),
        r("text", "fbl_pref_channel_oth", "Other (specify)", relevant="selected(${fbl_pref_channel}, 'other')")],
    "cls": [
        r("note", "cls_debrief_intro", "Before closing: what do you think of the quality of the information this person gave? "
          "Answer these 2 questions yourself, without asking the respondent."),
        r("select_one cls_debrief_ease", "cls_debrief_ease", "How easy was it to complete the survey with this person?"),
        r("select_one cls_debrief_trust", "cls_debrief_trust", "How much do you trust the answers given?")],
}

CONTROL = [("all_mats", "Uproot all the mats"), ("whole_field", "Uproot the whole banana field"),
           ("sdsr", "Uproot only the diseased stem"), ("none", "Nothing"), ("other", "Other (specify)")]
PREVENT = [("debud", "Remove the male bud once the last hand has formed"), ("disinfect", "Clean tools (machetes, knives)"),
           ("uproot_sick", "Uproot diseased plants"), ("visit", "Visit the banana field often"),
           ("healthy_mat", "Select or buy healthy planting material"), ("burn_bury", "Burn and bury diseased plants"),
           ("no_grazing", "Keep animals from grazing in the banana"), ("no_sharing", "Do not share tools with other banana farmers"),
           ("no_leaf_cut", "Avoid cutting the leaves"), ("none", "I do nothing"), ("other", "Other (specify)")]
REPLACE_LISTS = {
    "enumerators": ENUMERATORS, "adm1": PROVINCES, "adm2": DISTRICTS, "adm3": village_choices(),
    "rsp_lang": LANGS, "alter_role": ALTER_ROLE,
    "rsp_group_type": [("ffs", "Farmer field school"), ("twigire", "Twigire Muhinzi group"), ("women", "Women farmers' group"),
                       ("banana_coop", "Banana cooperative or farmer group"), ("other", "Other (specify)")],
    "hhd_migrant": [("no", "No"), ("husband", "Yes, the husband works away"), ("wife", "Yes, the wife works away"),
                    ("both", "Yes, both work away")],
    "eco_assets": [("none", "No, none"), ("bicycle", "Yes, a bicycle"), ("motorbike", "Yes, a motorbike"),
                   ("wheelbarrow", "Yes, a wheelbarrow or similar"), ("car", "Yes, a car")],
    "eco_credit_type": [("bank", "A formal lender such as a bank or other financial institution"),
                        ("moneylender", "An informal moneylender"), ("sacco", "A savings group or SACCO"), ("ngo", "An NGO"),
                        ("family", "Friends or relatives"), ("other", "Elsewhere")],
    "eco_income_sources": [("farm_labour", "Working on other people's farms"), ("nonfarm_work", "Non-farm wage work"),
                           ("local_biz", "Work in a local business"), ("own_business", "Own business"),
                           ("remittances", "Remittances"), ("government", "Government or public job"),
                           ("rent_land", "Renting out land"), ("rent_assets", "Renting out equipment or animals"),
                           ("other", "Other (specify)")],
    "frm_land_unit": [("are", "Are (10 m x 10 m)"), ("sqm", "Square metres"), ("acre", "Acres"), ("ha", "Hectares (100 m x 100 m)")],
    "frm_labor_src": [("head", "Male or female household head"), ("spouse_m", "Male spouse"), ("spouse_f", "Female spouse"),
                      ("exchange", "Exchange labour with family, friends and neighbours"), ("hired", "Hired workers")],
    "lvstk_species": [("cattle", "Cattle"), ("goats", "Goats"), ("sheep", "Sheep"), ("pigs", "Pigs"), ("rabbits", "Rabbits"),
                      ("chickens", "Chickens"), ("bees", "Beehives"), ("fish", "Fish"), ("guinea_pigs", "Guinea pigs"),
                      ("other", "Other")],
    "frm_crops": CROPS,
    "frm_inputs": [("npk", "NPK fertilizer"), ("urea", "Urea"), ("dap", "DAP"), ("lime", "Lime"), ("manure", "Animal manure"),
                   ("compost", "Compost"), ("pesticides", "Pesticides, herbicides or fungicides"), ("improved_seed", "Improved seed"),
                   ("none", "No, no inputs used")],
    "frm_varieties": [("intuntu", "Intuntu (beer)"), ("isha", "Isha (beer)"), ("intokatoke", "Intokatoke (beer)"),
                      ("ingame", "Ingame / Indaya (beer)"), ("ingaju", "Ingaju (cooking)"), ("injagi", "Injagi (cooking)"),
                      ("mpologoma", "Mpologoma (cooking)"), ("intutsi", "Intutsi (cooking)"), ("nkazikamwa", "Nkazikamwa (cooking)"),
                      ("icyerwa", "Icyerwa (cooking)"), ("gros_michel", "Gros Michel (dessert)"),
                      ("kamaramasenge", "Kamaramasenge (dessert)"), ("poyo", "Poyo (dessert)"),
                      ("ikinyangurube", "Ikinyangurube (dessert)"), ("fhia17", "FHIA-17"), ("fhia25", "FHIA-25"),
                      ("other", "Other cultivars (specify)")],
    "frm_seed_system": [("bought_farmers", "Bought from other farmers"), ("bought_coop", "Bought from a multiplier cooperative or entrepreneur"),
                        ("bought_ngo", "Bought from an NGO"), ("free_farmers", "Received free from other farmers"),
                        ("free_ngo", "Received free from an NGO"), ("government", "Received from the government"),
                        ("sold", "Sold to other farmers"), ("gave", "Gave free to other farmers"),
                        ("multiplier", "I am a banana planting-material multiplier")],
    "gen_land_owner": [("head_m", "Male household head or adult man"), ("adult_m", "Older man"), ("adult_f", "Older woman"),
                       ("young_m", "Young man (16-30)"), ("young_f", "Young woman (16-30)"), ("boy", "Boy (under 16)"),
                       ("girl", "Girl (under 16)")],
    "fsn_hunger_months": [(m.lower()[:3], m) for m in ["January", "February", "March", "April", "May", "June", "July",
                                                        "August", "September", "October", "November", "December"]]
    + [("none", "None")],
    "kno_incidence": [("one_now", "Yes, BXW is in one of my banana plots now"), ("several_now", "Yes, 2 or more of my banana plots have BXW now"),
                      ("one_past", "Yes, one plot had BXW but is healthy now"), ("several_past", "Yes, 2 or more plots had BXW but are healthy now"),
                      ("none_24m", "No, my fields have had no BXW in the past 24 months"), ("dont_know", "Don't know")],
    "kno_symptoms": SYMPTOMS,
    "kno_info_source": [("promoter", "Farmer promoter"), ("ffs", "Farmer field school"), ("twigire", "Twigire Muhinzi group"),
                        ("women", "Women's group"), ("coop", "Cooperative or farmer group"), ("farmer", "Fellow farmer"),
                        ("family", "Family"), ("research", "Research institute"), ("agro_dealer", "Agro-input dealer"),
                        ("buyer", "Buyer"), ("middleman", "Middleman"), ("church", "Church"), ("ngo", "NGO"), ("radio", "Radio"),
                        ("newspaper", "Newspaper"), ("print", "Printed material (poster, booklet)"), ("tv", "Television"),
                        ("internet", "Internet"), ("ag_app", "Agricultural ICT"), ("social", "Social media"), ("other", "Other (specify)")],
    "out_practice_control": [c for c in CONTROL],
    "out_practice_prevent": PREVENT,
    "exp_training": [("agro", "District agronomist, SEDO or sector agronomist"), ("ngo", "An NGO"),
                     ("ffs", "Farmer field school facilitator"), ("lead_farmer", "A farmers' representative (lead farmer)"),
                     ("agro_dealer", "Agro-input dealer"), ("none", "No training in the past two years")],
    "tec_hh_devices": DEVICES, "tec_dev_used_ever": DEVICES, "tec_dev_used_30d": DEVICES,
    "tec_phone_type": [("smartphone", "Smartphone (touch screen)"), ("basic", "Basic or feature phone")],
    "tec_electricity": [("grid", "Yes, from the national grid"), ("solar", "Yes, solar"), ("generator", "Yes, a generator"),
                        ("none", "No")],
    "tec_phone_brand": BRANDS,
    "tec_borrow_source": [("household", "A phone or SIM we all use in the household"), ("friend", "A friend's phone or SIM"),
                          ("relative", "A relative's phone or SIM"), ("public", "A phone shared by people in this area"),
                          ("work", "My work phone or SIM"), ("agro_dealer", "An agro-input dealer's phone or SIM"),
                          ("other", "Other (specify)")],
    "use_services_30d": [("weather", "Weather information"), ("prices", "Market prices"), ("agronomy", "Information on farming practices"),
                         ("trade", "Buying and selling produce or inputs"), ("activity_info", "Sharing or receiving notices on specific farm activities"),
                         ("pest_alerts", "Sharing or receiving urgent alerts on pest and disease outbreaks"),
                         ("other", "Other information"), ("none", "None")],
    "use_barrier_service": SERVICE_BARRIERS,
    "nds_ict_usecase": ICT_USECASE,
}
EXTENSION_CHOICES = (
    [c("educ_level", n, lbl) for n, lbl in EDUC]
    + [c("tec_operator", n, lbl) for n, lbl in OPERATORS]
    + [c("fbl_pref_channel", n, lbl) for n, lbl in CHANNELS]
    + [c("cls_debrief_ease", n, lbl) for n, lbl in DEBRIEF_EASE]
    + [c("cls_debrief_trust", n, lbl) for n, lbl in DEBRIEF_TRUST]
    + [c("sex", "female", "Female"), c("sex", "male", "Male")]
    + [c("hhd_position", n, lbl) for n, lbl in [("spouse", "Spouse of the head"), ("child", "Child of the head"),
                                                ("parent", "Parent of the head"), ("relative", "Another relative"),
                                                ("non_family", "Not related"), ("no_answer", "No answer")]]
    + [c("hhd_head_marital", n, lbl) for n, lbl in [("single", "Single"), ("married", "Married"), ("widowed", "Widowed"),
                                                    ("divorced", "Divorced"), ("separated", "Separated")]]
    + [c("eco_credit_noreason", n, lbl) for n, lbl in [
        ("no_need", "Never needed to borrow"), ("unwilling", "Do not want to borrow or do not believe in borrowing"),
        ("repay_fear", "Worried about not being able to repay"), ("interest", "The interest rate is too high"),
        ("where", "Do not know where to borrow"), ("how", "Do not know how to apply"), ("collateral", "No security or collateral"),
        ("ineligible", "Do not meet the lenders' requirements"), ("not_allowed", "Spouse, family or others do not allow it"),
        ("refused", "Applied but was refused")]]
    + [c("fbl_land_tenure", n, lbl) for n, lbl in [("own", "The household has its own land"), ("rent_in", "Rents land to farm"),
                                                   ("rent_out", "Rents land out to others"), ("communal", "Farms communal land"),
                                                   ("none", "No, farms no land")]]
    + [c("fbl_banana_types", n, lbl) for n, lbl in [("beer", "Beer banana"), ("cooking", "Cooking banana"),
                                                    ("dessert", "Dessert banana"), ("roasting", "Roasting banana (imizuzu)"),
                                                    ("hybrid", "Hybrid / FHIA"), ("dont_know", "Don't know")]]
    + [c("fbl_intercrops", n, lbl) for n, lbl in [("bush_beans", "Bush beans"), ("climb_beans", "Climbing beans"),
                                                         ("coffee", "Coffee"), ("vegetables", "Vegetables (e.g. eggplant)"),
                                                         ("none", "No intercropping"), ("other", "Other (specify)")]]
    + [c("fbl_diseases", n, lbl) for n, lbl in [("fusarium", "Fusarium wilt"), ("bbtv", "Banana bunchy top"),
                                                ("weevils", "Pests (weevils)"), ("nematodes", "Nematodes"), ("none", "None"),
                                                ("other", "Other (specify)")]]
    + [c("fbl_bxw_spread", n, lbl) for n, lbl in [("insects", "Insects"), ("bats", "Bats"), ("birds", "Birds"),
                                                  ("tools", "Contaminated tools"), ("animals", "Grazing animals"),
                                                  ("planting_material", "Infected planting material"),
                                                  ("produce", "Moving infected produce"), ("other", "Other (specify)")]]
    + [c("fbl_control", n, lbl) for n, lbl in CONTROL]
    + [c("fbl_control_known", n, lbl) for n, lbl in [("sdsr", "Single diseased stem removal"), ("mat", "Uprooting the whole mat"),
                                                     ("field", "Uprooting the whole field"),
                                                     ("burn_bury", "Burning, removing or burying all diseased plants"),
                                                     ("other", "Other (specify)")]]
    + [c("fbl_ability", n, lbl) for n, lbl in [("1", "I cannot do anything about it"), ("2", "I can do a little"),
                                               ("3", "I have some ability"), ("4", "I have a lot of ability"),
                                               ("5", "I have full ability")]]
    + [c("fbl_barriers", n, lbl) for n, lbl in [("labour", "Labour"), ("cost", "The cost of managing banana well"),
                                                ("time", "The time it takes"), ("yield_loss", "Losing the harvest"),
                                                ("clean_material", "Getting clean planting material"),
                                                ("knowledge", "Knowledge of good banana management"), ("other", "Other (specify)")]]
    + [c("fbl_borrow_relative", n, lbl) for n, lbl in [("spouse", "My spouse or partner"), ("son", "My son"),
                                                       ("daughter", "My daughter"), ("father", "My father or father-in-law"),
                                                       ("mother", "My mother or mother-in-law"), ("brother", "My brother"),
                                                       ("sister", "My sister"), ("other", "Other")]]
    + [c("fbl_apps_used", n, lbl) for n, lbl in [
        ("none", "No"), ("whatsapp", "WhatsApp"), ("facebook", "Facebook"), ("telegram", "Telegram"), ("instagram", "Instagram"),
        ("twitter", "Twitter"), ("ag_app", "Another agriculture-specific app"), ("other_app", "Another general app")]]
)
RELABEL = {
    "adm_enum_id": "Enumerator's name",
    "adm_consent_script": ("Read to the farmer: we invite you to take part in a study for the ICT4BXW project, on how mobile "
                           "technology such as mobile phones can help Rwandan farmers and farmer promoters control and prevent "
                           "Banana Xanthomonas Wilt (BXW, Kirabiranya). Today we collect general information about you and your "
                           "household: your name, age and schooling, the people who live with you, banana farming, your "
                           "experience with banana diseases and BXW, extension in Rwanda, and how you use technology such as "
                           "mobile phones. We are talking with about 700 farmers in several districts. The interview takes "
                           "about one hour. What you tell us is confidential: we share the combined results, never information "
                           "about you or your household, and use it only for this study and to visit you again later in the "
                           "project. There is no payment. Taking part is voluntary; you may stop at any time or skip any "
                           "question, and you may ask us about the study later."),
    "adm_consent_undstd": "Have you understood what was explained to you?",
    "adm_consent_reexplain": "Ask what was not clear and explain further until the respondent understands.",
    "adm_consent": "Do you agree to take part in this study and allow the information you give to be used for research?",
    "adm_end_declined": "Thank the respondent politely for their time and leave.",
    "adm_eligible": "Is the respondent 16 years old or older?",
    "adm_eligible_end": ("I see you are under 16; in this survey I may only interview people aged 16 or older. Is there someone "
                         "else in this household I can interview? If not, thank the respondent politely and leave."),
    "adm_adm1": "Province", "adm_adm2": "District", "adm_adm3": "Village",
    "adm_gps": "Record the GPS location of the respondent's house",
    "rsp_name": "Respondent's first name and family name",
    "rsp_sex": "Is the respondent male or female?",
    "rsp_age": "How old is the respondent?",
    "rsp_lang": "Which languages does the respondent speak?",
    "rsp_group_member": "Are you a member of a farmers' group, such as a farmer field school, Twigire Muhinzi, a women's group or a banana cooperative?",
    "rsp_group_type": "Which one?",
    "rsp_recontact": "May we call you on the phone for a short talk about this survey?",
    "rsp_recontact_sms": "Would you like to receive short messages about farming on this phone number?",
    "rsp_recontact_number": "Write the respondent's phone number",
    "hhd_head": "Is the respondent the household head?",
    "hhd_migrant": "Does the household head or their spouse live and work away from home for more than 3 months a year?",
    "eco_assets": "Does your household have any means of transport?",
    "eco_credit": "In the last 12 months, has anyone in this household borrowed money from another person or institution?",
    "eco_credit_type": "From whom? (if several, the main source)",
    "eco_income_nonfarm": "Does the household earn money other than by selling crop and livestock produce?",
    "eco_income_sources": "What are these other sources of income?",
    "eco_share_ag_12m": "Of all the money that came in over the last 12 months, about how much came from selling crop and livestock produce?",
    "eco_expenditure_1w": "In the last 12 months, about how much did the whole household spend per week (RWF)?",
    "frm_land": "In total, on how much land did the household grow crops in the last 12 months?",
    "frm_land_unit": "Unit of land area",
    "frm_labor_src": "Who works your land: only household members, or others too? Think of crops, animals and all farm work.",
    "frm_livestock_n": "How many kinds of livestock does the household keep?",
    "frm_livestock": "Livestock kept", "lvstk_species": "Which animal?", "lvstk_n": "How many does the household keep?",
    "frm_crops": "What are the main crops your household grows?",
    "frm_inputs": "Has your household used any inputs on its crops? Which ones?",
    "frm_varieties": "Which banana cultivars does your household grow?",
    "frm_varieties_oth": "Other cultivars (e.g. cultivar 1; cultivar 2)",
    "frm_seed_system": "Who gave you planting material, or to whom did you give it?",
    "gen_land_owner": "Who in this household mainly owns the land under banana?",
    "fsn_hunger_months": "In the past year, in which months did the household have less food?",
    "kno_incidence": "Recently, in the last 12 months, have you seen BXW in your banana?",
    "kno_incidence_n": "In total, how many times did you see BXW in one or more of your banana plots in the past 2 years?",
    "kno_symptoms": "Can you tell me the symptoms of BXW?",
    "kno_info_source": ("Through whom, or through which media, do you get information, knowledge or skills on preventing and "
                        "controlling BXW?"),
    "out_practice_control": "How did you control the BXW in your banana the last 2 times you had it?",
    "out_practice_prevent": "What do you do in your daily banana work to prevent BXW in your fields?",
    "per_report_willing": "Would you report BXW in your own banana to the ministry or district authorities?",
    "per_report_norm": "In your area, when other farmers see BXW in their banana, do they tell you?",
    "per_autonomy": "On a scale of 1 to 5, how much do you depend on others for knowledge and information on banana farming?",
    "net_gen_n": "On average, how many people did you talk with about BXW in the last 3 months?",
    "net_alters": "The people you talked with about BXW most often (up to five)",
    "alter_name": "Name of a person you talked with about BXW in the last 3 months",
    "alter_role": "Which kind of person is this?",
    "exp_training": ("In the past 2 years, have you received training or instructions on banana farming from the government "
                     "or private sector? Who gave it to you?"),
    "exp_training_n": "How many times?",
    "tec_dev_used_ever": "Which of these ICT devices have you ever used?",
    "tec_hh_devices": "Which of these devices do you or another member of your household own?",
    "tec_dev_used_30d": "Which of these ICT devices have you used in the last 30 days?",
    "tec_phone_own": "Do you have a mobile phone?",
    "tec_phone_type": "What kind of phone?",
    "tec_phone_brand": "Which phone brand do you (or your household) have?",
    "tec_hh_phone_n": "How many mobile phones are there in your household?",
    "tec_borrow_source": "The last time you used a mobile phone, whose phone or SIM card was it?",
    "tec_airtime_1w": "Did you have airtime on your phone last week?",
    "tec_net_data_use": "Do you use the internet on your mobile phone?",
    "tec_spend_month": "On average, how much do you spend on calls per month (RWF)?",
    "tec_net_voice": "Do calls and text messages work well when you are on your farm?",
    "tec_net_data_quality": "Does the internet work well on your farm (e.g. receiving WhatsApp messages or using Facebook)?",
    "tec_electricity": "Does this household have electricity?",
    "tec_electricity_rating": "How reliable is the electricity?",
    "use_supported_n": "On average, how many people did you advise about BXW in the last 3 months?",
    "use_services_30d": "In the last 30 days, have you used a mobile phone or tablet for any of these agricultural services?",
    "use_barrier_service": "What barriers do you face in using ICT devices for agricultural services?",
    "per_useful_ext": "As a banana farmer, how useful do you find these mobile services?",
    "per_wtp": "Would you be willing to pay to receive information or knowledge through such a channel?",
    "per_wtp_amount": ("How much would you pay per month to receive information on farming and alerts on banana production in "
                       "your area (RWF)?"),
    "nds_ict_usecase": ("Can you think of ways ICT devices such as mobile phones could help you control and prevent BXW in your "
                        "banana fields?"),
}
REHINT = {
    "adm_consent_script": "You may read this text to the respondent to explain the study before asking for consent.",
    "adm_consent": "If the answer is NO, respect it and end the interview.",
    "adm_gps": "This must be the respondent's house; the GPS helps find the household for later visits.",
    "rsp_name": "Write the names as correctly as possible.",
    "rsp_sex": "You may observe this; it is not necessary to ask.",
    "hhd_head": "The household head is the person who provides for the household members.",
    "frm_land": "All crops, on fields near and far from the house.",
    "frm_crops": "Think of food crops. Select at most 5.",
    "kno_incidence_n": "Enter -99 if the respondent does not know.",
    "net_gen_n": "Whole number. Enter 0 if nobody.",
    "use_supported_n": "Whole number. Enter 0 if nobody.",
    "alter_name": "First name and family name; if unknown, a description, e.g. the cell executive secretary in Gatsibo.",
    "kno_info_source": "If the respondent names a person or an organization, find where it belongs on the list.",
    "per_wtp_amount": "Whole number, no decimals.",
}
PHONE = "${tec_phone_own}='yes' or ${fbl_phone_used_3m}='yes'"
RELEVANT = {
    "adm_consent_script": "", "adm_consent": "", "adm_consent_undstd": "", "adm_eligible": "${adm_consent}='yes'",
    "kno_incidence": "${fbl_bxw_ever}='yes'", "kno_incidence_n": "${fbl_bxw_ever}='yes'",
    "out_practice_control": "${fbl_bxw_ever}='yes'",
    "eco_credit_type": "${eco_credit}='yes'", "exp_training_n": "${exp_training}!='none'",
    "frm_seed_system": "${fbl_seed_exchange}='yes'",
    "frm_varieties": "", "rsp_group_type": "${rsp_group_member}='yes'",
    "tec_phone_type": "${tec_phone_own}='yes'", "tec_phone_brand": "${tec_phone_own}='yes' or ${fbl_hh_other_phone}='yes'",
    "tec_hh_phone_n": "${tec_phone_own}='yes' or ${fbl_hh_other_phone}='yes'",
    "tec_borrow_source": "${fbl_phone_used_3m}='yes'",
    "tec_airtime_1w": PHONE, "tec_net_data_use": PHONE, "tec_spend_month": PHONE, "tec_net_voice": PHONE,
    "tec_net_data_quality": "${tec_net_data_use}='yes'", "tec_electricity_rating": "${tec_electricity}!='none'",
    "net_alters": "${net_gen_n} > 0", "per_wtp_amount": "${per_wtp}='yes'", "rsp_recontact_number": "",
}
GROUP_LABELS = {"adm": "Consent and location", "rsp": "The respondent", "hhd": "The household", "eco": "Assets, credit and income",
                "frm": "The farm and banana", "gen": "Banana land", "fsn": "Food in the household", "kno": "BXW in your banana",
                "out": "Controlling and preventing BXW", "per": "Reporting BXW and views", "net": "Talking about BXW",
                "exp": "Extension", "tec": "ICT devices and the mobile phone", "use": "Advising others and mobile services",
                "nds": "ICT against BXW", "cls": "Closing"}
SETTINGS = {"form_title": "ICT4BXW Baseline Survey of banana farmers (built from SSV blocks)", "form_id": "fbl_ssv",
            "version": "2026100501", "default_language": "English (en)", "style": "pages"}
FBL_KEEP = KEEP | {"fbl_control_cost", "use_advised"}


def main():
    sum_comp = " + ".join(f"${{{n}}}" for n in COMP)
    assemble_form(ORDER, os.path.join(HERE, "fbl_from_blocks.xlsx"), SETTINGS, drop=drop_set(ORDER, FBL_KEEP),
                  replace_lists=REPLACE_LISTS, extensions=EXTENSIONS, extension_choices=EXTENSION_CHOICES,
                  relabel=RELABEL, rehint=REHINT, relevant_edits=RELEVANT, group_labels=GROUP_LABELS,
                  set_cols={"adm_mode": {"default": "in_person"}, "adm_adm1": {"required": "yes"},
                            "adm_adm2": {"choice_filter": "adm1=${adm_adm1}", "required": "yes"},
                            "adm_adm3": {"choice_filter": "adm2=${adm_adm2}"}, "rsp_lang": {"required": "yes"},
                            "hhd_size": {"type": "calculate", "calculation": sum_comp, "constraint": "",
                                         "constraint_message::English (en)": ""},
                            "hhd_m_61p": {"constraint": f"{COUNT[0]} and ({sum_comp.replace('${hhd_m_61p}', '.')}) >= 1",
                                          "constraint_message::English (en)": "0-20, and at least one person in the household"},
                            "net_gen_n": {"constraint": NONNEG[0], "constraint_message::English (en)": NONNEG[1]},
                            "net_alters": {"repeat_count": "if(${net_gen_n} > 5, 5, ${net_gen_n})"},
                            "use_supported_n": {"constraint": NONNEG[0], "constraint_message::English (en)": NONNEG[1]},
                            "frm_crops": {"constraint": "count-selected(.) <= 5", "constraint_message::English (en)": "Select at most 5"}},
                  move={"adm_consent_undstd": "adm_consent_script", "adm_consent_reexplain": "adm_consent_undstd",
                        "rsp_group_member": "rsp_lang_oth", "rsp_group_type": "rsp_group_member",
                        "rsp_group_type_oth": "rsp_group_type",
                        "hhd_size": "hhd_m_61p", "hhd_migrant": "hhd_head_marital",
                        "frm_varieties": "fbl_banana_types", "frm_varieties_oth": "frm_varieties",
                        "frm_seed_system": "fbl_seed_exchange",
                        "tec_electricity": "tec", "tec_electricity_rating": "tec_electricity",
                        "tec_dev_used_ever": "tec_electricity_rating", "tec_hh_devices": "tec_dev_used_ever",
                        "tec_phone_brand": "fbl_phone_used_3m", "tec_phone_brand_oth": "tec_phone_brand",
                        "tec_sim_own": "tec_phone_brand_oth", "tec_operator": "tec_sim_own", "tec_operator_oth": "tec_operator",
                        "tec_hh_phone_n": "tec_operator_oth", "tec_borrow_source": "tec_hh_phone_n",
                        "tec_borrow_source_oth": "tec_borrow_source", "fbl_borrow_relative": "tec_borrow_source_oth",
                        "per_report_norm": "per_report_willing_other"})


if __name__ == "__main__":
    main()
