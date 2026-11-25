#!/usr/bin/env python3
"""Assemble the ICT4BXW Farmer Impact Survey (Rwanda, rapid phone impact) from
the Question Library blocks — the vocabulary version of the form described in
docs/From_Questionnaire_to_KPI.docx, questionnaire A.

What changes for the respondent: nothing in the wording of the 35 items. What
changes in the record: every answer lands under its vocabulary name and scale;
consent, mode and the two CATI checks are recorded; the respondent's register
ID becomes the key; the two district selects and nine village lists become one
cascade; three-way answers split into use_ever_own + use_pathway and
exp_registered; the food-impact bands stay as asked under a study prefix
(fis_food_impact_band) because they do not align with S16.

Output: fis_from_blocks.xlsx   (validate: xls2xform fis_from_blocks.xlsx /tmp/t.xml)
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from ssvlib import assemble_form, load_block, r, c  # noqa: E402

ORDER = ["01_ssv_adm", "02_ssv_rsp", "05_ssv_kno", "04_ssv_tec", "06_ssv_exp", "07_ssv_use", "08_ssv_per", "09_ssv_out", "13_ssv_cls"]

KEEP = {
    "adm_enum_id", "adm_enum_id_oth", "adm_mode", "adm_cati_time_ok", "adm_cati_battery_ok",
    "adm_consent_script", "adm_consent", "adm_consent_decline", "adm_end_declined", "adm_adm2", "adm_adm4", "adm_study_arm",
    "rsp_program_id", "rsp_name", "rsp_sex", "rsp_role", "rsp_phone1",
    "kno_3y", "kno_tool_aware", "kno_tool_aware_oth",
    "tec_phone_own", "tec_phone_type", "tec_skill_self",
    "exp_registered",
    "use_ever_own", "use_pathway", "use_freq", "use_adherence", "use_intent",
    "per_info_sharing", "per_knowledge_change", "per_useful_ext",
    "out_problem_status",
    "cls_enum_comment",
}
STRUCTURAL = {"begin_group", "end_group", "begin_repeat", "end_repeat"}


def drop_set():
    names = set()
    for stem in ORDER:
        for row in load_block(stem)[0]:
            if row[0] not in STRUCTURAL and row[1] not in KEEP:
                names.add(row[1])
    return names


VILLAGES = {
    "rulindo": ["Akamanama", "Gisekuru", "Ndusu", "Rusongati", "Ruberano", "Karambi", "Cyasenge", "Rugando", "Gaseke"],
    "burera": ["Cyogo", "Murambo", "Karambo", "Nyarubuye", "Gitovu", "Ndago", "Buhembe", "Rwambeho", "Nyagafunzo"],
    "muhanga": ["Songa", "Karambo", "Nyakaguhu", "Gasiza", "Butare", "Rubuye", "Gitwa", "Rwesero", "Musambagiro"],
    "gisagara": ["Rubazi", "Shenyeri", "Gasagara", "Akagarama", "Gitwa", "Nyabitare", "Rususa", "Itaba", "Joma"],
    "kayonza": ["Kinunga II", "Kinunga I", "Rubira", "Nyabikenke II", "Kabeza", "Murambi", "Rusera", "Rurama", "Kamajigija"],
    "gatsibo": ["Rushashi", "Rukiri", "Kizinga", "Rugarama", "Rukira", "Amataba", "Rubare", "Rushenyi", "Nyabikenke"],
    "karongi": ["Gitega", "Muramba", "Ngugu", "Gisayo", "Gitwa", "Gisoro", "Josi", "Bwakira", "Kubutare"],
    "rubavu": ["Shwemu", "Kanyamagare", "Rukukumbo", "Hanika", "Nkama", "Kanembwe"],
}
slug = lambda s: s.lower().replace(" ", "_")

REPLACE_LISTS = {
    "enumerators": [("charles", "Charles Mwizerwa"), ("lydie", "Lydie Tuyizere"), ("emma", "Emma Uwera"),
                    ("petronille", "Petronille Dusingizimana"), ("other", "Other (specify)")],
    # province first (a core field), then its districts
    "adm1": [("north", "Northern Province"), ("south", "Southern Province"), ("east", "Eastern Province"), ("west", "Western Province")],
    "adm2": [("rulindo", "Rulindo", "north"), ("burera", "Burera", "north"), ("muhanga", "Muhanga", "south"),
             ("gisagara", "Gisagara", "south"), ("kayonza", "Kayonza", "east"), ("gatsibo", "Gatsibo", "east"),
             ("karongi", "Karongi", "west"), ("rubavu", "Rubavu", "west")],
    # village cascades on district (adm4 filtered by adm2); "other" admits a control village not on the list
    "adm4": [(f"{d}_{slug(v)}", v, "", d) for d, vs in VILLAGES.items() for v in vs] + [("other", "Other village (specify)", "", "")],
    "rsp_role": [("farmer", "Farmer"), ("promoter", "Farmer promoter")],
    "kno_tool_aware": [("bxw_app", "BXW App (smartphone)"), ("chatbot", "WhatsApp chatbot"), ("helpline", "845 helpline"),
                      ("none", "None"), ("other", "Other (specify)")],
    "tec_phone_type": [("basic", "Basic phone"), ("feature", "Feature phone"), ("smartphone", "Smartphone")],
    # tec_skill_self is the form's only S26 question, so the scale takes the study's confidence wording
    "s26": [("5", "Very high confidence"), ("4", "High confidence"), ("3", "Moderate confidence"),
            ("2", "Low confidence"), ("1", "Very low or no confidence")],
    "use_pathway": [("self", "I have used the BXW App myself"), ("intermediary", "A farmer promoter used it on my farm"),
                    ("both", "Both")],
    "out_problem_status": [("resolved", "I no longer have BXW problems in my farms"), ("persisting", "I still have BXW problems in my farms"),
                           ("never", "I have never had a problem with BXW")],
    "s28": [("4", "Very willing"), ("3", "Moderately willing"), ("2", "A bit willing"), ("1", "Not interested")],
}
EXTENSION_CHOICES = [
    c("out_attrib_knowledge", "meeting", "Knowledge gained from community meetings"), c("out_attrib_knowledge", "promoter", "Knowledge gained from the farmer promoter"),
    c("out_attrib_knowledge", "bxw_app", "Knowledge gained from the BXW App"), c("out_attrib_knowledge", "other", "Other (specify)"),
    c("out_attrib_incidence", "bxw_app", "BXW reduced as a result of the BXW App guidelines"), c("out_attrib_incidence", "own_knowledge", "BXW reduced because of my own agronomic knowledge and practices"),
    c("out_attrib_incidence", "promoter", "BXW reduced as a result of acting on the farmer promoter's guidelines"), c("out_attrib_incidence", "other", "Other (specify)"),
    c("out_attrib_production", "bxw_app", "Acting on agronomic guidelines learned from the BXW App"), c("out_attrib_production", "fertilizer", "Fertilizers"),
    c("out_attrib_production", "varieties", "Good banana varieties"), c("out_attrib_production", "other", "Other (specify)"),
    c("out_attrib_income", "bxw_app", "Acting on agronomic guidelines learned from the BXW App"), c("out_attrib_income", "external", "External income"),
    c("out_attrib_income", "new_job", "New job"), c("out_attrib_income", "more_banana", "Planted and harvested more banana"), c("out_attrib_income", "other", "Other (specify)"),
    c("fis_food_impact_band", "4", "Very high impact (50% or more increase)"), c("fis_food_impact_band", "3", "High impact (30-50% increase)"),
    c("fis_food_impact_band", "2", "Moderate impact (10-30% increase)"), c("fis_food_impact_band", "1", "Slight impact (less than 10%)"),
    c("fis_food_impact_band", "0", "Little to no impact"),
]

S19_HINT = "Increased → 'Somewhat increased' (4) or 'Greatly increased' (5); decreased → 2 or 1; the same → 3."
EXTENSIONS = {
    "adm_adm4": [r("text", "adm_adm4_oth", "Enumerator: write the name of the village", relevant="${adm_adm4}='other'")],
    "out_problem_status": [
        r("select_multiple out_attrib_knowledge", "out_attrib_knowledge", "What do you think are the reasons for the increase in your knowledge?",
          relevant="${per_knowledge_change}='yes'"),
        r("text", "out_attrib_knowledge_oth", "Specify other reasons", relevant="selected(${out_attrib_knowledge}, 'other')"),
        r("select_one s19", "out_change_incidence", "Within the past 2 years, how would you rate the incidence of BXW disease in your banana farms?",
          hint="Reduced → 'Somewhat decreased' (2); increased → 'Somewhat increased' (4); not changed → 'No change' (3). A farm that has been free of BXW is recorded in the status question above."),
        r("select_multiple out_attrib_incidence", "out_attrib_incidence", "What do you think are the reasons for that decrease in BXW in your farms?",
          relevant="${out_change_incidence}='2' or ${out_change_incidence}='1'"),
        r("text", "out_attrib_incidence_oth", "Specify other reasons", relevant="selected(${out_attrib_incidence}, 'other')"),
        r("select_one s19", "out_change_production", "Within the past 2 years, how would you rate the banana production from your farm?",
          hint=S19_HINT + " 'I am not sure' → don't know (-99)."),
        r("select_multiple out_attrib_production", "out_attrib_production", "What do you think are the reasons for the increase in banana production?",
          relevant="${out_change_production}='4' or ${out_change_production}='5'"),
        r("text", "out_attrib_production_oth", "Specify other reasons", relevant="selected(${out_attrib_production}, 'other')"),
        r("select_one fis_food_impact_band", "fis_food_impact_band",
          "By using the information provided in the BXW App for banana management and BXW control, how would you quantify the net impact on your household food availability?",
          hint="Study extension: the bands do not align with S16 and are kept as asked. Use S16 (out_contrib_pct) in the next round."),
        r("select_one s19", "out_change_income", "Within the past 2 years, to what extent do you think that your household income has changed?",
          hint="Highly increased 5; slightly increased 4; the same 3; slightly decreased 2; highly decreased 1."),
        r("select_multiple out_attrib_income", "out_attrib_income", "What do you think are the reasons for that increase?",
          relevant="${out_change_income}='4' or ${out_change_income}='5'"),
        r("text", "out_attrib_income_oth", "Specify other reasons", relevant="selected(${out_attrib_income}, 'other')"),
    ],
}

RELABEL = {
    "adm_adm1": "Select province", "adm_adm2": "Select district", "adm_adm4": "Select village",
    "adm_consent_script": ("Read: I am calling on behalf of the ICT4BXW project to carry out a study and will ask a few questions that should "
                           "take not more than 10 minutes of your time. Responses will be treated with utmost confidentiality and only be used "
                           "within the project. Personal information will not be shared with any third parties. Participation is highly "
                           "appreciated and you are free to ask any questions about this survey at any time."),
    "adm_consent": "Does the respondent agree to take part?",
    "adm_cati_time_ok": "Does the respondent have about 10 minutes available now?",
    "adm_cati_battery_ok": "Does the respondent's phone have enough battery to complete the call?",
    "adm_study_arm": "Select village's type",
    "rsp_program_id": "ICT4BXW register ID of the farmer / farmer promoter",
    "rsp_name": "Name of the farmer / farmer promoter (first name and family name, spelled correctly)",
    "rsp_sex": "Gender of the farmer / farmer promoter", "rsp_role": "Select farmer's type",
    "rsp_phone1": "Primary phone number of the farmer / farmer promoter",
    "kno_3y": "Have you experienced BXW in any of your farms within the past 2 years (i.e. between 2020 and now)?",
    "kno_tool_aware": "Which smartphone-based tools for the control and prevention of BXW are you aware of?",
    "tec_phone_own": "Do you have your own phone?", "tec_phone_type": "What type of phone do you own?",
    "tec_skill_self": "Comparing your experience before and after using the BXW App, what is your level of confidence with using digital tools to access agronomic information?",
    "exp_registered": "Did you install the BXW App on your phone?",
    "use_ever_own": "Has the BXW App been used on your farm — by yourself, or by a farmer promoter who introduced it to you?",
    "use_pathway": "Who used it?",
    "use_freq": "How often was the BXW App used in the past year?",
    "use_adherence": "Did you follow the steps for BXW control in the BXW App?",
    "use_intent": "Could you indicate your willingness to use the BXW App and other digital tools to monitor BXW in your farm and access extension information on banana?",
    "per_info_sharing": "Usage of the BXW App has improved my ease of sharing knowledge and information with other farmers. Do you agree?",
    "per_knowledge_change": "Relative to your prior knowledge, within the past 2 years, do you think that your knowledge on banana production, BXW control and prevention measures has increased?",
    "per_useful_ext": "Within the past 2 years, how would you rate the value of the BXW monitoring and control information to the availability of food for your household?",
    "out_problem_status": "Based on your last visit to your farm or farms, what do you think is the current status relative to the BXW problem?",
    "cls_enum_comment": "Enumerator: write any comment according to this call",
}
REHINT = {
    "use_freq": "At least once a week → Weekly (5) or more; at least once a month → Monthly (3); once in 3 months → Rarely (2); once a year → Very rarely (1); not used → Never (0).",
    "rsp_phone1": "Omit the country code and start with zero (e.g. 0732901692).",
    "rsp_program_id": "Format BXW-<district code>-<number>, e.g. BXW-RUL-0012. Leave blank only if the farmer is not on the register.",
    "kno_3y": "", "per_useful_ext": "Very useful = very high extent … unuseful = not at all.",
    "adm_adm4": "", "adm_study_arm": "",
}
RELEVANT = {
    "adm_consent_script": "", "adm_consent": "",
    "adm_cati_time_ok": "", "adm_cati_battery_ok": "",
    "adm_adm4": "", "kno_tool_aware_oth": "selected(${kno_tool_aware}, 'other')",
    "tec_phone_type": "${tec_phone_own}='yes'",
    "exp_registered": "${tec_phone_own}='yes'",
    "use_pathway": "${use_ever_own}='yes'", "use_freq": "${use_ever_own}='yes'", "use_adherence": "${use_ever_own}='yes'",
    "per_info_sharing": "${use_ever_own}='yes'",
}
GROUP_LABELS = {"adm": "Call setup and consent", "rsp": "Respondent identification", "kno": "BXW experience and awareness",
                "tec": "Phone access and digital confidence", "exp": "Registration", "use": "Use of the BXW App",
                "per": "Perceptions", "out": "Outcomes and attribution", "cls": "Closing"}
SETTINGS = {"form_title": "ICT4BXW Farmer Impact Survey (built from SSV blocks)", "form_id": "fis_ssv",
            "version": "2026092201", "default_language": "English (en)", "style": "pages"}


def main():
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fis_from_blocks.xlsx")
    assemble_form(ORDER, out, SETTINGS, drop=drop_set(), replace_lists=REPLACE_LISTS, extensions=EXTENSIONS,
                  extension_choices=EXTENSION_CHOICES, relabel=RELABEL, rehint=REHINT, relevant_edits=RELEVANT,
                  group_labels=GROUP_LABELS,
                  set_cols={"adm_mode": {"default": "phone"},
                            "kno_3y": {"name": "kno_problem_seen_2y"},                       # recall window in the name
                            "per_knowledge_change": {"type": "select_one yes_no"},         # S1 short form of the 5-point scale
                            "use_intent": {"type": "select_one s28"},                       # S28 willingness-4
                            "adm_adm2": {"choice_filter": "adm1=${adm_adm1}"},
                            "adm_adm4": {"choice_filter": "adm2=${adm_adm2} or adm2=''"},
                            "rsp_program_id": {"required": "yes"}, "rsp_sex": {"required": "yes"}},
                  move={"rsp_program_id": "rsp_name", "use_freq": "use_pathway", "use_intent": "use_adherence"})


if __name__ == "__main__":
    main()
