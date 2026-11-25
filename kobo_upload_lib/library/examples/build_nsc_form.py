#!/usr/bin/env python3
"""Assemble the ICT4BXW Follow-up of New Scaling Champions (Rwanda, phone
monitoring; vocabulary source code NSC) from the Question Library blocks.

The source form (Ona) is a fortnightly checklist: a RAB technician calls a
newly trained scaling champion (SC) and records whether the BXW App works,
how many farmers the SC registered and how many BXW diagnoses he or she made
in the last two weeks (split by sex), how many peer farmer promoters the SC
told about the app and the 845 services, the challenges the SC faces, phone
and app problems, the technician's rating of the SC's ability, and what the
technician did to solve the problems.

How the source maps onto the vocabulary:

  * it is a monitoring form, not an interview: adm_mode is 'monitoring', so
    the consent questions do not apply and the groups are not consent-gated;
  * the SC is picked from the roster of the selected province
    (rsp_roster_id, filtered on adm_adm1) with an "other" fallback that asks
    for the name and phone;
  * the two-week counts follow the Monitoring pattern (mon_activity_note):
    a yes/no gate, a total, then _m and _f that must add up to the total —
    mon_reg_* for registration, mon_diag_* for diagnosis, mon_peer_share_*
    for peer sharing;
  * the phone and app problem lists are mon_device_audit and mon_app_audit;
    the corrective actions are mon_action_taken;
  * the SC's own challenges have no vocabulary variable: nsc_challenges.

Output: nsc_from_blocks.xlsx   (validate: xls2xform nsc_from_blocks.xlsx /tmp/t.xml)
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from ssvlib import assemble_form, c, load_block, r  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
ORDER = ["01_ssv_adm", "02_ssv_rsp", "04_ssv_tec", "23_ssv_mon", "13_ssv_cls"]
STRUCTURAL = {"begin_group", "end_group", "begin_repeat", "end_repeat"}
KEEP = {"adm_enum_id", "adm_enum_id_oth", "adm_mode", "adm_adm1", "adm_adm4",
        "rsp_roster_id", "rsp_name", "rsp_program_id", "rsp_phone1",
        "tec_app_functional",
        "mon_tool_status", "mon_reg_2w", "mon_reg_total", "mon_reg_m", "mon_reg_f", "mon_peer_share", "mon_peer_share_n",
        "mon_device_audit", "mon_app_audit", "mon_rated_ability", "mon_issue_open", "mon_issue_resolved",
        "mon_action_taken", "mon_action_taken_oth",
        "cls_enum_comment"}

# scaling champions trained in each province (the source lists them per province)
CHAMPIONS = {
    "south": ["Kwezi Azarias", "Murwanashyaka Olighne", "Nkurunziza Vianney", "Gatsinzi Fabien", "Sibomana Emmanuel"],
    "north": ["Nsengiyumva Jean Claude", "Kwihangana Jean Bosco", "Havugimana Celestin", "Muhawenimana Agnes",
              "Mukambera Claudine", "Turatoye Felicien", "Banteziminsi Venantie", "Rwenzo Jean Claude", "Baseke Elias",
              "Nshogoza Edouard", "Dusabemariya Goreth", "Mukeshimana Theodosie"],
    "east": ["Munyaneza Jean Bosco", "Munyehirwe Lambert", "Kabayiza Jean Bosco", "Mutemberezi Alphonse",
             "Mukabugingo Immaculee", "Mutabazi Emmanuel", "Mpamije Daniel", "Manizabayo Jean de Dieu", "Gakwenzire Erneste"],
    "west": ["Ntamabyariro Jeanette", "Nkubidakoreka Stanislas", "Habyarimana Gratien"],
    "kigali": ["Ngendahimana Jean Damascene", "Uwimpundu Theophile"],
}


def count(name, label, total, relevant):
    return r("integer", name, label, relevant=relevant, required="yes", constraint=f". >= 0 and . <= {total}",
             cmsg="Cannot exceed the total")


SPLIT = lambda tot: f". + ${{{tot[0]}}} = ${{{tot[1]}}}"  # noqa: E731
EXTENSIONS = {
    "mon_reg_f": [
        r("select_one yes_no", "mon_diag_2w", "Has the scaling champion been able to diagnose BXW in the last two weeks?"),
        r("integer", "mon_diag_total", "How many BXW diagnoses were conducted in farmers' fields in the last two weeks?",
          hint="Check on the dashboard. Write 0 if the SC did not diagnose because the BXW App did not allow it.",
          relevant="${mon_diag_2w}='yes'", required="yes", constraint=". >= 0 and . <= 500", cmsg="0-500"),
        count("mon_diag_m", "... of which on male-managed farms", "${mon_diag_total}", "${mon_diag_2w}='yes'"),
        r("integer", "mon_diag_f", "... of which on female-managed farms", relevant="${mon_diag_2w}='yes'", required="yes",
          constraint=SPLIT(("mon_diag_m", "mon_diag_total")), cmsg="Male + female must equal the total")],
    "mon_peer_share_n": [
        count("mon_peer_share_m", "How many of those farmer promoters were male?", "${mon_peer_share_n}", "${mon_peer_share}='yes'"),
        r("integer", "mon_peer_share_f", "How many were female?", relevant="${mon_peer_share}='yes'", required="yes",
          constraint=SPLIT(("mon_peer_share_m", "mon_peer_share_n")), cmsg="Male + female must equal the total"),
        r("select_multiple nsc_challenges", "nsc_challenges", "What are the challenges faced by the scaling champion?",
          constraint="not(selected(., 'none') and count-selected(.) > 1)", cmsg="'No challenge' cannot be combined"),
        r("text", "nsc_challenges_oth", "Specify other challenges", relevant="selected(${nsc_challenges}, 'other')")],
    "mon_device_audit": [r("text", "mon_device_audit_oth", "Specify other challenges related to phone functionalities",
                           relevant="selected(${mon_device_audit}, 'other')")],
    "mon_app_audit": [r("text", "mon_app_audit_oth", "Specify other challenges related to BXW App functionalities",
                        relevant="selected(${mon_app_audit}, 'other')")],
    "rsp_roster_id": [r("text", "rsp_name", "Write his/her name", relevant="${rsp_roster_id}='other'", required="yes")],
}

REPLACE_LISTS = {
    "enumerators": [("uwimpuhwe", "Uwimpuhwe Joseph Marcellin"), ("kayumba", "Kayumba Alfred"), ("nishimwe", "Nishimwe Immaculee"),
                    ("nkunduwimye", "Nkunduwimye Jean Marie Vianney"), ("mukampunga", "Mukampunga Gertrude"),
                    ("karangwa", "Karangwa Frank"), ("tuyizere", "Tuyizere Lydie"), ("mwizerwa", "Charles Mwizerwa"),
                    ("other", "Other (specify)")],
    "adm1": [("south", "Southern Province (Amajyepfo)"), ("north", "Northern Province (Amajyaruguru)"),
             ("east", "Eastern Province (Iburasirazuba)"), ("west", "Western Province (Iburengerazuba)"), ("kigali", "Kigali")],
    "rsp_roster_id": [(f"sc_{p}_{i:02d}", n, p) for p, names in CHAMPIONS.items() for i, n in enumerate(names, 1)]
                     + [("other", "Other (Undi)", "")],
    "mon_device_audit": [("storage", "Overloaded phone storage"), ("storage_media", "Storage overloaded by pictures and videos"),
                         ("storage_yt", "Storage overloaded by YouTube videos"),
                         ("other_apps", "Other apps installed, exhausting memory and slowing the BXW App"),
                         ("reset", "Phone set-up completely changed"), ("screen", "Broken screen"),
                         ("software", "Software not updated"), ("missing", "Missing phone"),
                         ("hardware", "Phone not working due to damaged hardware"), ("none", "None"), ("other", "Other (specify)")],
    "mon_app_audit": [("internet", "Bad internet connection"), ("forgot", "SC forgot how to use the app"),
                      ("nav", "SC confused about which icon opens farmer registration"), ("outdated", "BXW App is not up to date"),
                      ("reg_only", "SC is able to register farmers only"), ("loading", "BXW App keeps loading"),
                      ("none", "None"), ("other", "Other (specify)")],
    "mon_action_taken": [("del_media", "Delete pictures and videos"), ("del_yt", "Delete YouTube videos"),
                         ("del_apps", "Delete applications that are not needed"), ("screen_care", "Advise to take care of the phone screen"),
                         ("report_theft", "Report the stolen phone to RIB / police"),
                         ("retrain", "Re-train the SC on using the BXW App (registering and diagnosing)"),
                         ("remind_reg", "Remind the SC of the app menus, especially the registration icon"),
                         ("remind_diag", "Remind the SC how to diagnose BXW with the app"), ("update_app", "Update the BXW App"),
                         ("update_phone", "Update the smartphone"), ("revisit", "Re-visit the SC in the field"),
                         ("plan", "Plan properly to solve the challenges"), ("escalate", "Inform Charles Mwizerwa for assistance"),
                         ("encourage", "Encourage the SC, who has no challenges"), ("other", "Other (specify)")],
}
EXTENSION_CHOICES = [c("nsc_challenges", n, lbl) for n, lbl in [
    ("digital", "Low digital knowledge"), ("network", "Bad network (connection or GPS)"), ("short_train", "Short training session"),
    ("no_followup", "Lack of physical follow-up"), ("ill", "SC is ill"), ("busy", "SC is busy"), ("unmotivated", "SC is not motivated"),
    ("replaced", "Trained SC replaced by another farmer promoter"), ("knowledge", "Lack of knowledge to perform the task"),
    ("refuse_app", "Farmers rejected the application"), ("no_allowance", "Lack of compensation for the time invested"),
    ("prefer_not", "SC prefers not to use the BXW App"), ("no_interest", "No interest in supporting this project"),
    ("none", "No challenge"), ("other", "Other (specify)")]]

RELABEL = {
    "adm_enum_id": "RAB technician's name", "adm_enum_id_oth": "Write your full name",
    "adm_adm1": "Province", "adm_adm4": "Village where the scaling champion lives",
    "rsp_roster_id": "Select the scaling champion (listed for the selected province)",
    "rsp_phone1": "Primary phone number of the new scaling champion",
    "rsp_program_id": "ID of the new scaling champion",
    "tec_app_functional": "Is the BXW App working well?",
    "mon_tool_status": "What are the challenges related to the BXW App not working?",
    "mon_reg_2w": "Has the scaling champion been able to register farmers in the last two weeks?",
    "mon_reg_total": "How many farmers did the SC register in the last two weeks?",
    "mon_reg_m": "... of whom male", "mon_reg_f": "... of whom female",
    "mon_peer_share": "During the last two weeks, did the SC share knowledge about the BXW App and the 845 services with other "
                      "farmer promoters in his/her location?",
    "mon_peer_share_n": "How many peer farmer promoters did the SC share information about the BXW App and other tools with?",
    "mon_device_audit": "What are the challenges related to phone functionalities that the SC encountered?",
    "mon_app_audit": "What are the challenges related to BXW App functionalities that the SC encountered?",
    "mon_rated_ability": "Technician: rate the scaling champion's ability to use the BXW App",
    "mon_issue_open": "Technician: from the overall discussion with this scaling champion, does he/she have any challenge?",
    "mon_issue_resolved": "Technician: were you able to solve the challenges or issues reported by the SC?",
    "mon_action_taken": "Technician: which actions did you take to solve the challenges reported by the SC?",
    "mon_action_taken_oth": "Technician: other action taken",
    "cls_enum_comment": "Technician: any comment on the overall discussion with this scaling champion",
}
REHINT = {
    "rsp_phone1": "Start with zero, e.g. 0732901692.",
    "tec_app_functional": "If the app is working, still double-check that the phone and the app functions work well.",
    "mon_reg_total": "Check on the dashboard. Write 0 if the SC registered no farmers.",
    "mon_peer_share": "Think about the BXW App and the 845 services for banana agronomy and BXW control and prevention.",
    "mon_peer_share_n": "Include those reached by the SC's scaling enablers; exclude the enablers themselves.",
    "mon_action_taken": "When updating the BXW App, make sure all pictures and videos are downloaded and the SC can log in.",
}
RELEVANT = {"mon_tool_status": "${tec_app_functional}='no'",
            # a respondent ID for everyone the roster does not cover; the roster value "other" is not an ID
            "rsp_program_id": "${rsp_roster_id}='other'",
            "mon_reg_m": "${mon_reg_2w}='yes'", "mon_reg_f": "${mon_reg_2w}='yes'"}
GROUP_LABELS = {"adm": "Technician and location", "rsp": "Scaling champion", "tec": "Section A: Working status",
                "mon": "Sections A-D: Activity, phone, app and competency", "cls": "Closing"}
SETTINGS = {"form_title": "ICT4BXW Follow-up of New Scaling Champions (built from SSV blocks)", "form_id": "nsc_ssv",
            "version": "2026100501", "default_language": "English (en)", "style": "pages"}

# core fields this form goes without on purpose (assemble_form exempt=)
EXEMPT = {"adm_consent": "monitoring checklist (adm_mode monitoring): consent-waived"}


def main():
    drop = {row[1] for stem in ORDER for row in load_block(stem)[0] if row[0] not in STRUCTURAL and row[1] not in KEEP}
    drop.add("rsp_name")  # re-inserted after rsp_roster_id, as the "other" fallback
    out = os.path.join(HERE, "nsc_from_blocks.xlsx")
    assemble_form(ORDER, out, SETTINGS, drop=drop, exempt=EXEMPT, replace_lists=REPLACE_LISTS, extensions=EXTENSIONS,
                  extension_choices=EXTENSION_CHOICES, relabel=RELABEL, rehint=REHINT, relevant_edits=RELEVANT,
                  group_labels=GROUP_LABELS, gate="",
                  set_cols={"adm_mode": {"default": "monitoring", "required": "yes"}, "adm_enum_id": {"required": "yes"},
                            "adm_adm1": {"required": "yes"}, "adm_adm4": {"type": "text", "required": "yes", "choice_filter": ""},
                            "rsp_roster_id": {"choice_filter": "adm1=${adm_adm1} or adm1=''", "required": "yes"},
                            "rsp_phone1": {"constraint": "regex(., '^0[0-9]{9}$')",
                                           "constraint_message::English (en)": "10 digits starting with 0"},
                            "tec_app_functional": {"required": "yes"}, "mon_reg_2w": {"required": "yes"},
                            "mon_reg_total": {"required": "yes"}, "mon_reg_m": {"required": "yes"}, "mon_reg_f": {"required": "yes"},
                            "mon_peer_share": {"required": "yes"},
                            "mon_peer_share_n": {"required": "yes", "constraint": ". >= 0 and . <= 200",
                                                 "constraint_message::English (en)": "0-200"},
                            "mon_device_audit": {"constraint": "not(selected(., 'none') and count-selected(.) > 1)",
                                                 "constraint_message::English (en)": "'None' cannot be combined"},
                            "mon_app_audit": {"constraint": "not(selected(., 'none') and count-selected(.) > 1)",
                                              "constraint_message::English (en)": "'None' cannot be combined"},
                            "mon_rated_ability": {"required": "yes"}, "mon_issue_open": {"required": "yes"}},
                  move={"mon_issue_resolved": "mon_issue_open", "mon_action_taken": "mon_issue_resolved",
                        "mon_action_taken_oth": "mon_action_taken"})


if __name__ == "__main__":
    main()
