#!/usr/bin/env python3
"""Assemble the ICT4BXW Scaling Champion follow-up, version 2 (Rwanda, phone
monitoring; vocabulary source code SCF) from the Question Library blocks.

The source form (Ona) is two phone checklists in one: the RAB technician first
selects the survey type. The scaling champion (SC) survey is the NSC
fortnightly checklist (app status, registrations and diagnoses in the last two
weeks, peer sharing, challenges, phone and app problems, the technician's
rating and actions) with two additions: the SC's follow-up of his or her
scaling enablers (SE), and the farmers those enablers approached. The SE
survey identifies the enabler and the SC the enabler works with, corrects the
enabler's details, and asks one triangulation question.

How the source maps onto the vocabulary — the reference design for the
supervision cascade (mon_cascade, sources: SCF):

  * the survey type is rsp_role (champion / enabler) and routes the form, as
    in PSF; the SC is picked from the province roster (rsp_roster_id, the
    same names and codes as PSF) with an "other" fallback for name and phone;
  * the SC checklist follows NSC variable for variable: tec_app_functional,
    mon_tool_status, mon_reg_* and mon_diag_* (gate + total + _m + _f),
    mon_peer_share_*, the SC's challenges (nsc_challenges, NSC's study
    extension, kept so the two follow-ups pool), mon_device_audit,
    mon_app_audit, mon_rated_ability, mon_issue_open / _resolved,
    mon_action_taken;
  * "has the SC followed up the assigned enablers?" and "how many did the SC
    call and support?" are mon_cascade and mon_cascade_n; the farmers the
    enablers approached are a third mon_activity count, mon_engage_* (the
    vocabulary's "farmer engagements"); the enabler's side of the cascade
    ("has a farmer promoter called you about the farmers you trained?") is
    mon_cascade_confirm;
  * in the SE survey the respondent is the enabler: rsp_name, rsp_phone2 for
    the alternative number, and the district, sector, cell and village as
    adm_adm2 ... adm_adm5 (Rwanda levels, as in EF1); the SC the enabler
    works with is the study extension scf_champion, on the roster list. The
    source's "if the information is correct, fill the current information"
    is a hint.

Recodes against the source: "Inform Charles Mwizerwa for assistance" is
'escalate' with a generic label (mon_issue_log names no individual); the
village of the SC in the SC survey is adm_adm5, the respondent's village.

Output: scf_from_blocks.xlsx   (validate: xls2xform scf_from_blocks.xlsx /tmp/t.xml)
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import build_nsc_form as nsc  # noqa: E402
import build_psf_form as psf  # noqa: E402
from ssvlib import assemble_form, load_block, r  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
ORDER = ["01_ssv_adm", "02_ssv_rsp", "04_ssv_tec", "23_ssv_mon", "13_ssv_cls"]
STRUCTURAL = {"begin_group", "end_group", "begin_repeat", "end_repeat"}
KEEP = {"adm_enum_id", "adm_enum_id_oth", "adm_mode", "adm_adm1", "adm_adm2", "adm_adm3", "adm_adm4",
        "rsp_role", "rsp_roster_id", "rsp_name", "rsp_program_id", "rsp_phone1", "rsp_phone2",
        "tec_app_functional",
        "mon_tool_status", "mon_reg_2w", "mon_reg_total", "mon_reg_m", "mon_reg_f", "mon_cascade", "mon_cascade_n",
        "mon_peer_share", "mon_peer_share_n", "mon_device_audit", "mon_app_audit", "mon_rated_ability",
        "mon_issue_open", "mon_issue_resolved", "mon_action_taken", "mon_action_taken_oth",
        "cls_enum_comment"}

SC, SE = "${rsp_role}='champion'", "${rsp_role}='enabler'"
PHONE = ("regex(., '^0[0-9]{9}$')", "10 digits starting with 0")
CHECK = "If the information we have is correct, enter it again."

EXTENSIONS = {
    "adm_adm4": [r("text", "adm_adm5", "Village where the respondent lives", required="yes",
                   hint="Champion survey: the champion's village. Enabler survey: the enabler's village. " + CHECK)],
    "rsp_roster_id": [r("text", "rsp_name", "Write his/her name", required="yes",
                        hint="Enabler survey: the correct name of the scaling enabler you are calling. " + CHECK,
                        relevant=f"({SC} and ${{rsp_roster_id}}='other') or {SE}")],
    "rsp_phone1": [
        r("select_one rsp_roster_id", "scf_champion", "Select the scaling champion the enabler works with",
          relevant=SE, required="yes", cfilter="adm1=${adm_adm1} or adm1=''"),
        r("text", "scf_champion_oth", "Write the scaling champion's name", relevant="${scf_champion}='other'", required="yes"),
        r("text", "scf_champion_phone", "Primary phone number of the scaling champion", hint="Start with zero, e.g. 0732901692.",
          relevant="${scf_champion}='other'", constraint=PHONE[0], cmsg=PHONE[1]),
        r("text", "scf_champion_village", "Village where the scaling champion lives", relevant=SE)],
    "rsp_phone2": [r("select_one yes_no", "mon_cascade_confirm",
                     "Has a farmer promoter called you to ask how many banana farmers you trained on controlling and "
                     "preventing BXW in your village?", relevant=SE, required="yes")],
    "mon_reg_f": nsc.EXTENSIONS["mon_reg_f"],
    "mon_cascade_n": [
        r("select_one yes_no", "mon_engage_2w", "During the last two weeks, were the scaling enablers under the SC's "
          "supervision able to approach farmers?", required="yes"),
        r("integer", "mon_engage_total", "During the last two weeks, how many farmers in total were engaged by the scaling "
          "enablers assigned to the SC?", relevant="${mon_engage_2w}='yes'", required="yes",
          hint="Ask the SC to add up the numbers in their records: each enabler visits farmers in his/her village.",
          constraint=". >= 0 and . <= 1000", cmsg="0-1000"),
        nsc.count("mon_engage_m", "... of whom male farmers", "${mon_engage_total}", "${mon_engage_2w}='yes'"),
        r("integer", "mon_engage_f", "... of whom female farmers", relevant="${mon_engage_2w}='yes'", required="yes",
          constraint=nsc.SPLIT(("mon_engage_m", "mon_engage_total")), cmsg="Male + female must equal the total")],
    "mon_peer_share_n": nsc.EXTENSIONS["mon_peer_share_n"],
    "mon_device_audit": nsc.EXTENSIONS["mon_device_audit"],
    "mon_app_audit": nsc.EXTENSIONS["mon_app_audit"],
}

REPLACE_LISTS = {
    "enumerators": [("mwizerwa", "Charles Mwizerwa")] + [o for o in nsc.REPLACE_LISTS["enumerators"]
                                                        if o[0] not in ("mwizerwa", "other")]
                   + [("uwera", "Uwera Emma"), ("other", "Other (specify)")],
    "adm1": nsc.REPLACE_LISTS["adm1"],
    "rsp_role": [("champion", "Scaling champions follow-up survey"), ("enabler", "Scaling enablers follow-up survey")],
    "rsp_roster_id": psf.REPLACE_LISTS["rsp_roster_id"],
    "mon_device_audit": nsc.REPLACE_LISTS["mon_device_audit"],
    "mon_app_audit": nsc.REPLACE_LISTS["mon_app_audit"],
    "mon_action_taken": [o if o[0] != "escalate" else ("escalate", "Inform the project coordinator for assistance")
                         for o in nsc.REPLACE_LISTS["mon_action_taken"]],
}

RELABEL = dict(nsc.RELABEL)
RELABEL.update({
    "adm_enum_id": "RAB technician's name",
    "rsp_role": "Enumerator: select the type of survey that you are going to conduct",
    "adm_adm1": "Select one province",
    "adm_adm2": "District where the scaling enabler lives", "adm_adm3": "Sector where the scaling enabler lives",
    "adm_adm4": "Cell where the scaling enabler lives",
    "rsp_phone2": "Other alternative phone number of the scaling enabler, if any",
    "rsp_program_id": "ID of the new scaling champion or of the scaling enabler",
    "mon_peer_share": ("During the last two weeks, did the scaling enablers under the SC's supervision and the SC exchange "
                       "information about the value and use of the BXW tool with other farmer promoters?"),
    "mon_peer_share_n": ("In the last two weeks, how many peer farmer promoters did the SC share information about the BXW App "
                         "and other tools with (including those reached by the assigned enablers)?"),
    "mon_cascade": "Has the scaling champion been able to follow up with the assigned scaling enablers in the last two weeks?",
    "mon_cascade_n": "How many scaling enablers did the scaling champion call and support in the last two weeks?",
    "mon_action_taken": "Technician: briefly, which actions did you take to solve the challenges or problems reported by the SC?",
})
REHINT = dict(nsc.REHINT)
REHINT.update({"rsp_phone2": "If the phone number we have is correct, enter it again.",
               "adm_adm2": CHECK, "adm_adm3": CHECK, "adm_adm4": CHECK,
               "mon_peer_share_n": "Exclude the scaling enablers under his/her supervision.",
               "mon_cascade_n": "Each scaling champion has 5-10 scaling enablers to follow up."})
RELEVANT = dict(nsc.RELEVANT)
RELEVANT.update({"tec": SC, "mon": SC, "cls_enum_comment": SC,
                 # a respondent ID for everyone the roster does not cover; the roster value "other" is not an ID
                 "rsp_program_id": f"{SE} or ${{rsp_roster_id}}='other'",
                 "rsp_roster_id": SC, "rsp_phone1": f"{SC} and ${{rsp_roster_id}}='other'", "rsp_phone2": SE,
                 "adm_adm2": SE, "adm_adm3": SE, "adm_adm4": SE,
                 "mon_cascade_n": "${mon_cascade}='yes'"})
GROUP_LABELS = {"adm": "Technician, survey type and location", "rsp": "Respondent identification",
                "tec": "Section A: Scaling champion working status", "mon": "Sections A-D: Activity, phone, app and competency",
                "cls": "Closing"}
SETTINGS = {"form_title": "ICT4BXW Scaling Champion Follow-up V2 (built from SSV blocks)", "form_id": "scf_ssv",
            "version": "2026100501", "default_language": "English (en)", "style": "pages"}

# core fields this form goes without on purpose (assemble_form exempt=)
EXEMPT = {"adm_consent": "TO CONFIRM: the source form has no consent question; confirm the follow-up is consent-waived"}


def main():
    drop = {row[1] for stem in ORDER for row in load_block(stem)[0] if row[0] not in STRUCTURAL and row[1] not in KEEP}
    drop.add("rsp_name")  # re-inserted after rsp_roster_id, as the "other" fallback and the enabler's name
    count = {"required": "yes", "constraint": ". >= 0 and . <= 10", "constraint_message::English (en)": "0-10"}
    assemble_form(ORDER, os.path.join(HERE, "scf_from_blocks.xlsx"), SETTINGS, drop=drop, exempt=EXEMPT, replace_lists=REPLACE_LISTS,
                  extensions=EXTENSIONS, extension_choices=nsc.EXTENSION_CHOICES, relabel=RELABEL, rehint=REHINT,
                  relevant_edits=RELEVANT, group_labels=GROUP_LABELS, gate="",
                  set_cols={"adm_mode": {"default": "phone"}, "adm_enum_id": {"required": "yes"}, "rsp_role": {"required": "yes"},
                            "adm_adm1": {"required": "yes"},
                            "adm_adm2": {"type": "text", "choice_filter": "", "required": "yes"},
                            "adm_adm3": {"type": "text", "choice_filter": "", "required": "yes"},
                            "adm_adm4": {"type": "text", "choice_filter": "", "required": "yes"},
                            "rsp_roster_id": {"choice_filter": "adm1=${adm_adm1} or adm1=''", "required": "yes"},
                            "rsp_phone1": {"required": "yes", "constraint": PHONE[0], "constraint_message::English (en)": PHONE[1]},
                            "rsp_phone2": {"constraint": PHONE[0], "constraint_message::English (en)": PHONE[1]},
                            "tec_app_functional": {"required": "yes"}, "mon_reg_2w": {"required": "yes"},
                            "mon_reg_total": {"required": "yes"}, "mon_reg_m": {"required": "yes"}, "mon_reg_f": {"required": "yes"},
                            "mon_cascade": {"required": "yes"}, "mon_cascade_n": count,
                            "mon_peer_share": {"required": "yes"},
                            "mon_peer_share_n": {"required": "yes", "constraint": ". >= 0 and . <= 200",
                                                 "constraint_message::English (en)": "0-200"},
                            "mon_device_audit": {"constraint": "not(selected(., 'none') and count-selected(.) > 1)",
                                                 "constraint_message::English (en)": "'None' cannot be combined"},
                            "mon_app_audit": {"constraint": "not(selected(., 'none') and count-selected(.) > 1)",
                                              "constraint_message::English (en)": "'None' cannot be combined"},
                            "mon_rated_ability": {"required": "yes"}, "mon_issue_open": {"required": "yes"}},
                  move={"rsp_role": "adm_enum_id_oth", "mon_issue_resolved": "mon_issue_open",
                        "mon_action_taken": "mon_issue_resolved", "mon_action_taken_oth": "mon_action_taken"})


if __name__ == "__main__":
    main()
