#!/usr/bin/env python3
"""Assemble the ICT4BXW Endline Farmer Survey 2023 (Rwanda, in-person
interview; vocabulary source code EF1) from the Question Library blocks.

The source form (Kinyarwanda, on Ona) is administered by RAB/IITA staff or by
farmer promoters, and interviews either a banana farmer or a farmer promoter:

  * farmers: BXW awareness, the digital tools they know (BXW App, WhatsApp
    chatbot, the 845 line / *845#), registration and the promoter's app visit,
    what they learned and applied, trust in the promoter, phone access and
    use, perceived impacts and contribution bands, frequency of use and the
    reasons for not using, benefits, and which tool they rate best;
  * farmer promoters: telling other promoters about the tools, then, per tool,
    their confidence explaining it, how many farmers they registered, whether
    they diagnosed with it, how often they use it, why not, and what would
    increase its use; smartphone skills and barriers, and the same impact and
    comparison questions as farmers;
  * everyone: banana income, other income sources and shares, weekly
    expenditure, and the 500 RWF airtime thank-you.

How the source maps onto the vocabulary:

  * one form, role-routed: every question is relevant to farmers, promoters
    or both (rsp_role). A question both groups answer is asked once, so it
    lands in one column;
  * the promoter's per-tool questions (asked once for the BXW App, once for
    WhatsApp, once for the 845 line) are one repeat, use_by_tool, with three
    fixed instances. Inside it, per_selfconf_explain, use_ever_others and
    nds_scaleup_rec keep their vocabulary names; the rest are tl_* fields;
  * a vocabulary variable asked for a second tool, domain or product gets a
    suffix (kno_tool_functions_845, out_impact_production_845,
    out_contrib_pct_nutrition, eco_rev_product_12m_beer); the recall window
    is in the name where the source differs (kno_shared_*_3y);
  * questions the vocabulary has no variable for are study extensions with
    the ef1_ prefix.

Recodes against the source: trust change is asked on the full S7 scale (the
source offered three points); "don't remember" amounts are -99, not 999.
Labels are English; add a label::Kinyarwanda (rw) column before fieldwork.

Output: ef1_from_blocks.xlsx   (validate: xls2xform ef1_from_blocks.xlsx /tmp/t.xml)
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from ssvlib import CODES, c, load_block, r  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
ORDER = ["01_ssv_adm", "02_ssv_rsp", "05_ssv_kno", "06_ssv_exp", "09_ssv_out", "08_ssv_per", "04_ssv_tec",
         "07_ssv_use", "10_ssv_cmp", "11_ssv_eco", "13_ssv_cls"]
STRUCTURAL = {"begin_group", "end_group", "begin_repeat", "end_repeat"}
F, P = "${rsp_role}='farmer'", "${rsp_role}='promoter'"
NONNEG = (f"{CODES} or . >= 0", "0 or more, or -97 / -98 / -99")

# Block questions kept, and who answers them: F farmers, P promoters, B both.
KEEP = {
    "adm_enum_id": "B", "adm_enum_id_oth": "B", "adm_mode": "B", "adm_consent_script": "B", "adm_consent": "B",
    "adm_consent_undstd": "B", "adm_consent_reexplain": "B", "adm_consent_decline": "B", "adm_end_declined": "B",
    "adm_eligible": "B", "adm_eligible_end": "B", "adm_adm1": "B", "adm_adm2": "B", "adm_adm3": "B", "adm_adm4": "B",
    "adm_gps": "B",
    "rsp_role": "B", "rsp_name": "B", "rsp_phone1": "B", "rsp_prior_contact": "B", "rsp_sex": "B",
    "kno_3y": "F", "kno_symptoms": "F", "kno_symptoms_oth": "F", "kno_shared_symptoms_12m": "F",
    "kno_shared_control_12m": "F", "kno_tool_aware": "F", "kno_tool_aware_oth": "F", "kno_info_source": "B",
    "kno_info_source_oth": "B", "kno_tool_functions": "F", "kno_tool_functions_oth": "F",
    "exp_registered": "F", "exp_reg_place": "F", "exp_reg_place_oth": "F", "exp_visited": "F", "exp_accompanied": "F",
    "exp_session_problems": "F", "exp_session_problems_oth": "F", "exp_visit_farms": "F", "exp_visit_times": "F",
    "exp_info_received": "F", "exp_info_received_oth": "F",
    "out_new_learned": "F", "out_new_learned_oth": "F", "out_practice_control": "F", "out_practice_control_oth": "F",
    "out_impact_production": "B", "out_impact_othercrops": "F", "out_impact_food": "B", "out_contrib_pct": "F",
    "per_conf_advice": "F", "per_trust_change": "F", "per_trust_role": "F", "per_rel_change": "F",
    "per_channel_role": "B", "per_useful_ext": "P", "per_info_sharing": "P", "per_knowledge_change": "P",
    "tec_phone_own": "F", "tec_phone_access": "F", "tec_phone_type": "F", "tec_skill_self": "P",
    "use_purpose_field": "F", "use_purpose_field_oth": "F", "use_purpose_general": "B", "use_purpose_general_oth": "B",
    "use_intent": "F", "use_freq": "F", "use_nonuse_reason": "F", "use_nonuse_reason_oth": "F",
    "use_barrier_device": "P", "use_supported_n": "P",
    "cmp_most_important": "B", "cmp_easiest": "B", "cmp_most_communicable": "B", "cmp_recommend": "P",
    "eco_rev_product_12m": "B", "eco_income_nonfarm": "B", "eco_income_sources": "B", "eco_income_sources_oth": "B",
    "eco_share_ag_12m": "B", "eco_share_nonag_12m": "B", "eco_expenditure_1w": "B",
    "cls_incentive_script": "B", "cls_enum_comment": "B",
}
ROLE = {"F": F, "P": P, "B": ""}

TOOLS = [("bxw_app", "BXW App"), ("chatbot", "WhatsApp chatbot"), ("ussd_845", "845 line (call 845 or dial *845#)")]
TOOL_LIST = [(code, label) for code, label in TOOLS] + [("none", "None that I know"), ("other", "Other (specify)")]


def by_position(values):
    expr = f"'{values[-1]}'"
    for i in range(len(values) - 2, -1, -1):
        expr = f"if(position(..) = {i + 1}, '{values[i]}', {expr})"
    return expr


APP = "${tl_tool}!='ussd_845'"          # registration, diagnosis and scale-up questions: the two apps only
LINE = "${tl_tool}!='chatbot'"          # explaining to other promoters: BXW App and the 845 line (source section II.A)
LOW_USE = "${tl_use_freq}='0' or ${tl_use_freq}='1' or ${tl_use_freq}='2'"
USE_BY_TOOL = [
    r("note", "use_by_tool_intro", "The next questions are asked once for each tool: the BXW App, the WhatsApp chatbot and the 845 line.",
      relevant=P),
    r("begin_repeat", "use_by_tool", "Your use of each tool", rcount=str(len(TOOLS)), relevant=P),
    r("calculate", "tl_tool", calc=by_position([t for t, _ in TOOLS])),
    r("calculate", "tl_tool_label", calc=by_position([lbl for _, lbl in TOOLS])),
    r("note", "tl_tool_note", "**${tl_tool_label}**"),
    r("integer", "per_selfconf_explain", "From 0 to 5 (5 is highest), how confident were you when explaining how to use the ${tl_tool_label}?",
      relevant=LINE, constraint=f"{CODES} or (. >= 0 and . <= 5)", cmsg="0-5, or -97 / -98 / -99"),
    r("integer", "tl_rate_explain_peers", "From 0 to 5, how would you rate yourself at explaining the ${tl_tool_label} to other farmer promoters?",
      relevant=LINE, constraint=f"{CODES} or (. >= 0 and . <= 5)", cmsg="0-5, or -97 / -98 / -99"),
    r("select_one yes_no", "tl_contact_increase", "Do you think the ${tl_tool_label} has increased your contact with different people and "
      "helped you share knowledge on BXW with them?", relevant=LINE),
    r("select_multiple tl_contact_who", "tl_contact_who", "With whom has your contact increased?", relevant="${tl_contact_increase}='yes'"),
    r("text", "tl_contact_who_oth", "Other (specify)", relevant="selected(${tl_contact_who}, 'other')"),
    r("integer", "tl_farmers_registered", "On average, how many farmers have you registered using the ${tl_tool_label}?",
      relevant=APP, constraint=NONNEG[0], cmsg=NONNEG[1]),
    r("integer", "tl_rate_explain_farmers", "From 0 to 5, how would you rate yourself at explaining the ${tl_tool_label} and how it works to farmers?",
      relevant=APP, constraint=f"{CODES} or (. >= 0 and . <= 5)", cmsg="0-5, or -97 / -98 / -99"),
    r("select_multiple tl_skill_gap", "tl_skill_gap", "Where do you need to improve your skills to use the ${tl_tool_label} better?", relevant=APP),
    r("text", "tl_skill_gap_oth", "Other (specify)", relevant="selected(${tl_skill_gap}, 'other')"),
    r("select_one yes_no", "use_ever_others", "Have you diagnosed BXW in at least one farmer's banana field using the ${tl_tool_label}?", relevant=APP),
    r("select_one s9", "tl_use_freq", "Since you got the ${tl_tool_label} on your smartphone, how often do you use it?", relevant=APP),
    r("select_multiple use_nonuse_reason", "tl_nonuse_reason", "Why do you not use the ${tl_tool_label}, or use it so rarely?",
      relevant=f"{APP} and ({LOW_USE})"),
    r("text", "tl_nonuse_reason_oth", "Other (specify)", relevant="selected(${tl_nonuse_reason}, 'other')"),
    r("select_one s7", "tl_selfconf_change", "How has the ${tl_tool_label} changed your confidence when advising farmers?", relevant=APP),
    r("select_multiple nds_scaleup_rec", "nds_scaleup_rec", "What could be done to increase the use of the ${tl_tool_label} by farmer "
      "promoters across the country?", relevant=APP),
    r("text", "nds_scaleup_rec_oth", "Other (specify)", relevant="selected(${nds_scaleup_rec}, 'other')"),
    r("end_repeat", "use_by_tool"),
]

EXTENSIONS = {
    "adm_adm4": [r("text", "adm_adm5", "Village", required="yes")],
    "rsp_phone1": [r("text", "ef1_promoter_name", "Name of the farmer promoter who serves this farmer", relevant=F),
                   r("text", "ef1_promoter_phone", "Phone number of that farmer promoter", hint="Start with 0, e.g. 0732901692.",
                     relevant=F, constraint="regex(., '^0[0-9]{9}$')", cmsg="10 digits starting with 0")],
    "kno_tool_functions_oth": [
        r("select_multiple kno_tool_functions", "kno_tool_functions_845", "Which uses of the 845 line (call 845 or dial *845#) do you know?",
          relevant=f"{F} and selected(${{kno_tool_aware}}, 'ussd_845')"),
        r("text", "kno_tool_functions_845_oth", "Other (specify)", relevant="selected(${kno_tool_functions_845}, 'other')")],
    "out_impact_production": [
        r("select_one s4", "out_impact_production_845", "To what extent does the 845 line (call 845 or dial *845#) benefit your banana production and food?",
          relevant=F)],
    "out_impact_othercrops": [
        r("select_one s4", "ef1_impact_food_more", "To what extent do the digital tools help increase the food your household has?",
          hint="Farmers: the BXW App. Promoters: all the tools (BXW App, WhatsApp, 845).")],
    "out_contrib_pct": [
        r("select_one s16", "out_contrib_pct_nutrition", "Out of 100, how much has the BXW App contributed to good nutrition in your household?",
          relevant=F)],
    "per_rel_change": [
        r("select_multiple kno_tool_aware", "ef1_info_sharing_tools", "Which of these tools do you think make it easier for farmers to share "
          "information? (read all, select all that apply)", relevant=F),
        r("select_multiple kno_tool_aware", "ef1_recommend_tools", "Which tools would you encourage other farmers with a smartphone to use to "
          "control and prevent BXW?", relevant=F)],
    "use_nonuse_reason_oth": [
        r("select_multiple ef1_benefit", "ef1_tool_benefits", "In general, what are the benefits of the digital tools that you know of?",
          hint="Promoters: answer as a farmer like yourself."),
        r("text", "ef1_tool_benefits_oth", "Other (specify)", relevant="selected(${ef1_tool_benefits}, 'other')")],
    "use_barrier_device": [r("text", "use_barrier_device_oth", "Other (specify)", relevant="selected(${use_barrier_device}, 'other')")],
    "per_knowledge_change": [
        r("select_one s2", "ef1_train_ability", "Has your ability to train or teach other farmer promoters increased because of the "
          "project's training?", relevant=P)],
    "use_supported_n": USE_BY_TOOL,
    "eco_rev_product_12m": [
        r("decimal", "eco_rev_product_12m_beer", "In the past 12 months, about how much did you earn from selling beer banana (for juice and beer)?",
          hint="Rwandan francs. 0 if none sold; -99 if the respondent does not remember.", constraint=NONNEG[0], cmsg=NONNEG[1])],
}
# promoter section A opens with whether they told promoters outside the project about the tools
PROMOTER_A = [
    r("select_one yes_no", "ef1_told_peers", "Have you told other farmer promoters who do not work with the BXW project about the digital "
      "tools you learned about through the project?", relevant=P),
    r("select_multiple kno_tool_aware", "ef1_told_peers_tools", "Which tools did you tell them about?", relevant="${ef1_told_peers}='yes'"),
]
EXTENSIONS["kno_tool_aware_oth"] = PROMOTER_A

REPLACE_LISTS = {
    "enumerators": [("rab_mwizerwa", "Charles Mwizerwa (RAB/IITA)"), ("rab_kayumba", "Alfred Kayumba (RAB/IITA)"),
                    ("rab_jmv", "Jean Marie Vianney (RAB/IITA)"), ("rab_karangwa", "Frank Karangwa (RAB/IITA)")]
                   + [(f"fp{i:02d}", f"{n} (farmer promoter)") for i, n in enumerate([
                       "Banguwiha Justin", "Baseke Elias", "Basomingera Joasi", "Batamuriza Rosette", "Bavumiragiye Martin",
                       "Bayavuge Jean Bosco", "Dusabemariya Gorette", "Gafurama Innocent", "Habumukiza Vedaste", "Hafashimana Cyriaque",
                       "Hakizimana Etienne", "Havugimana Emmanuel", "Kambanda Jean Bosco", "Kwezi Azarias", "Kwizera Jean de Dieu",
                       "Manizabayo Jean de Dieu", "Mateso Landouard", "Mazimpaka Trojani", "Mujawingoma Alexie", "Mukabugingo Immaculee",
                       "Mukagahutu Claudine", "Mukagasana Odette", "Mukagatare Verda", "Mukakarekezi Epipanie", "Mukamazera Jacqueline",
                       "Mukamfizi Alodia", "Mukangoboka Marcelline", "Mukankusi Aloysie", "Mukeshimana Violette", "Mukeshimana Theodosie",
                       "Munyaneza Alyse", "Munyehirwe Lambert", "Murekatete Cloudine", "Musabyimana Verena", "Mutungirehe Helene",
                       "Mutuyimana Rachel", "Mwizerwa Charles", "Namahoro Olive", "Ndagijimana Faustin", "Ngendahimana Jean Damasce",
                       "Ngirababyeyi Theoneste", "Niyigena Edith", "Niyonsaba Theresie", "Niyonzima Theobald", "Nkundabagenzi Emmanuel",
                       "Nsengiyumva Etienne", "Nshimiyimana Emmanuel", "Nshimiyingabo Abdance", "Ntamabyariro Elisee", "Nyandwi Immaculee",
                       "Nyiraneza Marie", "Nyirimana Julien", "Nzabonimpa Andre", "Nzamenyimana John", "Nzanywayimana Jean Marie Vianney",
                       "Ruvugabigwi Nicodem", "Rwenzo Jean Claude", "Siborurema Jean Bosco", "Sinibagiwe Innocent", "Turatoye Felicien",
                       "Twagiramungu Nasson", "Uwambajimana Violette", "Uwibambe Marie", "Uwimana Cecile", "Uwineza Francine",
                       "Uwitonze Epiphanie", "Uwizeyimana Anysie"], 1)]
                   + [("other", "Other RAB staff or promoter (specify)")],
    "adm1": [("north", "Northern Province"), ("south", "Southern Province"), ("east", "Eastern Province"), ("west", "Western Province")],
    "rsp_role": [("farmer", "Farmer"), ("promoter", "Farmer promoter")],
    "kno_symptoms": [("fruit_browning", "Fruits turn dark yellow (black inside)"), ("leaf_wilt", "Yellowing and withering of leaves"),
                     ("ooze", "Yellow ooze"), ("fruit_discolour", "Discoloration of fruits"), ("early_ripening", "Premature ripening"),
                     ("bud_rot", "Male bud rots and dries"), ("other", "Other (specify)")],
    "kno_tool_aware": TOOL_LIST,
    "kno_info_source": [("print", "In print"), ("radio", "On the radio"), ("tv", "On television"), ("radio_drama", "In a radio drama"),
                        ("none", "Nowhere"), ("other", "Elsewhere (specify)")],
    "kno_tool_functions": [("agronomy", "Advice on good banana growing"), ("register", "Registering banana farmers"),
                           ("diagnose", "Diagnosing BXW"), ("reference", "Information on BXW (photos, videos, text)"),
                           ("ivr", "BXW lessons (call 845 or dial *845#)"), ("call_train", "Training by a phone call"),
                           ("sms_tips", "SMS on good practices from 845"), ("sms_alert", "SMS alerts from 845"),
                           ("other", "Other (specify)")],
    "exp_reg_place": [("phone", "By phone"), ("home", "At home"), ("farm", "In the field"), ("meeting", "At a village meeting"),
                      ("other", "Somewhere else (specify)")],
    "exp_session_problems": [("no_screen", "The promoter did not show me what was on the smartphone"), ("no_video", "I could not watch the video well"),
                             ("video_hard", "I did not understand what the video taught"), ("screen", "The phone screen was small"),
                             ("no_pictures", "I saw no pictures"), ("pics_blur", "The pictures were not clear"),
                             ("not_read", "The promoter did not read the text in the app to me"),
                             ("not_shown", "The promoter did not show me the screen properly"), ("time", "It took a long time"),
                             ("language", "English words appeared"), ("stuck", "The phone froze"), ("none", "We had no problem"),
                             ("other", "Other (specify)")],
    "exp_info_received": [("project", "Purpose of the BXW project"), ("app", "Purpose of the BXW App"), ("symptoms", "BXW symptoms"),
                          ("control", "How to control BXW"), ("prevention", "How to prevent BXW"),
                          ("agronomy", "Advice on modern banana farming"), ("own_farm_bxw", "That there is BXW in our plantation"),
                          ("village_bxw", "That farmers in the village have BXW in their plantation"), ("other", "Other (specify)")],
    "out_new_learned": [("debud", "Removing the male bud with a forked stick"), ("tool_fire", "Passing tools through fire for at least 30 seconds"),
                        ("tool_jik", "Disinfecting tools with Jik"), ("sdsr", "Single diseased stem removal"),
                        ("none", "I learned nothing new"), ("other", "Other (specify)")],
    "out_practice_control": [("debud", "Removing the male bud with a forked stick"), ("tool_fire", "Passing tools through fire"),
                             ("tool_jik", "Disinfecting tools with Jik"), ("sdsr", "Single diseased stem removal"),
                             ("none", "None"), ("other", "Other (specify)")],
    "tec_phone_type": [("basic", "Basic phone"), ("smartphone", "Smartphone")],
    "use_purpose_field": [("call_promoter", "Call the farmer promoter for advice"), ("call_agro", "Call the sector agronomist for advice"),
                          ("order_fert", "Order fertilizer (e.g. subsidised inputs)"), ("diagnose", "Diagnose BXW"),
                          ("market", "Look for market information for my produce"), ("warn_nbrs", "Call neighbours to warn them of banana disease such as BXW"),
                          ("ussd_845", "Call 845 or dial *845# for farming information"), ("none", "I do not use a phone in the banana field"),
                          ("other", "Other (specify)")],
    "use_purpose_general": [("call", "Making calls"), ("receive", "Receiving calls"), ("sms", "Sending SMS"), ("whatsapp", "Using WhatsApp"),
                            ("facebook", "Using Facebook"), ("internet", "Using the internet"), ("bxw_app", "Using the BXW App"),
                            ("radio", "Listening to the radio"), ("video", "Watching videos on YouTube or the internet"),
                            ("ussd_845", "Calling 845 or dialling *845# for farming information"), ("other", "Other (specify)")],
    "use_nonuse_reason": [("skill", "I do not know how to use the tool"), ("busy", "I am busy with other work"), ("illness", "Illness"),
                          ("phone_broken", "The phone broke down"), ("phone_stolen", "The phone was stolen"), ("no_smartphone", "I have no smartphone"),
                          ("charger", "The charger broke"), ("app_fault", "The BXW App does not work well"), ("no_transport", "No transport allowance"),
                          ("slow_internet", "Slow internet connection"), ("old_age", "Old age"), ("no_agronomist", "No help when we go to see the agronomist"),
                          ("no_benefit", "I see no benefit in working for this project"), ("distance", "Long distance from the village to the sector"),
                          ("low_skill", "I have little knowledge for this work"), ("refuse_app", "Farmers did not accept the tool"),
                          ("refuse_visit", "Farmers refuse my visits"), ("no_allowance", "No allowance for the time spent diagnosing"),
                          ("prefer_not", "I prefer not to use the tool"), ("unaware_app", "I do not know the BXW App"),
                          ("app_how", "I do not know how the BXW App is used"), ("unaware_wa", "I do not know WhatsApp"),
                          ("wa_how", "I do not know how WhatsApp is used"), ("data_cost", "Airtime or data bundles are expensive"),
                          ("other", "Other (specify)")],
    "use_barrier_device": [("language", "Phone operating language"), ("font", "Font size on the screen (hard to read)"),
                           ("apps", "Telling the smartphone's apps apart"), ("fragile", "Fear of breaking the phone"),
                           ("repair_cost", "High repair cost"), ("freezes", "The phone freezes"), ("none", "No problem"),
                           ("other", "Other (specify)")],
    "cmp_most_important": TOOL_LIST, "cmp_easiest": TOOL_LIST, "cmp_most_communicable": TOOL_LIST,
    "eco_income_sources": [("farm_labour", "Working on other people's farms"), ("nonfarm_job", "Non-farm employment"),
                           ("local_trade", "Work in a nearby business"), ("own_business", "Own business"), ("remittances", "Remittances"),
                           ("government", "Government or public-institution job"), ("rent_land", "Renting out land"),
                           ("rent_assets", "Renting out equipment or animals"), ("other", "Other (specify)")],
}

EXTENSION_CHOICES = (
    [c("tl_contact_who", n, lbl) for n, lbl in [
        ("sector_agro", "Sector agronomist"), ("promoters", "Farmer promoters"), ("farmers", "Farmers"),
        ("district_agro", "District agronomist"), ("rab", "RAB staff"), ("iita", "IITA staff"), ("other", "Others (specify)")]]
    + [c("tl_skill_gap", n, lbl) for n, lbl in [
        ("symptoms", "Explaining BXW symptoms"), ("diagnose", "Diagnosing BXW with the tool"), ("register", "Registering farmers"),
        ("agronomy", "Explaining good banana husbandry"), ("smartphone", "Using a smartphone"), ("navigation", "Finding my way in the tool"),
        ("none", "Nothing to improve"), ("other", "Other (specify)")]]
    + [c("nds_scaleup_rec", n, lbl) for n, lbl in [
        ("train_new", "Train farmer promoters who do not work with the project"), ("refresher", "Organise refresher training on the tool"),
        ("smartphones", "Give smartphones to new farmer promoters"), ("transport", "Pay the transport allowance as promised"),
        ("agronomists", "Agronomists should be available to help us"), ("fix_bugs", "Reduce changes and errors in the tool"),
        ("follow_up", "Visit and follow up farmer promoters with the support they need"),
        ("equipment", "Give farmer promoters equipment (e.g. boots)"), ("other", "Other (specify)")]]
    + [c("ef1_benefit", n, lbl) for n, lbl in [
        ("role_protect", "They make me feel I have a role in protecting banana from disease"), ("yield_banana", "They increase my banana yield"),
        ("yield_other", "They increase the yield of my other crops"), ("easier_care", "They make it easier to look after my banana"),
        ("work_better", "They help me do my work well"), ("time", "They help me use my time well when advising on BXW"),
        ("know_bxw", "They help me know BXW well"), ("timely_control", "They help me control and prevent BXW in time"),
        ("other", "Other (specify)")]]
    + [c("s2", "2", "Yes"), c("s2", "1", "Maybe"), c("s2", "0", "No")]
)

RELABEL = {
    "adm_enum_id": "Interviewer: select your name",
    "adm_consent_script": ("Read: My name is [your name] and I work with the ICT4BXW project fighting banana Xanthomonas wilt (BXW). I would "
                           "like to have a short conversation with you, under 30 minutes, about banana farming and controlling BXW with "
                           "digital tools. What you tell us is confidential and used only within this project. Your identity will not be "
                           "published. Your participation is valuable and you may ask a question at any time."),
    "adm_eligible": "Is the respondent a banana farmer or a farmer promoter in the ICT4BXW project area?",
    "adm_adm1": "Province", "adm_adm2": "District", "adm_adm3": "Sector", "adm_adm4": "Cell",
    "adm_gps": "Record the location of the interview",
    "rsp_role": "Who are you interviewing?",
    "rsp_name": "Respondent's full name (both names, spelled correctly)",
    "rsp_phone1": "Respondent's phone number",
    "rsp_prior_contact": "Were you, or a member of your household, interviewed about BXW in the 2018 survey by RAB staff?",
    "rsp_sex": "Respondent's sex",
    "kno_3y": "Have you seen BXW in your banana plantation in the past 3 years?",
    "kno_symptoms": "Please tell us all the BXW symptoms you know (do not read the options)",
    "kno_shared_symptoms_12m": "In the past 3 years, has anyone told you about the symptoms of BXW?",
    "kno_shared_control_12m": "In the past 3 years, has anyone told you about controlling BXW?",
    "kno_tool_aware": "Which digital tools that teach farmers about BXW do you know?",
    "kno_info_source": "Where did you hear about the BXW App, the WhatsApp chatbot, the 845 line or the BXW project?",
    "kno_tool_functions": "Which uses of the BXW App do you know?",
    "exp_registered": "Have you been registered in the BXW App?",
    "exp_reg_place": "Where were you registered?",
    "exp_visited": "Has a farmer promoter visited your banana plantation to check for BXW using the BXW App?",
    "exp_accompanied": "When the promoter checked for BXW, was he or she accompanied in the plantation by a member of your household?",
    "exp_session_problems": "What problems did you meet when the promoter checked for BXW using the BXW App?",
    "exp_visit_farms": "In how many of your fields did the promoter check for BXW?",
    "exp_visit_times": "How many times has the promoter visited you to check for BXW using the BXW App?",
    "exp_info_received": "When the promoter visited, what information did he or she give you?",
    "out_new_learned": "While you were with the promoter using the BXW App, what NEW ways of controlling and preventing BXW did you learn?",
    "out_practice_control": "Of the new ways you learned, which have you put into practice in your banana plantation?",
    "out_impact_production": "To what extent do the digital tools benefit your banana production?",
    "out_impact_othercrops": "To what extent has BXW control contributed to the production of your other crops?",
    "out_impact_food": "To what extent do the digital tools help make food available in your household?",
    "out_contrib_pct": "Out of 100, how much has the BXW App contributed to making food available in your household?",
    "per_conf_advice": "How confident do you feel asking the farmer promoter for advice on banana farming, disease prevention and care?",
    "per_trust_change": "Compared with before the promoter had the BXW App, how confident do you feel now asking him or her for advice?",
    "per_trust_role": "How much has the BXW App affected your trust in the advice you get from the promoter?",
    "per_rel_change": "From your experience, what effect has the BXW App had on your relationship with farmer promoters?",
    "per_channel_role": "Do you agree that the phone helps deliver reliable agricultural advice?",
    "per_useful_ext": "As a farmer promoter, how useful is the phone to you?",
    "per_info_sharing": "Do you agree that phone tools (e.g. the BXW App or WhatsApp) have made it easier to share information with other farmers?",
    "per_knowledge_change": "Compared with before you used the project's digital tools, how much do you know about using digital technology now?",
    "tec_phone_own": "Do you have your own phone?",
    "tec_phone_access": "If not, can you use a phone when you need one (at home, from neighbours or elsewhere)?",
    "tec_phone_type": "What type of phone do you have, or can you use?",
    "tec_skill_self": "How would you rate your own ability to use a smartphone?",
    "use_purpose_field": "What do you use the phone for while you are in the banana plantation?",
    "use_purpose_general": "What do you use your smartphone for in general?",
    "use_intent": "Do you use the BXW App, or do you plan to use it?",
    "use_freq": "Since you learned about the digital tools for BXW, how often do you use them?",
    "use_nonuse_reason": "Why do you not use the digital tools, or use them so rarely?",
    "use_barrier_device": "What are the 3 biggest problems you face when using a smartphone? (select at most 3)",
    "use_supported_n": "How many farmer promoters not working with the BXW project have you told how to use the BXW App?",
    "cmp_most_important": "Overall, which digital tool did you find MOST IMPORTANT?",
    "cmp_easiest": "Which digital tool did you find EASIEST TO USE?",
    "cmp_most_communicable": "Which digital tool did you find EASIEST TO UNDERSTAND AND EXPLAIN to others?",
    "cmp_recommend": "Would you tell other farmer promoters (e.g. those with a smartphone) about the BXW App so they can control and prevent BXW?",
    "eco_rev_product_12m": "In the past 12 months, about how much did you earn from selling cooking and dessert banana?",
    "eco_income_nonfarm": "Do you have income from sources other than selling crop and livestock produce?",
    "eco_income_sources": "What are those other income sources?",
    "eco_share_ag_12m": "In the past 12 months, what share of all your income came from farming and livestock?",
    "eco_share_nonag_12m": "In the past 12 months, what share of all your income did NOT come from farming and livestock?",
    "eco_expenditure_1w": "In the past 12 months, how much did your household spend in one week, on average?",
    "cls_incentive_script": "Read: Thank you very much for your time. You will receive 500 RWF by mobile money as a thank-you for talking with us.",
    "cls_enum_comment": "Interviewer: any comment on the interview?",
}
REHINT = {
    "adm_enum_id": "RAB/IITA staff and farmer promoters both interview.", "adm_consent_script": "",
    "adm_adm2": "Type the name until a Rwanda gazetteer cascade is loaded.", "adm_adm3": "Type the name.", "adm_adm4": "Type the name.",
    "rsp_phone1": "Start with 0, e.g. 0732901692.",
    "rsp_prior_contact": "If not, ask whether anyone in the household was interviewed in 2018.",
    "kno_info_source": "", "use_freq": "BXW App, WhatsApp, or the 845 line. Daily, how many days a week, how many a month ...",
    "eco_rev_product_12m": "Rwandan francs. 0 if none sold; -99 if the respondent does not remember.",
    "eco_share_ag_12m": "", "eco_share_nonag_12m": "", "eco_expenditure_1w": "Rwandan francs.",
    "out_impact_othercrops": "Leave blank if the respondent grows no other crops.",
    "out_contrib_pct": "Think of the advice in the BXW App on good banana husbandry and BXW control that you applied.",
    "per_trust_change": "Asked on the full 5-point scale (the source offered three points).",
}
RELEVANT = {
    "adm_consent_script": "", "adm_consent": "", "adm_gps": "",
    "kno_symptoms_oth": "selected(${kno_symptoms}, 'other')", "kno_tool_aware_oth": "selected(${kno_tool_aware}, 'other')",
    "kno_info_source_oth": "selected(${kno_info_source}, 'other')",
    "kno_tool_functions": "selected(${kno_tool_aware}, 'bxw_app')", "kno_tool_functions_oth": "selected(${kno_tool_functions}, 'other')",
    "exp_reg_place": "${exp_registered}='yes'", "exp_reg_place_oth": "${exp_reg_place}='other'",
    "exp_accompanied": "${exp_visited}='yes'", "exp_session_problems": "${exp_visited}='yes'",
    "exp_session_problems_oth": "selected(${exp_session_problems}, 'other')",
    "exp_visit_farms": "${exp_visited}='yes'", "exp_visit_times": "${exp_visited}='yes'", "exp_info_received": "${exp_visited}='yes'",
    "exp_info_received_oth": "selected(${exp_info_received}, 'other')",
    "out_new_learned": "${exp_visited}='yes'", "out_new_learned_oth": "selected(${out_new_learned}, 'other')",
    "out_practice_control": "${exp_visited}='yes' and not(selected(${out_new_learned}, 'none'))",
    "out_practice_control_oth": "selected(${out_practice_control}, 'other')",
    "tec_phone_access": "${tec_phone_own}='no'",
    "tec_phone_type": "${tec_phone_own}='yes' or ${tec_phone_access}='yes'",
    "use_purpose_general": f"({F} and ${{tec_phone_type}}='smartphone') or {P}",
    "use_purpose_field_oth": "selected(${use_purpose_field}, 'other')",
    "use_purpose_general_oth": "selected(${use_purpose_general}, 'other')",
    "use_nonuse_reason": "${use_freq}='0' or ${use_freq}='1' or ${use_freq}='2'",
    "use_nonuse_reason_oth": "selected(${use_nonuse_reason}, 'other')",
    "use_supported_n": "${ef1_told_peers}='yes'",
    "eco_income_sources": "${eco_income_nonfarm}='yes'", "eco_income_sources_oth": "selected(${eco_income_sources}, 'other')",
}
GROUP_LABELS = {"adm": "Interviewer, consent and location", "rsp": "Respondent", "kno": "Knowledge of BXW and the digital tools",
                "exp": "Farmers: registration and the promoter's visit", "out": "What changed",
                "per": "Trust, confidence and views", "tec": "Phone access and skills", "use": "Use of the digital tools",
                "cmp": "Comparing the tools", "eco": "Income and spending", "cls": "Closing"}
SETTINGS = {"form_title": "ICT4BXW Endline Farmer Survey 2023 (built from SSV blocks)", "form_id": "ef1_ssv",
            "version": "2026100501", "default_language": "English (en)", "style": "pages"}


def role_relevance():
    """AND each kept block question's relevance with its role condition."""
    edits = {}
    for stem in ORDER:
        for row in load_block(stem)[0]:
            name = row[1]
            if name in KEEP and ROLE[KEEP[name]]:
                base = RELEVANT.get(name, row[5])
                edits[name] = f"({base}) and {ROLE[KEEP[name]]}" if base else ROLE[KEEP[name]]
    return {**RELEVANT, **edits}


def drop_set():
    return {row[1] for stem in ORDER for row in load_block(stem)[0] if row[0] not in STRUCTURAL and row[1] not in KEEP}


def main():
    from ssvlib import assemble_form
    out = os.path.join(HERE, "ef1_from_blocks.xlsx")
    assemble_form(ORDER, out, SETTINGS, drop=drop_set(), replace_lists=REPLACE_LISTS, extensions=EXTENSIONS,
                  extension_choices=EXTENSION_CHOICES, relabel=RELABEL, rehint=REHINT, relevant_edits=role_relevance(),
                  group_labels=GROUP_LABELS,
                  set_cols={"adm_mode": {"default": "in_person"}, "rsp_role": {"required": "yes"},
                            "adm_adm2": {"type": "text", "choice_filter": ""}, "adm_adm3": {"type": "text", "choice_filter": ""},
                            "adm_adm4": {"type": "text", "choice_filter": ""},
                            "kno_shared_symptoms_12m": {"name": "kno_shared_symptoms_3y"},
                            "kno_shared_control_12m": {"name": "kno_shared_control_3y"},
                            "use_barrier_device": {"constraint": "count-selected(.) <= 3",
                                                   "constraint_message::English (en)": "Select at most 3"}},
                  move={"rsp_role": "rsp", "kno_info_source": "ef1_told_peers_tools", "kno_info_source_oth": "kno_info_source",
                        "exp_visit_farms": "exp_session_problems_oth", "exp_visit_times": "exp_visit_farms",
                        "out_practice_control": "out_new_learned_oth", "out_practice_control_oth": "out_practice_control",
                        "use_intent": "use_purpose_general_oth", "use_freq": "use_intent"})


if __name__ == "__main__":
    main()
