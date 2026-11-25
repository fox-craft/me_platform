#!/usr/bin/env python3
"""Assemble the ICT4BXW Farmer Promoter Baseline Survey (Rwanda; vocabulary
source code FPB) from the Question Library blocks.

The source (on Ona, in Kinyarwanda) interviews the farmer promoters
(abamamazabuhinzi) of the ICT4BXW project in eight districts before they get
the BXW App. The labels here are English translations; add the Kinyarwanda as
label::Kinyarwanda (rw) columns. Sections:

  * consent with a comprehension check, a scan of the promoter's card, district
    and village;
  * the promoter: name, sex, age, schooling, languages, years as a promoter,
    household devices and transport, the crops they know best, whether and how
    they grow banana;
  * knowledge: banana and BXW knowledge, confidence detecting BXW, symptoms and
    how BXW spreads, where the village gets BXW information, how many people
    they advised on BXW in the last 3 months and who;
  * extension: training received and given on banana and on BXW (who, how
    often, how recently), the advice they give when BXW is found;
  * ICT: devices used and owned, the phone, SIM and operator, airtime, internet,
    monthly spend, what the phone is used for, social media and apps, barriers
    to digital services, usefulness of mobile services, how ICT could help
    against BXW, preferred channels, using the phone with farmers, willingness
    to pay;
  * closing: interest in joining the project and being trained on the app,
    recontact, and the enumerator's two ratings of the interview.

How the source maps onto the vocabulary:

  * training received is exp_training (provider), exp_training_n; training
    given is pro_given_training (recipients), pro_given_training_n,
    pro_given_training_recency. The same questions about BXW take a _bxw
    suffix (exp_training_bxw, exp_training_bxw_n, exp_training_bxw_recency,
    pro_given_training_bxw ...), and BXW knowledge is kno_self_level_bxw next
    to kno_self_level for banana;
  * the people advised on BXW in the last 3 months are use_supported_n, as in
    EF0 and FBL; the type of person most advised is fpb_advised_role (alter_role
    codes);
  * the phone's SIM and operator are companions of tec_phone_brand (tec_sim_own,
    tec_operator); the channels used with farmers are pro_work_phone_why;
  * the enumerator's ratings are cls_debrief_ease and cls_debrief_trust, the
    pattern of Tracer II's cls_debrief_*;
  * questions with no vocabulary variable are fpb_ study extensions.

Recodes against the source: the household's TV / radio / computer / tablet
question and the later "ICT devices owned by your household" are one question,
tec_hh_devices; the 999 "advised nobody" code is 0; education is a level
(fpb_educ_level), as the source asks, not years. The enumerator list is the
baseline team from the farmer baseline (FBL); the promoter source names none.

Output: fpb_from_blocks.xlsx   (validate: xls2xform fpb_from_blocks.xlsx /tmp/t.xml)
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from ssvlib import CODES, assemble_form, c, load_block, r  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
ORDER = ["01_ssv_adm", "02_ssv_rsp", "03_ssv_pro", "11_ssv_eco", "16_ssv_frm", "05_ssv_kno", "06_ssv_exp", "04_ssv_tec",
         "07_ssv_use", "08_ssv_per", "12_ssv_nds", "13_ssv_cls"]
STRUCTURAL = {"begin_group", "end_group", "begin_repeat", "end_repeat"}
NONNEG = (f"{CODES} or . >= 0", "0 or more, or -97 / -98 / -99")
KEEP = {
    "adm_enum_id", "adm_enum_id_oth", "adm_mode", "adm_consent_script", "adm_consent", "adm_consent_undstd",
    "adm_consent_reexplain", "adm_consent_decline", "adm_end_declined", "adm_id_scan", "adm_adm1", "adm_adm2", "adm_adm3",
    "rsp_name", "rsp_sex", "rsp_age", "rsp_lang", "rsp_phone1", "rsp_recontact", "rsp_recontact_number",
    "pro_exp_years", "pro_expertise_crop", "pro_given_training", "pro_given_training_n", "pro_given_training_recency",
    "pro_work_phone", "pro_work_phone_why",
    "eco_assets", "frm_typology",
    "kno_self_level", "kno_symptoms", "kno_symptoms_oth", "kno_info_source", "kno_info_source_oth",
    "kno_advice_content", "kno_advice_content_oth",
    "exp_training", "exp_training_n",
    "tec_hh_devices", "tec_dev_used_ever", "tec_dev_used_30d", "tec_phone_own", "tec_phone_type", "tec_airtime_1w",
    "tec_net_data_use", "tec_phone_brand", "tec_spend_month",
    "use_supported_n", "use_purpose_general", "use_purpose_general_oth", "use_barrier_service", "use_barrier_service_oth",
    "per_useful_ext", "per_wtp", "per_wtp_amount",
    "nds_ict_usecase",
    "cls_recruit_partner", "cls_recruit_train",
}

ENUMERATORS = [("speciose", "Speciose Kantengwa"), ("charles", "Charles Mwizerwa"), ("frank", "Frank Karangwa"),
               ("alfred", "Alfred Kayumba"), ("josiane", "Josiane Umubyeyi"), ("marcellin", "Marcellin Joseph Uwimpuhwe"),
               ("beatrice", "Beatrice Uwimpuhwe"), ("xavier", "Fr. Xavier Karemera"), ("jd_dieu", "J.D. Dieu Dushimimana"),
               ("thierry", "Thierry Mugiraneza"), ("gertrude", "Gertrude Mukampunga"), ("other", "Other (specify)")]
DISTRICTS = [("rulindo", "Rulindo", "north"), ("burera", "Burera", "north"), ("muhanga", "Muhanga", "south"),
             ("gisagara", "Gisagara", "south"), ("kayonza", "Kayonza", "east"), ("gatsibo", "Gatsibo", "east"),
             ("karongi", "Karongi", "west"), ("rubavu", "Rubavu", "west")]
PROVINCES = [("north", "Northern Province"), ("south", "Southern Province"), ("east", "Eastern Province"),
             ("west", "Western Province")]
VILLAGES = {
    "rulindo": ["Akamanama", "Byantabo", "Murambi", "Gisekuru", "Mutoyi", "Ndusu", "Bwishya", "Rusongati", "Ruberano",
                "Kagusa", "Marembo", "Karambi", "Songa", "Kagozi", "Cyasenge", "Rugando", "Ruvumba", "Gaseke"],
    "burera": ["Cyogo", "Gatare", "Murambo", "Basumba", "Kabaguma", "Karambo", "Nyarubuye", "Gitovu", "Ndago", "Burehe",
               "Buhembe", "Gashiru", "Shamba", "Birwa", "Rwambeho", "Nyakiriba", "Nyagafunzo", "Kigugu"],
    "muhanga": ["Songa", "Mapfundo", "Musarara", "Karambo", "Mataba", "Musekera", "Nyakaguhu", "Gasharu", "Gasiza", "Ngando",
                "Butare", "Mathoshya", "Rubuye", "Matsinisi", "Gitwa", "Ntonde", "Rwesero", "Musambagiro"],
    "gisagara": ["Rubazi", "Rwuya", "Shenyeri", "Nyabununi", "Gasagara", "Akabuhuzu", "Akagarama", "Nyarukeri", "Gitwa",
                 "Ruhuha", "Nyabitare", "Gahora", "Rususa", "Munyegera", "Itaba", "Nyakazana", "Joma"],
    "kayonza": ["Kinunga II", "Kinunga I", "Nyabikenke I", "Agatare", "Rubira", "Nyabikenke II", "Agasharu", "Kabeza",
                "Murambi", "Gisoro", "Rusera", "Kinkoronko", "Akabare I", "Muzizi", "Butobagire", "Rurama", "Butimba",
                "Kamajigija"],
    "gatsibo": ["Kinteko", "Kwishaba", "Rushashi", "Sata", "Rukiri", "Kizinga", "Rugarama", "Kageyo", "Rukira", "Gakeri",
                "Nyagisozi", "Amataba", "Rubare", "Rushenyi", "Kabuye", "Agacyamo", "Byimana", "Nyabikenke"],
    "karongi": ["Gitega", "Nyamarebe (team surveyed Matyazo)", "Muramba", "Kagano", "Ngugu", "Uwingabo", "Gisayo",
                "Majuri (team surveyed Twimbogo)", "Gitwa", "Kananira", "Gisoro", "Mataba", "Josi", "Gomba", "Bwakira",
                "Mpatsi", "Kubutare", "Nyakabuye"],
    "rubavu": ["Shwemu", "Bambiro", "Kanyamagare", "Buhanga (replaced Mukingo)", "Rukukumbo", "Ndobogo", "Hanika",
               "Butango (replaced Kabushongo)", "Nkama", "Byima", "Kanembwe", "Kanyentambi"],
}


def slug(name):
    return "_".join("".join(ch if ch.isalnum() else " " for ch in name.lower().split("(")[0]).split())


def village_choices():
    return [(f"{d}_{slug(v)}", v, "", d) for d, vs in VILLAGES.items() for v in vs]


def drop_set(order, keep):
    """Every block question not kept, and every repeat not kept."""
    rows = [row for stem in order for row in load_block(stem)[0]]
    return ({row[1] for row in rows if row[0] not in STRUCTURAL and row[1] not in keep}
            | {row[1] for row in rows if row[0] == "begin_repeat" and row[1] not in keep})


# Lists shared with the farmer baseline (build_fbl_form.py imports them)
EDUC = [("none", "Never went to school"), ("primary", "Primary"), ("lower_sec", "Lower secondary (O-level)"),
        ("upper_sec_gen", "Upper secondary, general"), ("upper_sec_voc", "Upper secondary, vocational (TVET)"),
        ("upper_sec_ttc", "Upper secondary, teacher training (TTC)"), ("university_1", "University, first cycle"),
        ("university_2", "University, second cycle (Master's or higher)")]
LANGS = [("rw", "Kinyarwanda"), ("en", "English"), ("fr", "French"), ("sw", "Swahili"), ("other", "Other (specify)")]
SYMPTOMS = [("inner_rot", "Inside the fruit, cut, looks rotten and brown"), ("leaf_yellow_wilt", "Leaves wilt and turn yellow"),
            ("leaf_yellow", "Leaves turn yellow"), ("leaf_break", "Leaves break"), ("ooze", "Yellow ooze in the pseudostem"),
            ("fruit_discolour", "Fruits change colour"), ("early_ripening", "Fruits ripen early"),
            ("bud_rot", "The male bud withers"), ("peduncle", "The bunch stalk dries"), ("other", "Other (specify)")]
SPREAD = [("insects", "Insects"), ("bats", "Bats"), ("birds", "Birds"), ("tools", "Contaminated tools"),
          ("animals", "Animals"), ("planting_material", "Infected planting material"),
          ("produce", "Moving infected produce"), ("rain", "Rain"), ("drought", "Drought"),
          ("people", "People entering the field"), ("soil", "Soil"), ("trade", "Trade"), ("other", "Other (specify)")]
INFO_SOURCE = [("radio", "Radio"), ("umuganda", "Community work (umuganda)"), ("cell_exec", "Cell executive secretary"),
               ("sector_agro", "Sector agronomist"), ("district_agro", "District agronomist"), ("rab", "RAB"),
               ("ffs", "Farmer field school"), ("promoter", "Farmer promoter"), ("farmers", "Other farmers"),
               ("self", "Through me"), ("none", "We get no information"), ("other", "Elsewhere (specify)")]
ALTER_ROLE = [("farmer_same", "Fellow farmer in the same village"), ("farmer_other", "Fellow farmer in another village"),
              ("trader", "Trader"), ("ngo", "NGO staff"), ("researcher", "Researcher"),
              ("district_ext", "District extension worker"), ("sector_ext", "Sector extension worker"),
              ("cell_ext", "Cell extension worker"), ("village_ext", "Village extension worker (promoter)"),
              ("media", "Media / journalist"), ("other", "Other (specify)")]
TRAINING_FROM = [("district_agro", "District agronomist"), ("sector_agro", "Sector agronomist or SEDO"),
                 ("rab", "RAB staff"), ("ngo", "An NGO"), ("ffs", "Farmer field school facilitator"),
                 ("promoter", "Farmer promoter"), ("agro_dealer", "Agro-input dealer"), ("other", "Someone else"),
                 ("none", "No training in the past two years")]
DEVICES = [("radio", "Radio"), ("tv", "Television"), ("smartphone", "Smartphone (touch screen)"),
           ("feature", "Feature phone"), ("basic", "Basic mobile phone"), ("desktop", "Desktop computer"),
           ("tablet", "Tablet"), ("laptop", "Laptop"), ("none", "None")]
BRANDS = [("tecno", "Tecno"), ("huawei", "Huawei"), ("itel", "Itel"), ("xiaomi", "Xiaomi"), ("alcatel", "Alcatel"),
          ("nokia", "Nokia"), ("lenovo", "Lenovo"), ("motorola", "Motorola"), ("iphone", "Apple iPhone"),
          ("samsung", "Samsung"), ("iyou", "IYou"), ("dont_know", "Don't know"), ("other", "Other (specify)")]
OPERATORS = [("mtn", "MTN"), ("tigo", "Tigo"), ("airtel", "Airtel"), ("other", "Other (specify)")]
SERVICE_BARRIERS = [("unaware", "I did not know these services exist"), ("unavailable", "Not available here for my crop"),
                    ("no_skill", "I do not know how to use them"), ("elsewhere", "I get or prefer information elsewhere"),
                    ("no_time", "No time to use them"), ("language", "Not in a language I understand"),
                    ("not_useful", "The content is not useful to me"), ("literacy", "Trouble reading or understanding the content"),
                    ("cost", "Too expensive"), ("not_decider", "I do not decide on these services in my household"),
                    ("other", "Other barriers (specify)")]
ICT_USECASE = [("warn_own", "Warn farmers or extension workers when I see BXW in my field"),
               ("warn_others", "Warn farmers or extension workers when I see BXW in other farmers' fields"),
               ("alert_nearby", "Be alerted when BXW is found in fields near my banana"),
               ("prevent_info", "Get information on preventing BXW (no disease in the field)"),
               ("control_info", "Get information on controlling BXW (disease in the field)"),
               ("ask_farmers", "Reach fellow farmers when I have questions on BXW"),
               ("ask_extension", "Reach extension workers when I have questions on BXW"),
               ("record_keeping", "Keep records of my banana management work"),
               ("share_knowledge", "Exchange knowledge on banana with farmers and others"), ("other", "Other (specify)")]
CHANNELS = [("sms", "Text message (SMS)"), ("flash", "Flash message (not stored on the phone)"),
            ("voice_msg", "Voice message"), ("call", "Phone call"), ("social", "Social media such as WhatsApp and Facebook"),
            ("ag_app", "A dedicated agriculture app"), ("video", "Video"), ("radio", "Radio"), ("other", "Other (specify)")]
DEBRIEF_EASE = [("5", "Very easy"), ("4", "Easy"), ("3", "Neutral"), ("2", "Difficult"), ("1", "Very difficult")]
DEBRIEF_TRUST = [("5", "Very reliable"), ("4", "Reliable"), ("3", "Neutral"), ("2", "Not reliable"),
                 ("1", "Not reliable at all")]
CROPS = [("tree_tomato", "Tree tomato"), ("avocado", "Avocado"), ("banana_cook", "Banana (cooking and dessert)"),
         ("banana_beer", "Banana (juice and beer)"), ("bush_beans", "Bush beans"), ("climb_beans", "Climbing beans"),
         ("cabbage", "Cabbage"), ("carrot", "Carrot"), ("cassava", "Cassava"), ("taro", "Taro"), ("eggplant", "Eggplant"),
         ("groundnut", "Groundnut"), ("lemon", "Lemon"), ("maize", "Maize"), ("mango", "Mango"), ("onion", "Onion"),
         ("orange", "Orange"), ("papaya", "Papaya"), ("passion_fruit", "Passion fruit"), ("peas", "Peas"),
         ("pineapple", "Pineapple"), ("irish_potato", "Irish potato"), ("sweet_potato", "Sweet potato"),
         ("pigeon_pea", "Pigeon pea"), ("rice", "Rice"), ("sorghum", "Sorghum"), ("soybean", "Soybean"),
         ("tomato", "Tomato"), ("japanese_plum", "Japanese plum (ibinyomoro)"), ("wheat", "Wheat"), ("other", "Other")]
TYPOLOGY = [("none", "I do not grow banana"), ("homestead", "A few mats near the house"),
            ("subsistence", "I grow banana for home consumption"),
            ("semi_commercial", "Small-scale banana farmer who also sells"), ("commercial", "Commercial banana farmer")]
TRANSPORT = [("none", "No, none"), ("bicycle", "Yes, a bicycle"), ("motorbike", "Yes, a motorbike"),
             ("wheelbarrow", "Yes, a wheelbarrow or similar"), ("car", "Yes, a car")]

EXTENSIONS = {
    "rsp_age": [r("select_one educ_level", "fpb_educ_level", "What level of schooling has the respondent completed?")],
    "rsp_lang": [r("text", "rsp_lang_oth", "Other language (specify)", relevant="selected(${rsp_lang}, 'other')")],
    "pro_given_training_recency": [
        r("select_one pro_given_training", "pro_given_training_bxw",
          "In the past 2 years, have you given extension information on BXW to farmers? To whom?"),
        r("integer", "pro_given_training_bxw_n", "How many times?", relevant="${pro_given_training_bxw}!='none'",
          constraint=NONNEG[0], cmsg=NONNEG[1]),
        r("select_one s20", "pro_given_training_bxw_recency", "When did you last give a training on BXW and its prevention?",
          relevant="${pro_given_training_bxw}!='none'")],
    "kno_self_level": [
        r("select_one s26", "kno_self_level_bxw", "How much do you know about BXW?"),
        r("select_one fpb_detect_conf", "fpb_detect_conf", "How confident are you that you could detect BXW if it were in a farmer's field?")],
    "kno_symptoms_oth": [
        r("select_multiple fpb_bxw_spread", "fpb_bxw_spread", "Can you tell me all the ways you know that BXW spreads?"),
        r("text", "fpb_bxw_spread_oth", "Other (specify)", relevant="selected(${fpb_bxw_spread}, 'other')")],
    "exp_training_n": [
        r("select_one exp_training", "exp_training_bxw", "In the past 2 years, have you received extension information on BXW from "
          "the government or private sector? Who gave it to you?"),
        r("integer", "exp_training_bxw_n", "How many times?", relevant="${exp_training_bxw}!='none'",
          constraint=NONNEG[0], cmsg=NONNEG[1]),
        r("select_one s20", "exp_training_bxw_recency", "When did you last receive a training on BXW and its prevention?",
          relevant="${exp_training_bxw}!='none'")],
    "tec_phone_type": [r("select_one yes_no", "fpb_phone_used_3m", "Have you used a mobile phone in the past 3 months?")],
    "tec_phone_brand": [
        r("text", "tec_phone_brand_oth", "Other brand (specify)", relevant="selected(${tec_phone_brand}, 'other')"),
        r("select_one yes_no", "tec_sim_own", "Do you have a SIM card?"),
        r("select_multiple tec_operator", "tec_operator", "Which network operator is your SIM card (or your household's) from?",
          relevant="${tec_sim_own}='yes'"),
        r("text", "tec_operator_oth", "Other operator (specify)", relevant="selected(${tec_operator}, 'other')")],
    "use_supported_n": [
        r("select_one alter_role", "fpb_advised_role", "Which kind of person were they, mostly?",
          relevant="${use_supported_n} > 0")],
    "use_purpose_general_oth": [
        r("select_multiple fpb_social_media", "fpb_social_media", "Which social media do you use at least once a month?"),
        r("text", "fpb_social_media_oth", "Other (specify)", relevant="selected(${fpb_social_media}, 'other')"),
        r("select_multiple fpb_apps_used", "fpb_apps_used", "Do you use any agricultural or other apps on your phone, or one you borrow?")],
    "nds_ict_usecase": [
        r("text", "nds_ict_usecase_oth", "Other (specify)", relevant="selected(${nds_ict_usecase}, 'other')"),
        r("select_multiple fpb_pref_channel", "fpb_pref_channel", "As a farmer promoter, which communication channel would you prefer "
          "for exchanging ideas and knowledge on banana diseases in your village?"),
        r("text", "fpb_pref_channel_oth", "Other (specify)", relevant="selected(${fpb_pref_channel}, 'other')")],
    "cls_recruit_train": [
        r("note", "cls_debrief_intro", "Before closing: what do you think of the quality of the information this person gave? "
          "Answer these 2 questions yourself, without asking the respondent."),
        r("select_one cls_debrief_ease", "cls_debrief_ease", "How easy was it to complete the survey with this person?"),
        r("select_one cls_debrief_trust", "cls_debrief_trust", "How much do you trust the answers given?")],
}
REPLACE_LISTS = {
    "enumerators": ENUMERATORS, "adm1": PROVINCES, "adm2": DISTRICTS, "adm3": village_choices(),
    "rsp_lang": LANGS, "pro_expertise_crop": CROPS, "frm_typology": TYPOLOGY, "eco_assets": TRANSPORT,
    "pro_given_training": [("farmers", "One or more farmers"), ("ffs", "Farmer field school facilitator"),
                           ("promoter", "Farmer promoter"), ("agro_dealer", "Agro-input dealer"), ("other", "Someone else"),
                           ("none", "I gave no training in the past two years")],
    "pro_work_phone_why": [("call", "Calls"), ("sms", "SMS"), ("whatsapp", "WhatsApp or Telegram"), ("email", "Email"),
                           ("facebook", "Facebook")],
    "kno_symptoms": SYMPTOMS, "kno_info_source": INFO_SOURCE,
    "kno_advice_content": [("remove_stem", "Cut down the diseased stem"), ("uproot_field", "Uproot the whole field"),
                           ("remove_mat", "Uproot only the diseased mat"), ("debud", "Remove the male bud"),
                           ("disinfect", "Disinfect tools with Jik or fire"), ("no_grazing", "No grazing in the field"),
                           ("fence", "Fence the field against animals and people"),
                           ("burn_bury", "Burn or bury the diseased plants"), ("clean_suckers", "Buy disease-free suckers"),
                           ("warn_nbrs", "Warn neighbours about BXW and how it spreads"), ("other", "Other (specify)")],
    "exp_training": TRAINING_FROM,
    "tec_hh_devices": DEVICES, "tec_dev_used_ever": DEVICES, "tec_dev_used_30d": DEVICES,
    "tec_phone_type": [("smartphone", "Smartphone (touch screen)"), ("basic", "Basic or feature phone")],
    "tec_phone_brand": BRANDS,
    "use_purpose_general": [("call", "Making calls"), ("receive", "Receiving calls"), ("missed_call", "Missed calls (beeping)"),
                            ("sms_send", "Sending messages"), ("sms_receive", "Receiving messages"), ("camera", "Taking photos"),
                            ("radio", "Listening to the radio"), ("internet", "Using the internet"),
                            ("calculator", "Using the calculator"), ("apps", "Using phone apps (specify)"), ("other", "Other (specify)")],
    "use_barrier_service": SERVICE_BARRIERS,
    "nds_ict_usecase": ICT_USECASE,
}
EXTENSION_CHOICES = (
    [c("educ_level", n, lbl) for n, lbl in EDUC]
    + [c("fpb_detect_conf", n, lbl) for n, lbl in [
        ("5", "Very confident: I can always tell if it is BXW"), ("4", "Confident: most of the time I can tell"),
        ("3", "Sometimes I can tell and sometimes not"), ("2", "Not confident: I have doubts detecting BXW"),
        ("1", "Not confident at all: I cannot tell whether it is BXW")]]
    + [c("fpb_bxw_spread", n, lbl) for n, lbl in SPREAD]
    + [c("alter_role", n, lbl) for n, lbl in ALTER_ROLE]
    + [c("tec_operator", n, lbl) for n, lbl in OPERATORS]
    + [c("fpb_social_media", n, lbl) for n, lbl in [
        ("facebook", "Facebook"), ("whatsapp", "WhatsApp"), ("telegram", "Telegram"), ("email", "Email"), ("maps", "Maps"),
        ("twitter", "Twitter"), ("skype", "Skype"), ("other", "Other (specify)")]]
    + [c("fpb_apps_used", n, lbl) for n, lbl in [
        ("none", "No"), ("whatsapp", "WhatsApp"), ("facebook", "Facebook"), ("telegram", "Telegram"), ("instagram", "Instagram"),
        ("twitter", "Twitter"), ("ag_app", "Another agriculture-specific app"), ("other_app", "Another general app")]]
    + [c("fpb_pref_channel", n, lbl) for n, lbl in CHANNELS]
    + [c("cls_debrief_ease", n, lbl) for n, lbl in DEBRIEF_EASE]
    + [c("cls_debrief_trust", n, lbl) for n, lbl in DEBRIEF_TRUST]
)
RELABEL = {
    "adm_enum_id": "Enumerator's name",
    "adm_consent_script": ("Read to the farmer promoter: we invite you to take part in a study for the ICT4BXW project, on how "
                           "mobile technology such as mobile phones can help Rwandan farmers and farmer promoters control and "
                           "prevent Banana Xanthomonas Wilt (BXW, Kirabiranya). Today we collect general information about you "
                           "and your household: your name, age and schooling, banana farming, your experience with banana "
                           "diseases and BXW, extension in Rwanda, and how you use technology such as mobile phones. The "
                           "interview takes about 20 minutes. What you tell us is confidential: we share the combined results, "
                           "never information about you or your household, and use it only for this study and to visit you "
                           "again later in the project. There is no payment. Taking part is voluntary; you may stop at any "
                           "time or skip any question, and you may ask us about the study later."),
    "adm_consent_undstd": "Have you understood what was explained to you?",
    "adm_consent_reexplain": "Ask what was not clear and explain further until the respondent understands.",
    "adm_consent": "Do you agree to take part in this study and allow the information you give to be used for research?",
    "adm_consent_decline": "Reason given for declining (if any)",
    "adm_end_declined": "Thank the respondent politely for their time and leave.",
    "adm_id_scan": "Scan the barcode on the farmer promoter's card",
    "adm_adm1": "Province", "adm_adm2": "District", "adm_adm3": "Village",
    "rsp_name": "Respondent's first name and family name",
    "rsp_sex": "Is the respondent male or female?",
    "rsp_age": "How old is the respondent?",
    "rsp_lang": "Which languages does the respondent speak?",
    "rsp_phone1": "Respondent's phone number",
    "rsp_recontact": "May we use this phone number to call you again in future?",
    "rsp_recontact_number": "Another phone number of the respondent (optional)",
    "pro_exp_years": "How long have you been a farmer promoter (years)?",
    "eco_assets": "Does your household have any means of transport?",
    "pro_expertise_crop": "Which crops do you know most about?",
    "frm_typology": "Are you a banana farmer?",
    "kno_self_level": "How much do you know about banana farming?",
    "kno_symptoms": "Can you tell me all the symptoms of BXW that you know?",
    "kno_info_source": "In your village, how do you get information about BXW?",
    "use_supported_n": "On average, how many people did you advise about BXW in the last 3 months?",
    "exp_training": ("In the past 2 years, have you received training or instructions on banana farming from the government "
                     "or private sector? Who gave it to you?"),
    "exp_training_n": "How many times?",
    "pro_given_training": ("In the past 2 years, have you given training or instructions on banana farming? To whom?"),
    "pro_given_training_n": "How many times?",
    "pro_given_training_recency": "When did you last give a training on banana farming?",
    "kno_advice_content": "What advice do you give farmers when they tell you, or you see, that there is BXW in their field?",
    "tec_dev_used_ever": "Which of these ICT devices have you ever used?",
    "tec_hh_devices": "Which of these ICT devices do you or another member of your household own?",
    "tec_dev_used_30d": "Which of these ICT devices have you used in the last 30 days?",
    "tec_phone_own": "Do you have a mobile phone?",
    "tec_phone_type": "What kind of phone?",
    "tec_phone_brand": "Which phone brand do you (or your household) have?",
    "tec_airtime_1w": "Did you have airtime on your phone last week?",
    "tec_net_data_use": "Do you use the internet on your mobile phone?",
    "tec_spend_month": "On average, how much do you spend on calls per month (RWF)?",
    "use_purpose_general": "Which of these mobile phone functions do you use at least once a month?",
    "use_barrier_service": "What barriers do you face in using ICT devices for agricultural services?",
    "per_useful_ext": "As a farmer promoter, how useful do you find these mobile services?",
    "nds_ict_usecase": ("Can you think of ways ICT devices such as mobile phones could help control and prevent BXW in your "
                        "banana fields or those of other farmers?"),
    "pro_work_phone": "In your work as a farmer promoter, do you use your mobile phone to exchange information with farmers in your village?",
    "pro_work_phone_why": "Which phone functions do you use to exchange information with farmers?",
    "per_wtp": "Would you be willing to pay to receive information or knowledge through such a channel?",
    "per_wtp_amount": ("How much would you pay per month to receive information on banana farming and alerts on banana "
                       "production in your area (RWF)?"),
    "cls_recruit_partner": "As a farmer promoter, would you be happy to join us in this project?",
    "cls_recruit_train": ("Would you be ready to be trained on modern mobile-phone technology to collect and share information, "
                          "and to spend time encouraging farmers to show you everywhere there is BXW in your village?"),
}
REHINT = {
    "adm_consent_script": "You may read this text to the respondent to explain the study before asking for consent.",
    "adm_consent": "If the answer is NO, respect it and end the interview.",
    "rsp_name": "Write the names as correctly as possible.",
    "rsp_sex": "You may observe this; it is not necessary to ask.",
    "rsp_age": "Whole number, no decimals.",
    "pro_exp_years": "At least one decimal, e.g. 1.1 or 1.5.",
    "pro_expertise_crop": "Name at least three crops.",
    "use_supported_n": "Enter 0 if the respondent advised nobody.",
    "tec_spend_month": "Whole number, no decimals.",
    "per_wtp_amount": "Whole number, no decimals.",
}
RELEVANT = {
    "adm_consent_script": "", "adm_consent": "", "adm_consent_undstd": "",
    "pro_given_training_n": "${pro_given_training}!='none'", "pro_given_training_recency": "${pro_given_training}!='none'",
    "exp_training_n": "${exp_training}!='none'",
    "tec_phone_type": "${tec_phone_own}='yes'", "tec_phone_brand": "${tec_phone_own}='yes'",
    "tec_airtime_1w": "${tec_phone_own}='yes' or ${fpb_phone_used_3m}='yes'",
    "tec_net_data_use": "${tec_phone_own}='yes' or ${fpb_phone_used_3m}='yes'",
    "per_wtp_amount": "${per_wtp}='yes'", "rsp_recontact_number": "",
}
GROUP_LABELS = {"adm": "Consent and location", "rsp": "Respondent profile", "pro": "Experience as a farmer promoter",
                "eco": "Household transport", "frm": "Banana farming", "kno": "Knowledge of banana and BXW",
                "exp": "Extension received", "tec": "ICT devices and the mobile phone",
                "use": "Advising farmers and using the phone", "per": "Views on mobile services",
                "nds": "ICT against BXW", "cls": "Closing"}
SETTINGS = {"form_title": "ICT4BXW Farmer Promoter Baseline Survey (built from SSV blocks)", "form_id": "fpb_ssv",
            "version": "2026100501", "default_language": "English (en)", "style": "pages"}


def main():
    assemble_form(ORDER, os.path.join(HERE, "fpb_from_blocks.xlsx"), SETTINGS, drop=drop_set(ORDER, KEEP),
                  replace_lists=REPLACE_LISTS, extensions=EXTENSIONS, extension_choices=EXTENSION_CHOICES,
                  relabel=RELABEL, rehint=REHINT, relevant_edits=RELEVANT, group_labels=GROUP_LABELS,
                  set_cols={"adm_mode": {"default": "in_person"}, "adm_adm1": {"required": "yes"},
                            "adm_adm2": {"choice_filter": "adm1=${adm_adm1}", "required": "yes"},
                            "adm_adm3": {"choice_filter": "adm2=${adm_adm2}"},
                            "pro_exp_years": {"type": "decimal"}, "rsp_lang": {"required": "yes"},
                            "use_supported_n": {"constraint": NONNEG[0], "constraint_message::English (en)": NONNEG[1]}},
                  move={"adm_consent_undstd": "adm_consent_script", "adm_consent_reexplain": "adm_consent_undstd",
                        "rsp_phone1": "rsp_lang_oth", "pro_work_phone": "pro_given_training_bxw_recency",
                        "pro_work_phone_why": "pro_work_phone", "tec_phone_brand": "fpb_phone_used_3m",
                        "tec_phone_brand_oth": "tec_phone_brand", "tec_sim_own": "tec_phone_brand_oth",
                        "tec_operator": "tec_sim_own", "tec_operator_oth": "tec_operator",
                        "tec_dev_used_ever": "tec", "tec_hh_devices": "tec_dev_used_ever"})


if __name__ == "__main__":
    main()
