#!/usr/bin/env python3
"""Assemble the ICT4BXW WhatsApp Chatbot User Survey (Rwanda, phone interview
with scaling champions and farmer promoters) from the Question Library blocks
— the third questionnaire of the worked dataset.

The source questionnaire (vocabulary source code CB) asks the people who
diagnose BXW for farmers whether they used the WhatsApp chatbot on their own
and others' farms, how often, what it changed in timeliness, ability and
practice, how easy it was, what limited its use, and which tool they prefer.
It closes with a 500 RWF airtime voucher, which the CLS block's incentive
questions carry.

Two standardization decisions worth noticing: age is collected as completed
years (rsp_age), not the source's age bands, and frequency of use (use_freq,
scale S9) is added because the KPI layer's "sustained user" indicator reads it.

Output: cb_from_blocks.xlsx   (validate: xls2xform cb_from_blocks.xlsx /tmp/t.xml)
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from ssvlib import assemble_form  # noqa: E402

ORDER = ["01_ssv_adm", "02_ssv_rsp", "06_ssv_exp", "07_ssv_use", "09_ssv_out", "08_ssv_per", "13_ssv_cls"]

DROP = {
    "adm_study_arm", "adm_anon", "adm_anon_notice", "adm_id_scan", "adm_site_type", "adm_gps", "adm_adm3", "adm_adm4",
    "rsp_roster_id", "rsp_verify", "rsp_prior_contact", "rsp_educ_years", "rsp_marital", "rsp_marital_oth", "rsp_lang",
    "rsp_religion", "rsp_group_member", "rsp_group_type", "rsp_group_name", "rsp_farmer_type",
    "rsp_is_beneficiary_design", "rsp_displaced_design", "rsp_recontact", "rsp_recontact_sms", "rsp_recontact_number",
    # EXP: only the named-training question (chatbot training / BXW App training)
    "exp_registered", "exp_reg_place", "exp_reg_place_oth", "exp_visited", "exp_visit_farms", "exp_visit_times",
    "exp_accompanied", "exp_info_received", "exp_info_received_oth", "exp_video_shown", "exp_session_problems",
    "exp_session_problems_oth", "exp_materials_qty_design", "exp_receiver", "exp_training", "exp_training_n",
    "exp_training_recency", "exp_demo_design", "exp_support_12m",
    # USE: own/others' farms, total count band, frequency, barriers, preference (pathway reused as tool preference? no — dropped)
    "use_purpose_field", "use_purpose_field_oth", "use_purpose_general", "use_purpose_general_oth", "use_services_30d",
    "use_nonuse_reason", "use_nonuse_reason_oth", "use_barrier_device", "use_last", "use_pathway", "use_intent",
    "use_duration", "use_motivation", "use_motivation_oth", "use_adherence", "use_paid_service", "use_paid_service_amount",
    "use_supported_n", "use_supported_n_names",
    # OUT: timeliness, ability, practices adopted, perceived impacts
    "out_new_learned", "out_new_learned_oth", "out_new_applied_design", "out_impact_food", "out_impact_othercrops",
    "out_contrib_pct", "out_adopt_year", "out_adopt_extent", "out_adopt_extent_unit", "out_yield_change", "out_change",
    "out_attrib", "out_attrib_oth", "out_problem_status", "out_practice_audit_design", "out_skills_applied",
    # PER: ease of use only
    "per_useful_ext", "per_benefit_item_design", "per_conf_advice", "per_trust_change", "per_trust_role", "per_rel_change",
    "per_info_sharing", "per_channel_role", "per_wtp", "per_selfconf_explain", "per_knowledge_change", "per_importance_item",
    "per_trust_level", "per_decision_right", "per_future_adopt", "per_report_willing", "per_report_norm", "per_autonomy",
    "per_wtp_amount", "per_price_fair", "per_price_fair_amount", "per_motiv_continue", "per_motiv_continue_why",
    "per_motiv_continue_oth",
    # CLS: incentive + enumerator comment; no supervisor stage, no debrief, no recruitment
    "cls_debrief_design", "cls_sup_date", "cls_sup_checked", "cls_sup_comment", "cls_resp_comment",
    "cls_recruit_partner", "cls_recruit_train",
}

REPLACE_LISTS = {
    "enumerators": [("lydie", "Tuyizere Lydie"), ("emmanuel", "Uwayezu Emmanuel"), ("paulin", "Mutanguha Paulin"),
                    ("vanessa", "Kalaki Vanessa"), ("other", "Other (specify)")],
    "adm1": [("north", "Northern Province"), ("south", "Southern Province"), ("east", "Eastern Province"),
             ("west", "Western Province"), ("kigali", "City of Kigali")],
    "adm2": [("burera", "Burera", "north"), ("gakenke", "Gakenke", "north"), ("gicumbi", "Gicumbi", "north"),
             ("musanze", "Musanze", "north"), ("rulindo", "Rulindo", "north"),
             ("gisagara", "Gisagara", "south"), ("huye", "Huye", "south"), ("kamonyi", "Kamonyi", "south"),
             ("muhanga", "Muhanga", "south"), ("nyamagabe", "Nyamagabe", "south"), ("nyanza", "Nyanza", "south"),
             ("nyaruguru", "Nyaruguru", "south"), ("ruhango", "Ruhango", "south"),
             ("bugesera", "Bugesera", "east"), ("gatsibo", "Gatsibo", "east"), ("kayonza", "Kayonza", "east"),
             ("kirehe", "Kirehe", "east"), ("ngoma", "Ngoma", "east"), ("nyagatare", "Nyagatare", "east"),
             ("rwamagana", "Rwamagana", "east"),
             ("karongi", "Karongi", "west"), ("ngororero", "Ngororero", "west"), ("nyabihu", "Nyabihu", "west"),
             ("nyamasheke", "Nyamasheke", "west"), ("rubavu", "Rubavu", "west"), ("rusizi", "Rusizi", "west"),
             ("rutsiro", "Rutsiro", "west"),
             ("gasabo", "Gasabo", "kigali"), ("kicukiro", "Kicukiro", "kigali"), ("nyarugenge", "Nyarugenge", "kigali")],
    "rsp_role": [("champion", "Scaling champion"), ("promoter", "Farmer promoter")],
    "exp_training_named": [("chatbot", "Training on the WhatsApp chatbot"), ("bxw_app", "Training on the BXW App"), ("none", "None")],
    "use_barrier_service": [("training", "Limited training on chatbot use"), ("crash", "Chatbot stopped working during a diagnosis"),
                            ("bundles", "Internet bundles needed every time"), ("no_list", "Chatbot did not show the list of registered farmers"),
                            ("none", "None"), ("other", "Other (specify)")],
    "out_practice_prevent": [("debud", "Started debudding"), ("tool_disinfect", "Disinfecting cutting tools"),
                             ("clean_suckers", "Planting healthy banana suckers"), ("no_grazing", "Keeping grazing animals out of the plantation"),
                             ("none", "None"), ("other", "Other (specify)")],
    "out_practice_control": [("sdsr", "Single diseased stem removal"), ("uproot", "Complete mat uprooting"),
                             ("bury", "Burying infected residues"), ("sterilize", "Sterilising farm tools"),
                             ("debud", "Started debudding"), ("none", "None"), ("other", "Other (specify)")],
}

RELABEL = {
    "adm_adm1": "Province", "adm_adm2": "District",
    "adm_consent_script": ("Read: I am calling on behalf of the ICT4BXW project to carry out a study and will ask a few questions "
                           "that should take not more than 20 minutes of your time. Responses are treated with utmost confidentiality "
                           "and used only within the project; personal information is not shared with third parties. Participation "
                           "is voluntary and you are free to ask questions about the survey at any time."),
    "adm_cati_time_ok": "Does the respondent have about 20 minutes available now?",
    "adm_eligible": "Is the respondent a scaling champion or farmer promoter who was given access to the WhatsApp chatbot?",
    "rsp_program_id": "ICT4BXW register ID of the respondent",
    "rsp_role": "Role in the project",
    "rsp_name": "Name of the scaling champion / farmer promoter",
    "rsp_phone1": "Phone number used for the interview",
    "rsp_phone2": "MTN number for the airtime voucher (confirm digit by digit)",
    "exp_training_named": "Which trainings did you receive from the project?",
    "use_ever_own": "Did you successfully use the WhatsApp chatbot to diagnose BXW on your own farm?",
    "use_ever_others": "Did you use the chatbot to diagnose BXW on other farms in your village?",
    "use_count_band": "In total, how many times have you used the chatbot on your own or other farmers' banana farms since it was deployed?",
    "use_freq": "How often do you currently use the chatbot?",
    "use_barrier_service": "What are the major limitations to your use of the chatbot?",
    "out_timeliness": "Did the chatbot improve the timeliness of diagnosing and controlling BXW on your farm?",
    "out_ability_change": "Has your ability to identify BXW-infected banana changed since using the chatbot?",
    "out_practice_prevent": "What changes have you made to how you prevent BXW since the chatbot training?",
    "out_practice_control": "What changes have you made to how you control BXW since the chatbot training?",
    "out_impact_nutrition": "To what extent can the information in the chatbot support your household's nutrition?",
    "out_impact_production": "To what extent can the information in the chatbot help increase your banana production?",
    "out_impact_income": "To what extent can the information in the chatbot increase your household income?",
    "per_ease": "How would you rate your overall experience with the WhatsApp chatbot?",
    "cls_incentive_script": "Read: Thank you for your time. We would like to show our appreciation with a 500 RWF airtime voucher, sent to the MTN number you gave us.",
    "cls_incentive_confirm": "Respondent confirms the number and understands the voucher will arrive by SMS",
    "cls_enum_comment": "Enumerator comment",
}
REHINT = {"rsp_phone2": "Omit nothing: +250 78x xxx xxx. This is the number the voucher goes to.",
          "rsp_program_id": "Format BXW-<district code>-<number>, e.g. BXW-GAT-0207.",
          "rsp_age": "Ask for age in completed years (the earlier survey used age bands; the vocabulary standardizes on years)."}
RELEVANT = {"use_ever_others": "", "use_count_band": "${use_ever_own}='yes' or ${use_ever_others}='yes'",
            "use_freq": "${use_ever_own}='yes' or ${use_ever_others}='yes'",
            "use_barrier_service_oth": "selected(${use_barrier_service}, 'other')",
            "out_practice_prevent_oth": "selected(${out_practice_prevent}, 'other')",
            "out_practice_control_oth": "selected(${out_practice_control}, 'other')",
            "adm_consent_script": "", "adm_consent": ""}
GROUP_LABELS = {"adm": "Call setup and consent", "rsp": "Farmer details", "exp": "Training received",
                "use": "Chatbot use", "out": "What the chatbot changed", "per": "Experience with the chatbot", "cls": "Closing and voucher"}
SETTINGS = {"form_title": "ICT4BXW Chatbot User Survey (built from SSV blocks)", "form_id": "cb_ssv",
            "version": "2026090801", "default_language": "English (en)", "style": "pages"}


def main():
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "cb_from_blocks.xlsx")
    assemble_form(ORDER, out, SETTINGS, drop=DROP, replace_lists=REPLACE_LISTS, relabel=RELABEL, rehint=REHINT,
                  relevant_edits=RELEVANT, group_labels=GROUP_LABELS,
                  set_cols={"adm_mode": {"default": "phone"}, "rsp_program_id": {"required": "yes"}, "rsp_phone2": {"required": "yes"}},
                  move={"out_practice_prevent": "out_ability_change", "out_practice_prevent_oth": "out_practice_prevent",
                        "out_practice_control": "out_practice_prevent_oth", "out_practice_control_oth": "out_practice_control"})


if __name__ == "__main__":
    main()
