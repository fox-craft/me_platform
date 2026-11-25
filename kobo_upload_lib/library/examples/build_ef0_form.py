#!/usr/bin/env python3
"""Assemble the first ICT4BXW Endline Farmer Survey (Rwanda, phone interview;
vocabulary source code EF0) from the Question Library blocks.

The source form (English, on Ona) is the earliest of the three endline
surveys. Four enumerators call either a banana farmer or a farmer promoter in
eight districts:

  * farmers: whether BXW was seen in the past year, awareness and uses of the
    BXW App, BXW symptoms, sharing what they know, registration and the
    promoter's app visit, what they learned and applied, how comfortable they
    are contacting the promoter, phone ownership and use, perceived usefulness,
    impact on food, and what makes the app important;
  * farmer promoters: telling promoters outside the project about the app,
    confidence explaining it, registering farmers and diagnosing with it,
    frequency of use and the reasons for low use, recommendations to broaden
    its use, smartphone skills and barriers, and the same perception questions
    as farmers;
  * everyone: a 500 RWF voucher as thanks.

How the source maps onto the vocabulary (the pattern of EF1, which grew out
of this form):

  * one form, role-routed on rsp_role: each kept block question is relevant to
    farmers (F), promoters (P) or both (B), and a question both groups answer
    is asked once so it lands in one column;
  * the source asks "are you aware of the BXW App?" as yes/no; it is
    kno_tool_aware with the app and "none" as the only options, so the column
    lines up with EF1 and EF2;
  * the farmer's 5-band food-impact question is out_contrib_pct (S16); the
    promoter's "how many farmers have you registered" is use_supported_n;
  * questions the vocabulary has no variable for are study extensions with
    the ef0_ prefix.

Recodes against the source: the 3-point "compared to before" comfort question
is asked on the full S7 scale (as in EF1).

Output: ef0_from_blocks.xlsx   (validate: xls2xform ef0_from_blocks.xlsx /tmp/t.xml)
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from ssvlib import CODES, assemble_form, c, load_block, r  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
ORDER = ["01_ssv_adm", "02_ssv_rsp", "05_ssv_kno", "06_ssv_exp", "09_ssv_out", "08_ssv_per", "04_ssv_tec",
         "07_ssv_use", "10_ssv_cmp", "12_ssv_nds", "13_ssv_cls"]
STRUCTURAL = {"begin_group", "end_group", "begin_repeat", "end_repeat"}
F, P = "${rsp_role}='farmer'", "${rsp_role}='promoter'"
NONNEG = (f"{CODES} or . >= 0", "0 or more, or -97 / -98 / -99")
RATE05 = (f"{CODES} or (. >= 0 and . <= 5)", "0-5, or -97 / -98 / -99")

# Block questions kept, and who answers them: F farmers, P promoters, B both.
KEEP = {
    "adm_enum_id": "B", "adm_enum_id_oth": "B", "adm_mode": "B", "adm_cati_time_ok": "B", "adm_cati_battery_ok": "B",
    "adm_consent_script": "B", "adm_consent": "B", "adm_consent_decline": "B", "adm_end_declined": "B",
    "adm_eligible": "B", "adm_eligible_end": "B", "adm_adm1": "B", "adm_adm2": "B", "adm_adm3": "B",
    "rsp_role": "B", "rsp_name": "B", "rsp_phone1": "B", "rsp_prior_contact": "F",
    "kno_problem_seen_12m": "F", "kno_tool_aware": "F", "kno_tool_functions": "F", "kno_tool_functions_oth": "F",
    "kno_symptoms": "F", "kno_symptoms_oth": "F", "kno_shared_symptoms_12m": "F", "kno_shared_control_12m": "F",
    "exp_registered": "F", "exp_reg_place": "F", "exp_reg_place_oth": "F", "exp_visited": "F", "exp_accompanied": "F",
    "exp_session_problems": "F", "exp_session_problems_oth": "F", "exp_visit_farms": "F", "exp_visit_times": "F",
    "exp_info_received": "F", "exp_info_received_oth": "F", "exp_video_shown": "F",
    "out_new_learned": "F", "out_new_learned_oth": "F", "out_practice_control": "F", "out_practice_control_oth": "F",
    "out_impact_production": "B", "out_impact_othercrops": "F", "out_impact_food": "B", "out_contrib_pct": "F",
    "per_conf_advice": "F", "per_trust_change": "F", "per_trust_role": "F", "per_rel_change": "F",
    "per_info_sharing": "B", "per_channel_role": "B", "per_useful_ext": "P", "per_selfconf_explain": "P",
    "tec_phone_own": "F", "tec_phone_access": "F", "tec_phone_type": "F", "tec_skill_self": "P",
    "use_purpose_field": "F", "use_purpose_field_oth": "F", "use_purpose_general": "B", "use_purpose_general_oth": "B",
    "use_intent": "F", "use_ever_others": "P", "use_freq": "P", "use_nonuse_reason": "P", "use_nonuse_reason_oth": "P",
    "use_barrier_device": "P", "use_supported_n": "P",
    "cmp_recommend": "P",
    "nds_scaleup_rec": "P", "nds_scaleup_rec_oth": "P",
    "cls_incentive_script": "B", "cls_enum_comment": "B",
}
ROLE = {"F": F, "P": P, "B": ""}

FP_NAMES = [
    "Bajyagahe Eliphase", "Bakwiye Felix", "Bizimana Onesphore", "Bizimungu Gaspal", "Buzukira Donathien", "Bwasisi Charles",
    "Dusabirema Marie Goreth", "Dusengimana Aron", "Gafurama Innocent", "Gakwaya Ethienne", "Habimana Salomon",
    "Habineza Jean Marie Vianney", "Habiyambere Emmanuel", "Habyarimana Dominique", "Habyarimana Pierre Celestin",
    "Hakizimana Etienne", "Hategekimana Samuel", "Hategekimana Viateur", "Icyobanziriye Sebastian", "Kambanda Jean Bosco",
    "Karegire Deograthias", "Kwizera Girbert", "Maniraguha Vestine", "Misigaro Jean Damascene", "Mpfizi Emmanuel",
    "Muberangabo Jean Paul", "Mudacumura Faustin", "Mugarura Deo", "Mujawimana Secondine", "Mukamurera Theodosia",
    "Mukangarambe Didasiana", "Mukashema Marie Louise", "Munyamahoro Straton", "Munyaneza Charles", "Musabyemariya Vestine",
    "Musabyimana Alphonsine", "Musabyimana Augustin", "Mutoni Matirde", "Mutuyimana Rachel", "Muvunyi Jean Nepomuscene",
    "Ndayambaje Silver", "Ndekezi Etienne", "Ndengejeho Daniel", "Nemeyabahizi Anastase", "Ngirinshuti Uziel",
    "Niyonsaba Anaclet", "Nkurunziza Sylvestre", "Nsengiyumva Frederick", "Nshimiyimana Emmanuel", "Nshimiyimana Gerard",
    "Nyabyenda Fulgence", "Nyiraneza Marie", "Nyirimana Julien", "Nzabonimpa Andre", "Nzamenyimana John",
    "Rudahunga Emmanuel", "Rwamagaju Nepo", "Ryaka Yovital", "Sebasore Auguste", "Siboniyo Ferdinand",
    "Sikubwabo Emmanuel", "Twahirwa Jean Baptiste", "Twahirwa Jean de Dieu", "Umutangana Alphonse", "Uwingeneye Lea",
    "Uwizeramungu Perpetue", "Uzabarengera Epaphrodite", "Vuguziga Theoneste", "Yankurije Beatrice"]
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
DISTRICTS = [("rulindo", "Rulindo", "north"), ("burera", "Burera", "north"), ("muhanga", "Muhanga", "south"),
             ("gisagara", "Gisagara", "south"), ("kayonza", "Kayonza", "east"), ("gatsibo", "Gatsibo", "east"),
             ("karongi", "Karongi", "west"), ("rubavu", "Rubavu", "west")]


def slug(name):
    return "".join(ch if ch.isalnum() else "_" for ch in name.lower()).strip("_")


EXTENSIONS = {
    "rsp_role": [
        r("select_one ef0_promoter", "ef0_promoter", "Farmer promoter",
          hint="Farmers: the promoter who serves them. Promoters: themselves.", required="yes"),
        r("text", "ef0_promoter_new", "Name of the new farmer promoter", relevant="${ef0_promoter}='other'"),
        r("text", "ef0_promoter_new_phone", "Primary phone number of the new farmer promoter", hint="Start with 0, e.g. 0732901692.",
          relevant="${ef0_promoter}='other'", constraint="regex(., '^0[0-9]{9}$')", cmsg="10 digits starting with 0")],
    "use_intent": [
        r("select_one yes_no", "ef0_recommend_farmers", "Would you recommend the BXW App to farmers who have a smartphone, to "
          "support their decisions on BXW control and prevention?", relevant=F)],
    "out_contrib_pct": [
        r("select_multiple ef0_benefit", "ef0_app_benefits", "In general, what do you consider the importance of the BXW App?"),
        r("text", "ef0_app_benefits_oth", "Other (specify)", relevant="selected(${ef0_app_benefits}, 'other')")],
    "per_selfconf_explain": [
        r("integer", "ef0_rate_explain_peers", "On a scale of 0-5 (5 highest), rate your performance in explaining how to use "
          "the BXW App to your fellow farmer promoters", relevant=P, constraint=RATE05[0], cmsg=RATE05[1]),
        r("select_one s2", "ef0_train_ability", "Do you think your ability to train other farmer promoters can be improved?", relevant=P),
        r("select_one yes_no", "ef0_contact_increase", "Was the app useful to improve your interaction with various people and "
          "share knowledge about BXW?", relevant=P),
        r("select_multiple ef0_contact_who", "ef0_contact_who", "With which people did your interaction improve as a result "
          "of using the BXW App?", relevant="${ef0_contact_increase}='yes'"),
        r("text", "ef0_contact_who_oth", "Other (specify)", relevant="selected(${ef0_contact_who}, 'other')"),
        r("select_one yes_no", "ef0_registered_farmers", "Did you register farmers with the BXW App?", relevant=P)],
    "use_supported_n": [
        r("integer", "ef0_rate_explain_farmers", "On a scale of 0-5 (5 highest), how would you rate your performance in clearly "
          "explaining the app and its use to farmers?", relevant=P, constraint=RATE05[0], cmsg=RATE05[1]),
        r("select_multiple ef0_skill_gap", "ef0_skill_gap", "You have been using the BXW App to register farmers and diagnose "
          "BXW. Which areas do you need to improve?", relevant=P),
        r("text", "ef0_skill_gap_oth", "Other (specify)", relevant="selected(${ef0_skill_gap}, 'other')")],
    "use_nonuse_reason_oth": [
        r("select_one s7", "ef0_selfconf_change", "Does the BXW App influence your confidence in offering advice to farmers?",
          relevant=P)],
    "use_barrier_device": [r("text", "use_barrier_device_oth", "Other (specify)", relevant="selected(${use_barrier_device}, 'other')")],
}
# promoter section A opens with whether they told promoters outside the project about the app
EXTENSIONS["per_channel_role"] = [
    r("select_one yes_no", "ef0_told_peers", "Did you share information about the availability and uses of the BXW App with "
      "other farmer promoters who are not enlisted in the ICT4BXW project?", relevant=P)]

REPLACE_LISTS = {
    "enumerators": [("charles", "Charles Mwizerwa"), ("lydie", "Lydie Tuyizere"), ("emma", "Emma Uwera"),
                    ("petronille", "Petronille Dusingizimana"), ("other", "Other (specify)")],
    "adm1": [("north", "Northern Province"), ("south", "Southern Province"), ("east", "Eastern Province"), ("west", "Western Province")],
    "adm2": DISTRICTS,
    "adm3": [(f"{d}_{slug(v)}", v, "", d) for d, vs in VILLAGES.items() for v in vs],
    "rsp_role": [("farmer", "Farmer"), ("promoter", "Farmer promoter")],
    "kno_tool_aware": [("bxw_app", "Yes, the BXW App"), ("none", "No")],
    "kno_tool_functions": [("register", "Registering farmers who grow banana"), ("diagnose", "Performing BXW diagnosis"),
                           ("reference", "Reference information on BXW (pictures, text and videos)"),
                           ("agronomy", "Recommending banana agronomic practices to farmers"), ("other", "Other (specify)")],
    "kno_symptoms": [("fruit_browning", "Browning of fruits"), ("leaf_wilt", "Withering of leaves"), ("ooze", "Oozing or debris"),
                     ("fruit_discolour", "Discoloration of fruits"), ("early_ripening", "Early ripening of fruits"),
                     ("bud_rot", "Rotting of the male bud"), ("other", "Other (specify)")],
    "exp_reg_place": [("phone", "Via phone call"), ("home", "At the homestead"), ("farm", "At the farm"),
                      ("meeting", "During a community meeting"), ("other", "Somewhere else (specify)")],
    "exp_session_problems": [("no_screen", "Promoter did not show me the phone screen"), ("no_video", "I was not watching the video"),
                             ("video_hard", "Not understanding the video content"), ("screen", "Small phone screen"),
                             ("no_pictures", "No pictures"), ("pics_blur", "Unclear pictures"),
                             ("not_read", "Promoter was not reading the text for me"), ("not_shown", "Promoter was not showing the screen well"),
                             ("time", "It was time consuming"), ("language", "Untranslated text popping up"),
                             ("stuck", "Phone getting stuck"), ("none", "None"), ("other", "Other (specify)")],
    "exp_info_received": [("project", "Purpose of the project"), ("app", "Purpose of the BXW App"), ("symptoms", "BXW symptoms"),
                          ("control", "Control measures against BXW"), ("prevention", "Prevention measures against BXW"),
                          ("agronomy", "Agronomic practices on the banana plantation"), ("own_farm_bxw", "That there is BXW in my farm"),
                          ("village_bxw", "That others in the village have BXW"), ("other", "Other (specify)")],
    "out_new_learned": [("debud", "Debudding the male bud with a forked stick"), ("tool_fire", "Disinfecting tools on fire for at least 30 s"),
                        ("tool_jik", "Disinfecting tools with Jik"), ("sdsr", "Single diseased stem removal (SDSR)"),
                        ("none", "Nothing"), ("other", "Other (specify)")],
    "out_practice_control": [("debud", "Debudding"), ("tool_fire", "Disinfecting tools on fire"), ("tool_jik", "Disinfecting tools with Jik"),
                             ("sdsr", "Single diseased stem removal"), ("none", "None"), ("other", "Other (specify)")],
    "tec_phone_type": [("basic", "Basic phone"), ("smartphone", "Smartphone")],
    "use_purpose_field": [("call_promoter", "Call the farmer promoter for advice"), ("call_agro", "Call the sector agronomist for advice"),
                          ("order_fert", "Order fertilizer (e.g. through Smart Nkunganire)"), ("diagnose", "Diagnose BXW"),
                          ("market", "Search market information for my produce"),
                          ("warn_nbrs", "Inform neighbouring farmers about banana diseases, especially BXW"),
                          ("none", "I do not use a phone in the banana farm"), ("other", "Other (specify)")],
    "use_purpose_general": [("call", "Calling"), ("receive", "Receiving calls"), ("sms", "Writing messages"), ("whatsapp", "Using WhatsApp"),
                            ("facebook", "Using Facebook"), ("internet", "Using the internet"), ("download", "Downloading new applications"),
                            ("radio", "Listening to the radio"), ("video", "Viewing videos from YouTube or the internet"),
                            ("other", "Other (specify)")],
    "use_nonuse_reason": [("busy", "Busy with other tasks"), ("illness", "Illness"), ("phone_broken", "Phone was damaged"),
                          ("app_fault", "App not working properly"), ("no_transport", "No transport fees"),
                          ("slow_internet", "Bad internet connection"), ("old_age", "Elderly farmer promoter"),
                          ("no_agronomist", "Lack of support from the sector agronomist"),
                          ("no_benefit", "No interest in supporting this project"), ("distance", "Distance between village and sector office"),
                          ("low_skill", "Lack of knowledge to perform the task"), ("refuse_app", "Farmers rejected the application"),
                          ("refuse_visit", "Farmers rejected the promoter's activity"),
                          ("no_allowance", "Lack of compensation for the time invested"), ("prefer_not", "I prefer not to use it"),
                          ("other", "Other (specify)")],
    "use_barrier_device": [("language", "Phone operating language"), ("font", "Size of the text on screen (readability)"),
                           ("apps", "Inability to understand or tell apart the icons"), ("fragile", "Fragility and fear of damaging the phone"),
                           ("repair_cost", "Cost of phone maintenance in case of damage"), ("freezes", "Phone getting stuck"),
                           ("none", "None"), ("other", "Other (specify)")],
    "nds_scaleup_rec": [("train_new", "Train new farmer promoters not engaged in this project on the BXW App"),
                        ("refresher", "Re-train farmer promoters to refresh their knowledge of the BXW App"),
                        ("smartphones", "Equip new farmer promoters with smartphones"), ("transport", "Provide transport as promised"),
                        ("agronomists", "Improve the availability of sector agronomists to support"),
                        ("fix_bugs", "Minimise changes or errors in the BXW App"),
                        ("follow_up", "Follow up farmer promoters to provide technical support"),
                        ("equipment", "Equip farmer promoters with working materials (e.g. boots)"), ("other", "Other (specify)")],
}

EXTENSION_CHOICES = (
    [c("ef0_promoter", f"fp{i:02d}", n) for i, n in enumerate(FP_NAMES, 1)] + [c("ef0_promoter", "other", "Other farmer promoter (new)")]
    + [c("ef0_contact_who", n, lbl) for n, lbl in [
        ("sector_agro", "Sector agronomist"), ("promoters", "Farmer promoters"), ("farmers", "Farmers"),
        ("district_agro", "District agronomist"), ("rab", "RAB agronomist"), ("iita", "IITA staff"), ("other", "Other (specify)")]]
    + [c("ef0_skill_gap", n, lbl) for n, lbl in [
        ("symptoms", "Explaining BXW symptoms"), ("diagnose", "BXW diagnosis with the app"), ("register", "Registering farmers"),
        ("agronomy", "Explaining agronomic practices"), ("smartphone", "Using a smartphone"), ("none", "No need to improve"),
        ("other", "Other (specify)")]]
    + [c("ef0_benefit", n, lbl) for n, lbl in [
        ("role_protect", "Makes me feel I contribute to protecting bananas against disease"), ("yield_banana", "Improves my banana productivity"),
        ("yield_other", "Increases my farm productivity for other crops"), ("easier_care", "Makes it easier to manage my banana"),
        ("control", "Gives me more control over my activities"), ("time", "Saves my time by giving relevant advice on BXW"),
        ("know_bxw", "Enables me to identify BXW"), ("timely_control", "Supports timely control and prevention of BXW in my farm"),
        ("other", "Other (specify)")]]
    + [c("s2", "2", "Yes"), c("s2", "1", "Maybe"), c("s2", "0", "No")]
)

RELABEL = {
    "adm_enum_id": "Select the enumerator's name",
    "adm_consent_script": ("Read: I am calling on behalf of the ICT4BXW project to carry out a study and will ask a few questions that "
                           "should take not more than 20 minutes of your time. Responses are treated with utmost confidentiality and "
                           "used only within the project; personal information will not be shared with any third parties. "
                           "Participation is highly appreciated and you are free to ask any questions about this survey at any time."),
    "adm_cati_time_ok": "Does the respondent have about 20 minutes available now?",
    "adm_eligible": "Is the respondent a banana farmer or farmer promoter in the ICT4BXW project area?",
    "adm_adm1": "Province", "adm_adm2": "District", "adm_adm3": "Village",
    "rsp_role": "Select the respondent type",
    "rsp_name": "Respondent's first name and family name (spelled correctly)",
    "rsp_phone1": "Primary phone number of the respondent",
    "rsp_prior_contact": "Were you interviewed in the baseline survey conducted in 2018?",
    "kno_problem_seen_12m": "Have you experienced BXW in any of your farms in the past year?",
    "kno_tool_aware": "Are you aware of the BXW App, a smartphone-based tool for the control and prevention of BXW?",
    "kno_tool_functions": "Can you mention the uses of the BXW App that you are aware of?",
    "kno_symptoms": "Please state all the symptoms of BXW that you know",
    "kno_shared_symptoms_12m": "In the past year, have you shared information with anyone about the symptoms of BXW?",
    "kno_shared_control_12m": "In the past year, have you shared information with anyone about the control of BXW?",
    "exp_registered": "Did you register in the BXW App?",
    "exp_reg_place": "Our dashboard shows you were registered. Where were you during the registration?",
    "exp_visited": "Did a farmer promoter visit your farm to assess BXW presence or absence using the BXW App?",
    "exp_accompanied": "Was the promoter accompanied by one of your household members?",
    "exp_session_problems": "Which challenges did you face during the promoter's visit?",
    "exp_visit_farms": "How many plots of your farm did the promoter visit to diagnose BXW?",
    "exp_visit_times": "How many times did a farmer promoter visit you to diagnose BXW using the BXW App?",
    "exp_info_received": "What type of information did the promoter provide to you?",
    "exp_video_shown": "Did the promoter show you the video from the app on how to control and prevent BXW?",
    "out_new_learned": "While using the BXW App with the promoter, which new BXW control and prevention measures did you learn?",
    "out_practice_control": "Of the measures you learned, which have you applied in your farm?",
    "out_impact_production": "To what extent is the BXW App (or can it be) useful to your farm productivity?",
    "out_impact_othercrops": "How useful is BXW control to the production of the other crops you cultivate?",
    "out_impact_food": "How would you rate the value of the BXW App in supporting or improving food availability in your household?",
    "out_contrib_pct": "Using the information in the BXW App on banana management and BXW control, how would you quantify the net "
                       "impact on your household's food availability?",
    "per_conf_advice": "How comfortable do you feel contacting the farmer promoter for assistance on banana farming (including disease management)?",
    "per_trust_change": "How comfortable do you feel contacting the promoter now, compared with before he or she had the ICT4BXW App?",
    "per_trust_role": "Does the ICT4BXW App on the smartphone influence your trust in the advice offered by the farmer promoter?",
    "per_rel_change": "From your own experience, what influence does the app have on your relationship with farmer promoters?",
    "per_info_sharing": "Do you agree that the BXW App and other smartphone-based tools make it easier to share knowledge and information "
                        "with other farmers?",
    "per_channel_role": "Do you agree that the mobile phone has, or can have, an impact by offering better access to agricultural "
                        "extension services?",
    "per_useful_ext": "As a farmer promoter, to what extent do you think mobile phone services are useful?",
    "per_selfconf_explain": "On a scale of 0-5 (5 highest), how confident were you sharing information on the functions of the BXW App?",
    "tec_phone_own": "Do you have your own phone?",
    "tec_phone_access": "If not, do you have access to any kind of phone (at home, a neighbour's ...)?",
    "tec_phone_type": "What type of phone do you own or have access to?",
    "tec_skill_self": "As a self-assessment, please rate your ability to use a smartphone",
    "use_purpose_field": "List the things you do with the phone in your banana farm, if any",
    "use_purpose_general": "Select the major activities you undertake on your smartphone",
    "use_intent": "You said you have a smartphone. Do you currently use the BXW App on it, or do you plan to?",
    "use_ever_others": "Have you visited any farmer's banana farm to diagnose BXW using the smartphone-based BXW App?",
    "use_freq": "How often have you used the ICT4BXW app since you were trained and equipped with the smartphone?",
    "use_nonuse_reason": "What is the reason for your absent or limited use of the application?",
    "use_barrier_device": "What are the top 3 challenges you face while using a smartphone? (select at most 3)",
    "use_supported_n": "How many farmers have you registered using the BXW App?",
    "cmp_recommend": "How likely are you to recommend the app to other farmer promoters who have a smartphone, to support their "
                     "decisions on BXW control and prevention?",
    "nds_scaleup_rec": "What do you recommend to broaden the use of the app by farmer promoters nationally?",
    "cls_incentive_script": "Read: Thank you for your time. We would like to show our appreciation with this 500 RWF voucher.",
    "cls_enum_comment": "Enumerator comment (if any)",
}
REHINT = {
    "rsp_phone1": "Omit the country code and start with zero, e.g. 0732901692.",
    "rsp_prior_contact": "If not, ask whether anyone in the same household was interviewed in 2018.",
    "out_new_learned": "Consider the videos, illustrations and texts in the BXW App and the discussion with the promoter.",
    "out_impact_othercrops": "Leave blank if the respondent cultivates no other crops.",
    "use_freq": "Think about how many times he/she uses it: daily, per week, per month ...",
    "per_trust_change": "Asked on the full 5-point scale (the source offered three points).",
    "cmp_recommend": "Think of promoters who have smartphones.",
}
LOW_USE = "${use_freq}='0' or ${use_freq}='1' or ${use_freq}='2'"
SMART = "${tec_phone_type}='smartphone'"
RELEVANT = {
    "adm_consent_script": "", "adm_consent": "",
    "kno_tool_aware": "", "kno_tool_functions": "selected(${kno_tool_aware}, 'bxw_app')",
    "kno_tool_functions_oth": "selected(${kno_tool_functions}, 'other')",
    "kno_symptoms_oth": "selected(${kno_symptoms}, 'other')",
    "exp_reg_place": "${exp_registered}='yes'", "exp_reg_place_oth": "${exp_reg_place}='other'",
    "exp_accompanied": "${exp_visited}='yes'", "exp_session_problems": "${exp_visited}='yes'",
    "exp_session_problems_oth": "selected(${exp_session_problems}, 'other')",
    "exp_visit_farms": "${exp_visited}='yes'", "exp_visit_times": "${exp_visited}='yes'", "exp_info_received": "${exp_visited}='yes'",
    "exp_info_received_oth": "selected(${exp_info_received}, 'other')", "exp_video_shown": "${exp_visited}='yes'",
    "out_new_learned": "${exp_visited}='yes'", "out_new_learned_oth": "selected(${out_new_learned}, 'other')",
    "out_practice_control": "${exp_visited}='yes' and not(selected(${out_new_learned}, 'none'))",
    "out_practice_control_oth": "selected(${out_practice_control}, 'other')",
    "tec_phone_access": "${tec_phone_own}='no'",
    "tec_phone_type": "${tec_phone_own}='yes' or ${tec_phone_access}='yes'",
    "use_purpose_field": "${tec_phone_own}='yes' or ${tec_phone_access}='yes'",
    "use_purpose_general": f"({F} and {SMART}) or {P}",
    "use_purpose_field_oth": "selected(${use_purpose_field}, 'other')",
    "use_purpose_general_oth": "selected(${use_purpose_general}, 'other')",
    "use_intent": SMART,
    "per_selfconf_explain": "${ef0_told_peers}='yes'",
    "use_supported_n": "${ef0_registered_farmers}='yes'",
    "use_nonuse_reason": LOW_USE,
    "use_nonuse_reason_oth": "selected(${use_nonuse_reason}, 'other')",
    "nds_scaleup_rec_oth": "selected(${nds_scaleup_rec}, 'other')",
}
GROUP_LABELS = {"adm": "Call setup, consent and location", "rsp": "Respondent identification", "kno": "Farmers: awareness",
                "exp": "Farmers: registration and the promoter's visit", "out": "What was learned, applied and gained",
                "per": "Trust, confidence and views", "tec": "Farmers: phone access", "use": "Use of the BXW App",
                "cmp": "Recommending the app", "nds": "Farmer promoters: recommendations", "cls": "Closing"}
SETTINGS = {"form_title": "ICT4BXW Endline Farmer Survey (built from SSV blocks)", "form_id": "ef0_ssv",
            "version": "2026100502", "default_language": "English (en)", "style": "pages"}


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
    """Every block question not kept, and every repeat not kept (a dropped begin_repeat drops its whole group)."""
    rows = [row for stem in ORDER for row in load_block(stem)[0]]
    return ({row[1] for row in rows if row[0] not in STRUCTURAL and row[1] not in KEEP}
            | {row[1] for row in rows if row[0] == "begin_repeat" and row[1] not in KEEP})


def main():
    out = os.path.join(HERE, "ef0_from_blocks.xlsx")
    assemble_form(ORDER, out, SETTINGS, drop=drop_set(), replace_lists=REPLACE_LISTS, extensions=EXTENSIONS,
                  extension_choices=EXTENSION_CHOICES, relabel=RELABEL, rehint=REHINT, relevant_edits=role_relevance(),
                  group_labels=GROUP_LABELS,
                  set_cols={"adm_mode": {"default": "phone"}, "rsp_role": {"required": "yes"},
                            "adm_adm2": {"choice_filter": "adm1=${adm_adm1}"},
                            "adm_adm3": {"choice_filter": "adm2=${adm_adm2}"},
                            "kno_tool_aware": {"type": "select_one kno_tool_aware"},
                            "per_selfconf_explain": {"constraint": RATE05[0], "constraint_message::English (en)": RATE05[1]},
                            "use_supported_n": {"constraint": NONNEG[0], "constraint_message::English (en)": NONNEG[1]},
                            "use_barrier_device": {"constraint": "count-selected(.) <= 3",
                                                   "constraint_message::English (en)": "Select at most 3"}},
                  move={"rsp_role": "rsp", "kno_symptoms": "kno_tool_functions_oth", "kno_symptoms_oth": "kno_symptoms",
                        "exp_visit_farms": "exp_session_problems_oth", "exp_visit_times": "exp_visit_farms",
                        "out_practice_control": "out_new_learned_oth", "out_practice_control_oth": "out_practice_control",
                        "use_intent": "use_purpose_general_oth", "ef0_recommend_farmers": "use_intent"})


if __name__ == "__main__":
    main()
