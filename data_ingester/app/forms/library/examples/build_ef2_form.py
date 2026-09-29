#!/usr/bin/env python3
"""Assemble the ICT4BXW Endline Farmer Survey (Rwanda, phone interview) from
the Question Library blocks — the second questionnaire of the worked dataset.

The source questionnaire (vocabulary source code EF2) asks banana farmers and
farmer promoters in eight districts about their awareness of banana
Xanthomonas wilt (BXW), the BXW App, the farmer-promoter visits made with it,
what they learned and applied, and how the app changed their relationship
with the promoter. Every question here is a block question — no study
extensions — so the form produces a drift report with zero rows.

Output: ef2_from_blocks.xlsx   (validate: xls2xform ef2_from_blocks.xlsx /tmp/t.xml)
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from ssvlib import assemble_form  # noqa: E402

ORDER = ["01_ssv_adm", "02_ssv_rsp", "05_ssv_kn", "06_ssv_exp", "09_ssv_out", "08_ssv_per", "07_ssv_use", "13_ssv_cls"]

DROP = {
    # ADM: phone survey, no GPS / site, no study arm, not anonymous, no ID scan
    "adm_study_arm", "adm_anon", "adm_anon_notice", "adm_id_scan", "adm_site_type", "adm_gps", "adm_adm4",
    # RSP: identified by the BXW App register ID; no education/marital/language/religion/groups
    "rsp_roster_id", "rsp_verify", "rsp_phone2", "rsp_educ_years", "rsp_marital", "rsp_marital_oth", "rsp_lang",
    "rsp_religion", "rsp_group_member", "rsp_group_type", "rsp_group_name", "rsp_farmer_type",
    "rsp_is_beneficiary_design", "rsp_displaced_design", "rsp_recontact_sms", "rsp_recontact_number",
    # KNO: awareness of BXW and of the app; no media, incidence, advice repertoire
    "kn_3y", "kn_info_source", "kn_info_source_oth", "kn_self_level", "kn_incidence", "kn_incidence_n",
    "kn_advice_content", "kn_advice_content_oth", "kn_media", "kn_media_why", "kn_media_oth", "kn_media_txt", "kn_event_aware",
    # EXP: registration and the assisted visit; no materials, named trainings, demo plots
    "exp_materials_qty_design", "exp_receiver", "exp_training", "exp_training_n", "exp_training_recency",
    "exp_training_named", "exp_demo_design", "exp_support_12m",
    # OUT: what was learned/applied and the ability change; no impacts or attribution here
    "out_timeliness", "out_practice_prevent", "out_practice_prevent_oth", "out_new_applied_design",
    "out_impact_production", "out_impact_nutrition", "out_impact_income", "out_impact_food", "out_impact_othercrops",
    "out_contrib_pct", "out_adopt_year", "out_adopt_extent", "out_adopt_extent_unit", "out_yield_change", "out_change",
    "out_attrib", "out_attrib_oth", "out_problem_status", "out_practice_audit_design", "out_skills_applied",
    # PER: the relationship-with-promoter questions only
    "per_useful_ext", "per_ease", "per_benefit_item_design", "per_info_sharing", "per_channel_role", "per_wtp",
    "per_selfconf_explain", "per_knowledge_change", "per_importance_item", "per_trust_level", "per_decision_right",
    "per_future_adopt", "per_report_willing", "per_report_norm", "per_autonomy", "per_wtp_amount", "per_price_fair",
    "per_price_fair_amount", "per_motiv_continue", "per_motiv_continue_why", "per_motiv_continue_oth",
    # USE: whether and how the app was used on the farmer's farm, and how often
    "use_ever_others", "use_count_band", "use_purpose_field", "use_purpose_field_oth", "use_purpose_general",
    "use_purpose_general_oth", "use_services_30d", "use_nonuse_reason", "use_nonuse_reason_oth", "use_barrier_device",
    "use_barrier_service", "use_barrier_service_oth", "use_last", "use_intent", "use_duration", "use_motivation",
    "use_motivation_oth", "use_adherence", "use_paid_service", "use_paid_service_amount", "use_supported_n",
    "use_supported_n_names",
    # CLS: no incentive in the endline; no supervisor stage for CATI
    "cls_incentive_script", "cls_incentive_confirm", "cls_debrief_design", "cls_sup_date", "cls_sup_checked",
    "cls_sup_comment", "cls_recruit_partner", "cls_recruit_train",
}

REPLACE_LISTS = {
    "enumerators": [("charles", "Charles Mwizerwa"), ("lydie", "Lydie Tuyizere"), ("emma", "Emma Uwera"),
                    ("petronille", "Petronille Dusingizimana"), ("other", "Other (specify)")],
    # Rwanda: province -> district -> village (the endline sampled eight districts)
    "adm1": [("north", "Northern Province"), ("south", "Southern Province"), ("east", "Eastern Province"), ("west", "Western Province")],
    "adm2": [("rulindo", "Rulindo", "north"), ("burera", "Burera", "north"), ("muhanga", "Muhanga", "south"),
             ("gisagara", "Gisagara", "south"), ("kayonza", "Kayonza", "east"), ("gatsibo", "Gatsibo", "east"),
             ("karongi", "Karongi", "west"), ("rubavu", "Rubavu", "west")],
    "adm3": [("akamanama", "Akamanama", "", "rulindo"), ("gisekuru", "Gisekuru", "", "rulindo"), ("ndusu", "Ndusu", "", "rulindo"),
             ("cyogo", "Cyogo", "", "burera"), ("murambo", "Murambo", "", "burera"), ("gitovu", "Gitovu", "", "burera"),
             ("songa", "Songa", "", "muhanga"), ("nyakaguhu", "Nyakaguhu", "", "muhanga"), ("gasiza", "Gasiza", "", "muhanga"),
             ("rubazi", "Rubazi", "", "gisagara"), ("shenyeri", "Shenyeri", "", "gisagara"), ("gasagara", "Gasagara", "", "gisagara"),
             ("kinunga_ii", "Kinunga II", "", "kayonza"), ("rubira", "Rubira", "", "kayonza"), ("kabeza", "Kabeza", "", "kayonza"),
             ("rushashi", "Rushashi", "", "gatsibo"), ("rukiri", "Rukiri", "", "gatsibo"), ("kizinga", "Kizinga", "", "gatsibo"),
             ("gitega", "Gitega", "", "karongi"), ("muramba", "Muramba", "", "karongi"), ("ngugu", "Ngugu", "", "karongi"),
             ("nkama", "Nkama", "", "rubavu"), ("kanembwe", "Kanembwe", "", "rubavu")],
    "rsp_role": [("farmer", "Farmer"), ("promoter", "Farmer promoter")],
    "kn_symptoms": [("fruit_browning", "Browning of fruits"), ("leaf_wilt", "Withering of leaves"), ("ooze", "Oozing or debris"),
                    ("fruit_discolour", "Discoloration of fruits"), ("early_ripening", "Early ripening of fruits"),
                    ("bud_rot", "Rotting of the male bud"), ("other", "Other (specify)")],
    "kn_tool_aware": [("bxw_app", "BXW App (smartphone)"), ("chatbot", "WhatsApp chatbot"), ("none", "None"), ("other", "Other (specify)")],
    "kn_tool_functions": [("register", "Registering farmers who grow banana"), ("diagnose", "Performing BXW diagnosis"),
                          ("reference", "Reference information on BXW (pictures, text, videos)"),
                          ("agronomy", "Recommending banana agronomic practices"), ("other", "Other (specify)")],
    "exp_reg_place": [("phone", "Via phone call"), ("home", "At the homestead"), ("farm", "At the farm"),
                      ("meeting", "During a community meeting"), ("other", "Somewhere else (specify)")],
    "exp_info_received": [("project", "Purpose of the project"), ("app", "Purpose of the BXW App"), ("symptoms", "BXW symptoms"),
                          ("control", "Control measures against BXW"), ("prevention", "Prevention measures against BXW"),
                          ("agronomy", "Agronomic practices on the banana plantation"), ("own_farm_bxw", "That there is BXW in my farm"),
                          ("village_bxw", "That others in the village have BXW"), ("other", "Other (specify)")],
    "exp_session_problems": [("no_screen", "Promoter did not show me the phone screen"), ("no_video", "Did not watch the video"),
                             ("video_unclear", "Did not understand the video content"), ("small_screen", "Small phone screen"),
                             ("no_pictures", "No pictures"), ("unclear_pictures", "Unclear pictures"),
                             ("not_read", "Promoter did not read the text for me"), ("time", "It was time consuming"),
                             ("language", "Untranslated text popping up"), ("stuck", "Phone getting stuck"),
                             ("none", "None"), ("other", "Other (specify)")],
    "out_new_learned": [("debud", "Debudding the male bud with a forked stick"), ("tool_fire", "Disinfecting tools on fire (30 s)"),
                        ("tool_jik", "Disinfecting tools with Jik"), ("sdsr", "Single diseased stem removal (SDSR)"),
                        ("none", "Nothing"), ("other", "Other (specify)")],
    "out_practice_control": [("debud", "Debudding"), ("tool_fire", "Disinfecting tools on fire"), ("tool_jik", "Disinfecting tools with Jik"),
                             ("sdsr", "Single diseased stem removal"), ("none", "None"), ("other", "Other (specify)")],
    "use_pathway": [("self", "Used it myself"), ("promoter", "The farmer promoter used it on my farm"), ("both", "Both")],
}

RELABEL = {
    "adm_adm1": "Province", "adm_adm2": "District", "adm_adm3": "Village",
    "adm_consent_script": ("Read: I am calling on behalf of the ICT4BXW project to carry out a study and will ask a few questions "
                           "that should take not more than 20 minutes of your time. Responses are treated with utmost confidentiality "
                           "and used only within the project; personal information is not shared with third parties. Participation is "
                           "voluntary and you are free to ask questions about the survey at any time."),
    "adm_cati_time_ok": "Does the respondent have about 20 minutes available now?",
    "adm_eligible": "Is the respondent a banana farmer or farmer promoter registered with the ICT4BXW project?",
    "rsp_program_id": "ICT4BXW register ID of the respondent (from the BXW App farmer list)",
    "rsp_role": "Respondent type",
    "rsp_name": "Name of the respondent (first name and family name, spelling checked)",
    "rsp_phone1": "Primary phone number of the respondent",
    "rsp_prior_contact": "Were you (or someone in your household) interviewed in the 2018 baseline survey?",
    "rsp_recontact": "May we call you again for a follow-up?",
    "kn_problem_seen_12m": "Have you experienced BXW in any of your fields in the past year?",
    "kn_symptoms": "Please state all the symptoms of BXW that you know (do not read the options)",
    "kn_tool_aware": "Which tools for the control and prevention of BXW are you aware of?",
    "kn_tool_functions": "Can you mention the uses of the BXW App that you are aware of?",
    "kn_shared_symptoms_12m": "In the past year, have you shared information with anyone about the symptoms of BXW?",
    "kn_shared_control_12m": "In the past year, have you shared information with anyone about the control of BXW?",
    "exp_registered": "Are you registered in the BXW App?",
    "exp_reg_place": "Where were you when you were registered?",
    "exp_visited": "Did a farmer promoter visit your farm to assess BXW using the BXW App?",
    "exp_visit_farms": "How many of your plots did the promoter assess?",
    "exp_visit_times": "How many times did a promoter visit you to diagnose BXW with the app?",
    "exp_accompanied": "Was the promoter accompanied by a member of your household?",
    "exp_info_received": "What information did the promoter give you?",
    "exp_video_shown": "Did the promoter show you the video on controlling and preventing BXW from the app?",
    "exp_session_problems": "Which difficulties did you experience during the promoter's visit?",
    "out_new_learned": "Which control and prevention measures did you learn from the app session with the promoter?",
    "out_practice_control": "Which of the measures you learned have you applied on your farm?",
    "out_ability_change": "Since the app visits, has your ability to identify BXW-infected banana changed?",
    "per_conf_advice": "How confident do you feel contacting the promoter for advice on banana farming and disease?",
    "per_trust_change": "Compared with before the promoter had the app, has your trust in the advice changed?",
    "per_trust_role": "How has the app on the promoter's phone affected your trust in the advice?",
    "per_rel_change": "What effect has the app had on your relationship with the promoter?",
    "use_ever_own": "Has the BXW App been used to diagnose BXW on your own farm?",
    "use_pathway": "Who used it?",
    "use_freq": "Since you became aware of the app, how often has it been used on your farm?",
    "cls_enum_comment": "Enumerator: comments on the call",
    "cls_resp_comment": "Does the respondent have any comment or question?",
}
REHINT = {"rsp_phone1": "Enter with the country code, e.g. +250 78x xxx xxx.",
          "rsp_program_id": "Format BXW-<district code>-<number>, e.g. BXW-RUL-0012."}
RELEVANT = {"exp_reg_place": "${exp_registered}='yes'",
            "exp_visit_farms": "${exp_visited}='yes'", "exp_visit_times": "${exp_visited}='yes'",
            "exp_accompanied": "${exp_visited}='yes'", "exp_info_received": "${exp_visited}='yes'",
            "exp_info_received_oth": "selected(${exp_info_received}, 'other')",
            "exp_video_shown": "${exp_visited}='yes'", "exp_session_problems": "${exp_visited}='yes'",
            "exp_session_problems_oth": "selected(${exp_session_problems}, 'other')",
            "out_new_learned": "${exp_visited}='yes'", "out_new_learned_oth": "selected(${out_new_learned}, 'other')",
            "out_practice_control": "${exp_visited}='yes' and not(selected(${out_new_learned}, 'none'))",
            "out_practice_control_oth": "selected(${out_practice_control}, 'other')",
            "use_pathway": "${use_ever_own}='yes'", "use_freq": "${use_ever_own}='yes'",
            "kn_tool_functions": "selected(${kn_tool_aware}, 'bxw_app')",
            "kn_tool_functions_oth": "selected(${kn_tool_functions}, 'other')",
            "kn_symptoms_oth": "selected(${kn_symptoms}, 'other')", "kn_tool_aware_oth": "selected(${kn_tool_aware}, 'other')",
            "exp_reg_place_oth": "${exp_reg_place}='other'",
            "adm_consent_script": "", "adm_consent": ""}
GROUP_LABELS = {"adm": "Call setup and consent", "rsp": "Respondent identification", "kn": "A. Farmer awareness",
                "exp": "B. Registration and promoter visits", "out": "C. What was learned and applied",
                "per": "D. Relationship with the farmer promoter", "use": "E. Use of the BXW App", "cls": "Closing"}
SETTINGS = {"form_title": "ICT4BXW Endline Farmer Survey (built from SSV blocks)", "form_id": "ef2_ssv",
            "version": "2026090801", "default_language": "English (en)", "style": "pages"}


def main():
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "ef2_from_blocks.xlsx")
    assemble_form(ORDER, out, SETTINGS, drop=DROP, replace_lists=REPLACE_LISTS, relabel=RELABEL, rehint=REHINT,
                  relevant_edits=RELEVANT, group_labels=GROUP_LABELS,
                  set_cols={"adm_mode": {"default": "phone"}, "rsp_program_id": {"required": "yes"}},
                  move={"out_practice_control": "out_new_learned_oth", "out_practice_control_oth": "out_practice_control", "use_freq": "use_pathway"})


if __name__ == "__main__":
    main()
