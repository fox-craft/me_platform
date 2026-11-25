#!/usr/bin/env python3
"""Assemble the Post-ICT4BXW Scaling Champion / Scaling Enabler follow-up
(Rwanda, phone; vocabulary source code PSF) from the Question Library blocks.

The source form (Ona) is two short phone surveys in one: the caller first
selects the survey type, then the province and the scaling champion (SC) from
that province's list. The SC survey asks whether the SC still supports farmers
with the BXW App, why not, whether the app still works and is still used,
which functions and when last, the challenges, motivation and what would
motivate, and whether a RAB technician has been in touch. The scaling enabler
(SE) survey identifies the SE working with the selected SC, then asks whether
the SE completed the phone training, used the skills to support farmers, how
many farmers and who, why not, technician contact and motivation.

How the source maps onto the vocabulary:

  * the survey type is rsp_role (champion / enabler) and routes the form, as
    in EF1: a question both surveys ask is asked once, so it lands in one
    column (reasons for not supporting farmers, technician contact,
    motivation, the respondent's village);
  * the SC is picked from the roster of the selected province (rsp_roster_id,
    filtered on adm_adm1) with an "other" fallback that asks for the name and
    phone, as in NSC; the roster codes are the champion's name, so they do not
    collide with NSC's codes for a different cohort;
  * in the SE survey the respondent is the enabler (rsp_name, rsp_phone2 for
    the alternative number, adm_adm2 for the district); the champion the SE
    works with is the study extension psf_champion, on the same roster list;
  * "did you ever use the BXW App to support farmers?" is use_ever_others for
    the SC, and "did you use the skills from the training?" is
    out_skills_applied for the SE; the reasons for either "no" are
    use_nonuse_reason;
  * the phone training is exp_training (yes/no, as in SNS), the farmers
    supported in 6 months use_supported_n with use_supported_n_names, the
    last use of the app use_last, motivation per_motiv_continue with the
    wanted motivators in nds_motivators, technician contact exp_support_12m;
  * "still using the app", the functions used recently and the challenges
    have no vocabulary variable: psf_still_use, psf_functions_used and
    psf_challenges.

Recodes against the source: the 18 options for the last use of the app (this
week ... 2019) are the S20 recency bands: this week and two weeks ago are
'within the last month', one and two months ago '1 to under 3 months', 3-5
months '3 to under 6 months', 6-11 months '6 to under 12 months', and the
years 2019-2023 '12 months or more'. The SE's "is the information correct?"
checks are hints, not questions.

Output: psf_from_blocks.xlsx   (validate: xls2xform psf_from_blocks.xlsx /tmp/t.xml)
"""
import os
import sys
import unicodedata

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from ssvlib import CODES, assemble_form, c, load_block, r  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
ORDER = ["01_ssv_adm", "02_ssv_rsp", "06_ssv_exp", "09_ssv_out", "07_ssv_use", "04_ssv_tec", "08_ssv_per",
         "12_ssv_nds", "13_ssv_cls"]
STRUCTURAL = {"begin_group", "end_group", "begin_repeat", "end_repeat"}
KEEP = {"adm_enum_id", "adm_enum_id_oth", "adm_mode", "adm_adm1", "adm_adm2", "adm_adm4",
        "rsp_role", "rsp_roster_id", "rsp_name", "rsp_program_id", "rsp_phone1", "rsp_phone2",
        "exp_training", "exp_support_12m",
        "use_ever_others", "use_nonuse_reason", "use_nonuse_reason_oth", "use_last", "use_supported_n", "use_supported_n_names",
        "tec_app_functional", "out_skills_applied", "per_motiv_continue", "nds_motivators", "nds_motivators_oth",
        "cls_enum_comment"}

# scaling champions per province, as listed in the source ("Undi" = other)
CHAMPIONS = {
    "south": ["Banguwiha Justin", "Basomingera Yowasi", "Batamuriza Rosette", "Bavumiraguye Martin", "Christine Mukasambuye",
              "Gahongayire Claudine", "Girukubonye Noel", "Hafashimana Cyriaque", "Havugimana Jean Pierre", "Matabaro Jean Claude",
              "Mikantwari Marie Josee", "Mujawimana Secondine", "Mukabasinga Nadifa", "Mukagasana Marrine", "Mukagasana Odette",
              "Mukagatare Verda", "Mukamazera Jacqueline", "Mukankusi Aloysie", "Mukashyaka Donathile", "Mukeshimana Violette",
              "Murekatete Claudine", "Musabyemariya Vestine", "Musabyimana Verena", "Mutungirehe Helene", "Niyigena Edith",
              "Niyombaza Alfred", "Niyomufasha Elisabeth", "Niyonsaba Theresie", "Nkamicaniye Aimable", "Nkundabagenzi Emmanuel",
              "Nshimiyimana Emmanuel", "Nshimiyingabo Abdance", "Ntahobavukira Elisaphan", "Nyirahubakimana Daphrose",
              "Nyiramana Mediatrice", "Nyiramugisha Agnes", "Nyiransabimana Francine", "Nyirimana Julien", "Nzamurambaho Alphonse",
              "Nzanywayimana Jean Marie Vianney", "Rukundo Emmanuel", "Sibomana Jean Baptiste", "Siboniyo Ferdinand",
              "Simbayobewe Emmanuel", "Uwamahoro Alphonsine", "Uwambajimana Violette", "Uwizeramungu Perpetue", "Uwizeyimana Anysie",
              "Vuguziga Theoneste"],
    "north": ["Bagwaneza Beatrice", "Bakunzibake Téléshpole", "Banyangabose Eugene", "Benimana Antoine", "Buhorobuhoro Clarisse",
              "Habyarimana Pierre Celestin", "Icyobanziriye Sebastian", "Minani Charles", "Mufahindurwa Sostene",
              "Mukagahutu Claudine", "Mukamusana Maliyane", "Mukansanga Odette", "Munyamahoro Straton", "Munyaneza Elysee",
              "Munyankindi Hassan", "Mutuyimana Rachel", "Mutuyimana Elisabeth", "Ndayayo Josua", "Ngirunkunda Felicien",
              "Nirere Augustine", "Nsanzabaganwa Valens", "Ntawuruhunga Froduard", "Numutesi Suzana", "Nyirahabimana Theresie",
              "Nyiramajyambere Philomene", "Nyiransabimana Marie Grace", "Nzabonimpa Andre", "Nzamenyimana John", "Nzeyimana James",
              "Ruvugabigwi Nikodemu", "Uwimana Cecile", "Uwimanikunda Julienne", "Yankurije Angelique"],
    "east": ["Bazatsinda Bosco", "Byukusenge Emmanuel", "Gafurama Innocent", "Hategekimana Samuel", "Havugimana Emmanuel",
             "Hitimana Ildephonse", "Ingabire Elysée", "Kagaba Felicien", "Kambanda Jean Bosco", "Muhawenimana Francine",
             "Mujawingoma Alexie", "Mukaferesi Beatrice", "Mukaruzigana Lucie", "Munyabugingo Sylvestre", "Murenzi Emmanuel",
             "Musabyimana Augustin", "Mutezintabe Alphonsine", "Mutungirehe Bonaventure", "Muvunyi Jean Nepomuscene", "Namahoro Olive",
             "Ngarukiyintwari Faustin", "Nsengiyumva Etienne", "Ntamabyariro Elisee", "Nyirahabarugira Vestine",
             "Nyirandagijimana Josianne", "Rusanganwa Eugene", "Umutoni Mathilde", "Uwamariya Jeannette", "Uwibambe Marie",
             "Yankurije Jeanne"],
    "west": ["Bamporiki Emmanuel", "Bayavuge Jean Bosco", "Bicyerimana Thicien", "Dusabimana Marie Louise", "Habanabakize Elias",
             "Habumukiza Vedaste", "Hakizimana Etienne", "Hakizimana Edouald", "Iyamuremye Justin", "Kwizera Jean de Dieu",
             "Manirakiza Esperance", "Mateso Landourd", "Mugabushaka Eric", "Muhayimana Timotee", "Mukakarekezi Epiphanie",
             "Mukangoboka Marcelline", "Mukankwaya Jacquelline", "Mukashema Marie Louise", "Nabonimpa Modeste", "Ndagijimana Alphonse",
             "Ndagijimana Faustin", "Ngendahayo Vianney", "Ngirababyeyi Theoneste", "Niyonzima Theobald", "Nyandwi Immaculee",
             "Nyirabatware Clementine", "Nyirahiganiro Albertine", "Nyiraneza Marie", "Siboniyo Azalie", "Sikubwabo Emmanuel",
             "Sinibagiwe Innocent", "Twagiramungu Naasson", "Uwamahoro Valentine", "Uwineza Francine", "Uwitonze Epiphanie",
             "Uwizeyimana Genereuse"],
}


def slug(name):
    ascii_ = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode().lower()
    return "_".join("".join(ch if ch.isalnum() else " " for ch in ascii_).split())


SC, SE = "${rsp_role}='champion'", "${rsp_role}='enabler'"
PHONE = ("regex(., '^0[0-9]{9}$')", "10 digits starting with 0")
NONE_ALONE = ("not(selected(., 'none') and count-selected(.) > 1)", "'No challenge' cannot be combined")

EXTENSIONS = {
    "rsp_roster_id": [r("text", "rsp_name", "Write his/her name", required="yes",
                        hint="For an enabler survey: the name of the enabler you are calling.",
                        relevant="(${rsp_role}='champion' and ${rsp_roster_id}='other') or ${rsp_role}='enabler'")],
    "rsp_phone1": [
        r("select_one rsp_roster_id", "psf_champion", "Select the scaling champion the enabler works with",
          relevant=SE, required="yes", cfilter="adm1=${adm_adm1} or adm1=''"),
        r("text", "psf_champion_oth", "Write the scaling champion's name", relevant="${psf_champion}='other'", required="yes"),
        r("text", "psf_champion_phone", "Primary phone number of the scaling champion", hint="Start with zero, e.g. 0732901692.",
          relevant="${psf_champion}='other'", constraint=PHONE[0], cmsg=PHONE[1]),
        r("text", "psf_champion_village", "Village where the scaling champion lives", relevant=SE)],
    "tec_app_functional": [
        r("select_one yes_no", "psf_still_use", "Do you still use the BXW App for BXW control in your farm or in other people's farms?",
          relevant=SC, required="yes"),
        r("note", "psf_menu_reminder", "Remind him/her of the BXW App menu.", relevant=f"{SC} and ${{psf_still_use}}='yes'"),
        r("select_multiple psf_functions_used", "psf_functions_used", "What are the functions of the BXW App that you used recently?",
          relevant=f"{SC} and ${{psf_still_use}}='yes'"),
        r("text", "psf_functions_used_oth", "Other, specify", relevant="selected(${psf_functions_used}, 'other')"),
        r("select_multiple psf_challenges", "psf_challenges", "What are the major challenges you encounter with the BXW App?",
          relevant=SC, constraint=NONE_ALONE[0], cmsg=NONE_ALONE[1]),
        r("text", "psf_challenges_oth", "Other, specify", relevant="selected(${psf_challenges}, 'other')")],
}
EXTENSION_CHOICES = (
    [c("psf_functions_used", n, lbl) for n, lbl in [
        ("video", "BXW videos"), ("register", "Register farmers"), ("diagnose", "Diagnose BXW"),
        ("agronomy", "Agronomic information"), ("other", "Other (specify)")]]
    + [c("psf_challenges", n, lbl) for n, lbl in [
        ("phone_old", "Phone is old"), ("phone_broken", "Phone is broken"), ("app_outdated", "BXW App is not updated"),
        ("airtime", "Lack of airtime"), ("app_slow", "Low speed of the BXW App"), ("motivation", "Lack of motivation"),
        ("digital", "Low digital knowledge"), ("network", "Bad network (connection or GPS)"), ("short_train", "Short training session"),
        ("no_followup", "Lack of physical follow-up"), ("ill", "SC is ill"), ("busy", "SC is busy"), ("unmotivated", "SC is not motivated"),
        ("replaced", "Trained SC / FP replaced by another FP"), ("knowledge", "Lack of knowledge to perform the task"),
        ("refuse_app", "Farmers rejected the application"), ("no_allowance", "Lack of compensation for the time invested"),
        ("prefer_not", "I prefer not to use the BXW App"), ("no_interest", "I am not interested in supporting this project"),
        ("none", "No challenge"), ("other", "Other (specify)")]]
)
REPLACE_LISTS = {
    "enumerators": [("mwizerwa", "Charles Mwizerwa"), ("tuyizere", "Tuyizere Lydie"), ("uwayezu", "Uwayezu Emmanuel"),
                    ("other", "Other (specify)")],
    "adm1": [("south", "Southern Province (Amajyepfo)"), ("north", "Northern Province (Amajyaruguru)"),
             ("east", "Eastern Province (Iburasirazuba)"), ("west", "Western Province (Iburengerazuba)"), ("kigali", "Kigali")],
    "rsp_role": [("champion", "Scaling champions follow-up survey"), ("enabler", "Scaling enablers follow-up survey")],
    "rsp_roster_id": [(slug(n), n, p) for p, names in CHAMPIONS.items() for n in names] + [("other", "Other (Undi)", "")],
    "use_nonuse_reason": [
        ("no_incentive", "Little or no incentive, so I'm not motivated"),
        ("no_official", "I don't have any official communication from RAB or MINAGRI"),
        ("no_smartphone", "Don't have a functioning smartphone"), ("not_useful", "Don't find the BXW information useful"),
        ("not_major", "I don't think BXW is a major problem"), ("busy", "I am too busy"),
        ("weather_roads", "The weather and roads are a major limitation"),
        ("too_far", "The farms are too far and I can't afford transport"), ("forgot", "I completely forgot about this"),
        ("no_reason", "There's really no major reason"), ("other", "Other (specify)")],
    "nds_motivators": [("training", "Training"), ("phone", "Phone replacement"), ("airtime", "Provision of airtime"),
                       ("followup", "Physical follow-up"), ("app_speed", "Increase the speed of the BXW App"), ("other", "Other (specify)")],
}
RELABEL = {
    "adm_enum_id": "Enumerator", "adm_enum_id_oth": "Write your full name",
    "rsp_role": "Select the type of survey to be conducted",
    "adm_adm1": "Select one province", "adm_adm2": "Residence district of the scaling enabler",
    "rsp_roster_id": "Select the scaling champion (listed for the selected province)",
    "rsp_phone1": "Enter the primary phone number of the new scaling champion",
    "rsp_phone2": "Other alternative phone number of the scaling enabler, if any",
    "rsp_program_id": "ID of the new scaling champion or of the scaling enabler",
    "adm_adm4": "Village where the respondent lives",
    "use_ever_others": "Did you ever use the BXW App or other BXW tools to provide support to banana farmers in your village at all?",
    "exp_training": "Did you complete the training through phone calls on controlling and preventing BXW disease?",
    "out_skills_applied": "Did you use the skills that you acquired from the training to support banana farmers in your village?",
    "use_supported_n": "How many farmers have you supported in the past 6 months?",
    "use_supported_n_names": "Please provide their names and phone numbers so we can follow up",
    "use_nonuse_reason": "What are the major reasons you have not supported other farmers (with the tool, or with the skills acquired)?",
    "use_nonuse_reason_oth": "Other, specify",
    "tec_app_functional": "Is the BXW App still working on your phone?",
    "use_last": "When was the last time that you used the BXW App?",
    "per_motiv_continue": "Are you still motivated to support banana farmers (for a champion: using digital tools)?",
    "nds_motivators": "What do you think can motivate you to use the BXW App and support other farmers?",
    "nds_motivators_oth": "Other, specify",
    "exp_support_12m": ("In the past year, has any RAB technician contacted you to provide support on the use of digital tools "
                        "for BXW management?"),
    "cls_enum_comment": "Thank the respondent and end this survey. Any comment on the call?",
}
REHINT = {
    "rsp_phone1": "Start with zero, e.g. 0732901692.",
    "rsp_phone2": "If the phone number we have is correct, enter it again.",
    "adm_adm2": "If the information we have is correct, enter it again.",
    "adm_adm4": "For an enabler survey: the enabler's village. If the information we have is correct, enter it again.",
    "tec_app_functional": "If the app is working, still double-check that the phone and the app functions work well.",
    "use_last": ("This week or two weeks ago = within the last month; one or two months ago = 1 to under 3 months; "
                 "3-5 months = 3 to under 6; 6-11 months = 6 to under 12; 2023 or earlier = 12 months or more."),
    "per_motiv_continue": "Champion: to use digital tools to support farmers in Rwanda. Enabler: to continue supporting banana farmers in your village.",
    "use_supported_n": "",
}
NOT_SUPPORTING = f"({SC} and ${{use_ever_others}}='no') or ({SE} and ${{out_skills_applied}}='no')"
RELEVANT = {
    "rsp_roster_id": SC,
    # a respondent ID for everyone the roster does not cover; the roster value "other" is not an ID
    "rsp_program_id": f"{SE} or ${{rsp_roster_id}}='other'",
    "rsp_phone1": f"{SC} and ${{rsp_roster_id}}='other'", "rsp_phone2": SE, "adm_adm2": SE,
    "exp_training": SE, "out_skills_applied": SE,
    "use_supported_n": f"{SE} and ${{out_skills_applied}}='yes'", "use_supported_n_names": "${use_supported_n} > 0",
    "use_ever_others": SC, "use_nonuse_reason": NOT_SUPPORTING,
    "tec_app_functional": SC, "use_last": f"{SC} and ${{psf_still_use}}='yes'",
    "nds_motivators": SC,
}
GROUP_LABELS = {"adm": "Enumerator, survey type and province", "rsp": "Respondent identification",
                "exp": "Training (scaling enablers)", "out": "Using the skills (scaling enablers)", "use": "Supporting farmers",
                "tec": "The BXW App (scaling champions)", "per": "Motivation", "nds": "What would motivate you and technician contact",
                "cls": "Closing"}
SETTINGS = {"form_title": "Post-ICT4BXW SC/SE Follow-up (built from SSV blocks)", "form_id": "psf_ssv",
            "version": "2026100501", "default_language": "English (en)", "style": "pages"}

# core fields this form goes without on purpose (assemble_form exempt=)
EXEMPT = {"adm_consent": "TO CONFIRM: the source form has no consent question; confirm the follow-up is consent-waived"}


def main():
    rows = [row for stem in ORDER for row in load_block(stem)[0]]
    drop = ({row[1] for row in rows if row[0] not in STRUCTURAL and row[1] not in KEEP}
            | {row[1] for row in rows if row[0] == "begin_repeat" and row[1] not in KEEP})
    drop.add("rsp_name")  # re-inserted after rsp_roster_id, as the "other" fallback and the enabler's name
    assemble_form(ORDER, os.path.join(HERE, "psf_from_blocks.xlsx"), SETTINGS, drop=drop, exempt=EXEMPT, replace_lists=REPLACE_LISTS,
                  extensions={k: v for k, v in EXTENSIONS.items() if v}, extension_choices=EXTENSION_CHOICES,
                  relabel=RELABEL, rehint=REHINT, relevant_edits=RELEVANT, group_labels=GROUP_LABELS, gate="",
                  set_cols={"adm_mode": {"default": "phone"}, "adm_enum_id": {"required": "yes"}, "rsp_role": {"required": "yes"},
                            "adm_adm1": {"required": "yes"}, "adm_adm2": {"type": "text", "choice_filter": ""},
                            "adm_adm4": {"type": "text", "choice_filter": ""},
                            "rsp_roster_id": {"choice_filter": "adm1=${adm_adm1} or adm1=''", "required": "yes"},
                            "rsp_phone1": {"constraint": PHONE[0], "constraint_message::English (en)": PHONE[1]},
                            "rsp_phone2": {"constraint": f"{PHONE[0]}", "constraint_message::English (en)": PHONE[1]},
                            "exp_training": {"type": "select_one yes_no", "required": "yes"},
                            "out_skills_applied": {"required": "yes"}, "use_ever_others": {"required": "yes"},
                            "tec_app_functional": {"required": "yes"},
                            "use_supported_n": {"constraint": f"{CODES} or (. >= 0 and . <= 300)",
                                                "constraint_message::English (en)": "0-300, or -97 / -98 / -99"},
                            "per_motiv_continue": {"required": "yes"}, "exp_support_12m": {"required": "yes"}},
                  move={"rsp_role": "adm_enum_id_oth", "use_last": "psf_functions_used_oth",
                        "exp_support_12m": "nds_motivators_oth"})


if __name__ == "__main__":
    main()
