#!/usr/bin/env python3
"""Build the KoboToolbox Question Library block for Module ADM (Administration)
of the Standardized Survey Vocabulary v1.2.

Output: ssv_adm_block.xlsx — an XLSForm with survey + choices sheets and no
settings sheet, so that KoboToolbox imports it as a reusable *block*
(Library → Create Library Item → Upload an XLSForm). In the form builder,
"Add from Library" then drops the whole ADM group into any questionnaire.

Every question name and path is the vocabulary's canonical one, so a form
that includes this block feeds the warehouse spine unchanged
(adm/adm_consent, adm/adm_adm2, …). See README.md in this folder for what a
project must customize (enumerator roster, gazetteer, consent script text).

Helpers and shared scale lists live in ssvlib.py.
Validate after edits:  xls2xform ssv_adm_block.xlsx /tmp/adm.xml
"""
from ssvlib import r, c, S, write_block

CONSENT_SCRIPT = (
    "Read to the respondent: My name is [ENUMERATOR] and I work with [PROJECT / ORGANISATION]. "
    "We are conducting a survey about [SUBJECT] to [PURPOSE]. The interview takes about "
    "[DURATION] minutes. Your answers will be kept confidential and reported only in "
    "combination with other people's answers. Participation is voluntary: you may skip any "
    "question or stop at any time, and this will not affect any service or benefit you receive. "
    "Do you have any questions for me before we begin?"
)

ANON_NOTICE = (
    "This survey is anonymous. No name, phone number, ID or location that could identify you "
    "is collected. By continuing you agree that your answers may be used in aggregate."
)

SURVEY = [
    r("begin_group", "adm", "Administration",
      hint="Standardized Survey Vocabulary v1.2 — Module ADM. Keep question names unchanged."),

    # --- who is administering, and how --------------------------------------
    r("select_one enumerators", "adm_enum_id", "Enumerator: select your name",
      hint="From the project enumerator roster (replace the placeholder list in the choices sheet).",
      required="yes"),
    r("text", "adm_enum_id_oth", "Enumerator: specify your name",
      required="yes", relevant="${adm_enum_id}='other'"),
    r("select_one mode", "adm_mode", "How is this interview administered?", required="yes"),
    r("select_one yes_no", "adm_cati_time_ok",
      "Phone interview: does the respondent have about [DURATION] minutes available now?",
      hint="If no, arrange a call-back and end.", relevant="${adm_mode}='phone'"),
    r("select_one yes_no", "adm_cati_battery_ok",
      "Phone interview: is the respondent's phone sufficiently charged to complete the call?",
      relevant="${adm_mode}='phone'"),

    # --- anonymous mode flag (internal surveys only) --------------------------
    r("calculate", "adm_anon", calc="'no'"),   # set to 'yes' in the host form for anonymous-mode surveys
    r("note", "adm_anon_notice", ANON_NOTICE, relevant="${adm_anon}='yes'"),

    # --- consent ---------------------------------------------------------------
    r("note", "adm_consent_script", CONSENT_SCRIPT,
      hint="Replace the bracketed placeholders with the study's details before deployment.",
      relevant="${adm_anon}!='yes' and ${adm_mode}!='monitoring'"),
    r("select_one yes_no", "adm_consent", "Does the respondent agree to participate?",
      hint="Record the explicit answer. 'No' ends the interview after the next question.",
      required="yes", relevant="${adm_anon}!='yes' and ${adm_mode}!='monitoring'"),
    r("select_one yes_no", "adm_consent_undstd",
      "Comprehension check: does the respondent confirm they understood what was explained?",
      relevant="${adm_consent}='yes'"),
    r("note", "adm_consent_reexplain",
      "Re-explain the purpose, duration, confidentiality and the right to stop, in the respondent's own words. "
      "Then update the comprehension check above; if the respondent still does not understand, do not continue.",
      relevant="${adm_consent_undstd}='no'"),
    r("text", "adm_consent_decline", "Reason given for declining (if any)",
      hint="Optional. Record briefly, then thank the respondent and end.",
      relevant="${adm_consent}='no'", appearance="multiline"),
    r("note", "adm_end_declined",
      "Thank the respondent for their time. End the interview here — submit the form so the refusal is recorded.",
      relevant="${adm_consent}='no'"),

    # --- eligibility -----------------------------------------------------------
    r("select_one yes_no", "adm_eligible", "Is the respondent eligible for this survey?",
      hint="Criteria: [ELIGIBILITY CRITERIA, e.g. aged 16 or over; member of a participating household]. "
           "Set in the host form's instructions.",
      required="yes", relevant="${adm_consent}='yes'"),
    r("note", "adm_eligible_end",
      "The respondent is not eligible. If the sampling protocol allows a replacement respondent, "
      "end this form and start a new one for the replacement; otherwise thank the respondent and end.",
      relevant="${adm_eligible}='no'"),

    # --- machine-readable link to the program ID card (optional) --------------
    r("barcode", "adm_id_scan", "Scan the respondent's program ID card (if available)",
      hint="Optional. Leave blank if the respondent has no card; RSP module records the ID manually.",
      relevant="${adm_consent}='yes'"),

    # --- where -----------------------------------------------------------------
    r("select_one adm1", "adm_adm1", "Administrative level 1 (province)", required="yes"),
    r("select_one adm2", "adm_adm2", "Administrative level 2 (district)", required="yes",
      cfilter="adm1=${adm_adm1}"),
    r("select_one adm3", "adm_adm3", "Administrative level 3 (sector)",
      cfilter="adm2=${adm_adm2}"),
    r("select_one adm4", "adm_adm4", "Administrative level 4 (cell / village)",
      cfilter="adm3=${adm_adm3}"),
    r("select_one site_type", "adm_site_type", "Where is the interview taking place?"),
    r("geopoint", "adm_gps", "Record the GPS location of the interview or site",
      hint="Wait for accuracy below 10 m where possible. Not collected for phone or online interviews.",
      relevant="${adm_mode}='in_person' or ${adm_mode}='workshop'"),

    # --- sampling design -------------------------------------------------------
    r("select_one arm", "adm_study_arm", "Study arm",
      hint="From the sample list. Leave blank for studies without a control/intervention design."),

    r("end_group"),
]

CHOICES = S["yes_no"] + [
    # enumerator roster — PLACEHOLDER: replace with the project's roster, keep 'other'
    c("enumerators", "enum_01", "Enumerator 01"), c("enumerators", "enum_02", "Enumerator 02"),
    c("enumerators", "enum_03", "Enumerator 03"), c("enumerators", "other", "Other (specify)"),
    # administration mode
    c("mode", "in_person", "In person"), c("mode", "phone", "Phone (CATI)"),
    c("mode", "online", "Online, self-administered"), c("mode", "workshop", "Workshop / group setting"),
    c("mode", "monitoring", "Administrative monitoring (agent follow-up; consent waived)"),
    # site type
    c("site_type", "home", "Respondent's home"), c("site_type", "field", "Field / farm / plot"),
    c("site_type", "office", "Office"), c("site_type", "workshop", "Workshop venue"),
    c("site_type", "phone", "Phone (no physical site)"), c("site_type", "other", "Other"),
    # study arm
    c("arm", "control", "Control"), c("arm", "intervention", "Intervention"),
    # gazetteer — PLACEHOLDER: replace with the official cascade; keep the four list names
    c("adm1", "north", "Northern Province"), c("adm1", "south", "Southern Province"),
    c("adm2", "musanze", "Musanze", adm1="north"), c("adm2", "burera", "Burera", adm1="north"),
    c("adm2", "huye", "Huye", adm1="south"), c("adm2", "nyanza", "Nyanza", adm1="south"),
    c("adm3", "musanze_s1", "Sector A (placeholder)", adm2="musanze"),
    c("adm3", "burera_s1", "Sector B (placeholder)", adm2="burera"),
    c("adm3", "huye_s1", "Sector C (placeholder)", adm2="huye"),
    c("adm3", "nyanza_s1", "Sector D (placeholder)", adm2="nyanza"),
    c("adm4", "musanze_s1_c1", "Cell A1 (placeholder)", adm3="musanze_s1"),
    c("adm4", "burera_s1_c1", "Cell B1 (placeholder)", adm3="burera_s1"),
    c("adm4", "huye_s1_c1", "Cell C1 (placeholder)", adm3="huye_s1"),
    c("adm4", "nyanza_s1_c1", "Cell D1 (placeholder)", adm3="nyanza_s1"),
]

if __name__ == "__main__":
    write_block("ssv_adm_block.xlsx", SURVEY, CHOICES)
