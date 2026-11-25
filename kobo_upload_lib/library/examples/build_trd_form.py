#!/usr/bin/env python3
"""Assemble the GIZ E4D-IITA-Olam LI project Demographic Information form
(Sironko and Bulambuli, Uganda; vocabulary source code TRD) from the Question
Library blocks.

The source (on KoboToolbox) is the short household-identification and roster
form that goes with the Tracer II survey: consent, interviewer, the Olam farmer
ID, district / subcounty / parish / village, household GPS, respondent and
household head, then household size by sex and age band.

How the source maps onto the vocabulary:

  * the roster uses exactly the Tracer II columns (hhd_size, hhd_n_m / hhd_n_f,
    hhd_age_u7 ... hhd_age_65p, each constrained to add up to the household
    size), so TRD and TR2 households stack in one table;
  * district is adm_adm1 with the Tracer II district codes; subcounty, parish
    and village are typed (the source has no lists for them);
  * the Olam farmer ID is rsp_program_id; the head's name (asked twice in the
    source, 1.9 and 2a.1) is asked once, as Tracer II's hhd_head_name.

Recodes against the source: the age band "25 and 64" is 25 to 64 years, and
"above 64" is 65 and above, as in Tracer II.

Output: trd_from_blocks.xlsx   (validate: xls2xform trd_from_blocks.xlsx /tmp/t.xml)
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from ssvlib import assemble_form, load_block, r  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
ORDER = ["01_ssv_adm", "02_ssv_rsp", "15_ssv_hhd", "13_ssv_cls"]
STRUCTURAL = {"begin_group", "end_group", "begin_repeat", "end_repeat"}
KEEP = {"adm_enum_id", "adm_enum_id_oth", "adm_mode", "adm_consent_script", "adm_consent", "adm_consent_decline",
        "adm_end_declined", "adm_adm1", "adm_adm2", "adm_adm3", "adm_adm4", "adm_gps",
        "rsp_program_id", "rsp_name", "hhd_head", "hhd_size", "cls_enum_comment"}
COUNT = ". >= 0"

EXTENSIONS = {
    "hhd_head": [r("text", "hhd_head_name", "1.9 Name of the household head", relevant="${hhd_head}='no'")],
    "hhd_size": [
        r("integer", "hhd_n_m", "2a.5 Total male", constraint=". >= 0 and . <= ${hhd_size}", cmsg="cannot exceed household size"),
        r("integer", "hhd_n_f", "2a.6 Total female", constraint=". + ${hhd_n_m} = ${hhd_size}",
          cmsg="male + female must equal household size"),
        r("integer", "hhd_age_u7", "2a.7 Aged under 7", constraint=COUNT, cmsg="0 or more"),
        r("integer", "hhd_age_7_14", "2a.8 Aged 7 to 14", constraint=COUNT, cmsg="0 or more"),
        r("integer", "hhd_age_15_24", "2a.9 Aged 15 to 24", constraint=COUNT, cmsg="0 or more"),
        r("integer", "hhd_age_25_64", "2a.10 Aged 25 to 64", constraint=COUNT, cmsg="0 or more"),
        r("integer", "hhd_age_65p", "2a.11 Aged 65 and above",
          constraint=". >= 0 and (. + ${hhd_age_u7} + ${hhd_age_7_14} + ${hhd_age_15_24} + ${hhd_age_25_64}) = ${hhd_size}",
          cmsg="age bands must add up to the household size")],
}
REPLACE_LISTS = {
    "enumerators": [("brian", "Brian"), ("flavia", "Flavia"), ("hellen", "Hellen"), ("scovia", "Scovia"),
                    ("raymond", "Raymond"), ("maimunah", "Maimunah"), ("joseph", "Joseph"), ("derrick", "Derrick"),
                    ("john_paul", "John Paul"), ("david", "David"), ("other", "Other (specify)")],
    "adm1": [("sironko", "Sironko"), ("bulambuli", "Bulambuli")],
}
RELABEL = {
    "adm_enum_id": "Name of interviewer",
    "adm_consent_script": ("Read to the respondent: this tracer survey determines the number of farmers brought into decent "
                           "employment and green jobs, and the number of people whose income increased by at least 10%. "
                           "The respondent must be the person most capable of answering: the household head, the spouse, "
                           "or any other adult household member."),
    "adm_consent": "Are you willing to participate in this interview?",
    "adm_consent_decline": "If no, give the reason(s) for declining",
    "adm_adm1": "1.3 District", "adm_adm2": "1.4 Subcounty", "adm_adm3": "1.5 Parish", "adm_adm4": "1.6 Village",
    "adm_gps": "1.7 Household GPS location",
    "rsp_program_id": "1.1 Olam farmer ID number",
    "rsp_name": "1.8 Name of the respondent",
    "hhd_head": "Is the respondent the household head?",
    "hhd_size": "2a.4 How many people live in your household?",
    "cls_enum_comment": "Interviewer: any comment on this interview",
}
REHINT = {"hhd_size": "Include only members who live there for at least 3 months per year.",
          "hhd_n_m": "Include only members who live there for at least 3 months per year."}
GROUP_LABELS = {"adm": "Section A: start and consent", "rsp": "1. Household identification",
                "hhd": "2a. Household roster", "cls": "Closing"}
SETTINGS = {"form_title": "GIZ E4D-IITA-Olam Demographic Information (built from SSV blocks)", "form_id": "trd_ssv",
            "version": "2026100501", "default_language": "English (en)", "style": "pages"}


def drop_set():
    """Every block question not kept, and every repeat not kept."""
    rows = [row for stem in ORDER for row in load_block(stem)[0]]
    return ({row[1] for row in rows if row[0] not in STRUCTURAL and row[1] not in KEEP}
            | {row[1] for row in rows if row[0] == "begin_repeat" and row[1] not in KEEP})


def main():
    assemble_form(ORDER, os.path.join(HERE, "trd_from_blocks.xlsx"), SETTINGS, drop=drop_set(),
                  replace_lists=REPLACE_LISTS, extensions=EXTENSIONS, relabel=RELABEL, rehint=REHINT,
                  relevant_edits={"adm_consent_script": "", "adm_consent": "", "adm_gps": ""},
                  group_labels=GROUP_LABELS,
                  set_cols={"adm_mode": {"default": "in_person"}, "adm_adm1": {"required": "yes"},
                            "adm_adm2": {"type": "text", "choice_filter": ""}, "adm_adm3": {"type": "text", "choice_filter": ""},
                            "adm_adm4": {"type": "text", "choice_filter": ""}, "rsp_program_id": {"required": "yes"},
                            "hhd_size": {"required": "yes"}},
                  move={"rsp_program_id": "rsp"})


if __name__ == "__main__":
    main()
