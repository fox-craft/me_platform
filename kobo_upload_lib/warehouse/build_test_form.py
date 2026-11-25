#!/usr/bin/env python3
"""Build ssv_template_test.xlsx — a small XLSForm based on the SSV template,
whose data paths match the warehouse's crosswalk.csv exactly."""
from openpyxl import Workbook
from openpyxl.styles import Font

L = "label::English (en)"
H = "hint::English (en)"

SURVEY_COLS = ["type", "name", L, H, "required", "relevant",
               "constraint", "constraint_message::English (en)", "appearance",
               "choice_filter", "repeat_count", "parameters"]

def r(type_, name="", label="", hint="", required="", relevant="",
      constraint="", cmsg="", appearance="", cfilter="", rcount="", params=""):
    return [type_, name, label, hint, required, relevant,
            constraint, cmsg, appearance, cfilter, rcount, params]

AGE_C = ". = -98 or . = -99 or (. >= 16 and . <= 120)"
EDU_C = ". = -98 or . = -99 or (. >= 0 and . <= 25)"
POSNUM_C = ". = -98 or . = -99 or . >= 0"

survey = [
    # ---------- ADM ----------
    r("begin_group", "adm", "Administration"),
    r("select_one enumerators", "adm_enum_id", "Enumerator: select your name", required="yes"),
    r("select_one yes_no", "adm_consent",
      "Consent: the purpose, duration, confidentiality and voluntary nature of this interview "
      "have been explained. Does the respondent agree to participate?",
      hint="Read the consent script in full before recording the answer.", required="yes"),
    r("select_one mode", "adm_mode", "How is this interview administered?", required="yes"),
    r("select_one adm1", "adm_adm1", "Province", required="yes"),
    r("select_one adm2", "adm_adm2", "District", required="yes",
      cfilter="adm1=${adm_adm1}"),
    r("text", "adm_adm3", "Sector"),
    r("select_one arm", "adm_study_arm", "Study arm of this interview",
      hint="From the sample list — do not ask the respondent."),
    r("end_group"),
    # ---------- RSP ----------
    r("begin_group", "rsp", "Respondent identification", relevant="${adm_consent}='yes'"),
    r("text", "rsp_roster_id", "Respondent roster ID",
      hint="From the participant list; leave blank if unlisted."),
    r("text", "rsp_program_id", "Program/beneficiary ID", hint="If the respondent has one."),
    r("select_one sex", "rsp_sex", "Sex of respondent", required="yes"),
    r("integer", "rsp_age", "Age in completed years", required="yes",
      constraint=AGE_C, cmsg="16-120, or -98 refused / -99 don't know"),
    r("integer", "rsp_educ_years", "Completed years of schooling",
      constraint=EDU_C, cmsg="0-25, or -98 refused / -99 don't know"),
    r("select_one role", "rsp_role", "Respondent category", required="yes"),
    r("end_group"),
    # ---------- TEC ----------
    r("begin_group", "tec", "Technology access", relevant="${adm_consent}='yes'"),
    r("select_one yes_no", "tec_phone_own", "Do you own a phone personally?"),
    r("select_one phone_type", "tec_phone_type", "What type of phone do you own?",
      relevant="${tec_phone_own}='yes'"),
    r("select_one s11", "tec_net_voice",
      "How is the voice/SMS network quality at your plot or workplace?"),
    r("end_group"),
    # ---------- KNO ----------
    r("begin_group", "kno", "Knowledge and awareness", relevant="${adm_consent}='yes'"),
    r("select_one yes_no", "kno_problem_seen_12m",
      "Have you observed the problem in your own farm in the last 12 months?"),
    r("select_multiple symptoms", "kno_symptoms",
      "Which symptoms of the problem can you name?",
      hint="Do NOT read the options. Tick all the respondent mentions."),
    r("select_multiple tools", "kno_tool_aware",
      "Which tools or services for this problem do you know?",
      hint="Read the options."),
    r("end_group"),
    # ---------- EXP ----------
    r("begin_group", "exp", "Program exposure", relevant="${adm_consent}='yes'"),
    r("select_one yes_no", "exp_registered", "Are you registered in the program?"),
    r("integer", "exp_visit_times", "How many program visits have you received?",
      relevant="${exp_registered}='yes'", constraint=POSNUM_C,
      cmsg="0 or more, or -98 / -99"),
    r("end_group"),
    # ---------- USE ----------
    r("begin_group", "use", "Usage and adoption", relevant="${adm_consent}='yes'"),
    r("select_one yes_no", "use_ever_own",
      "Have you ever used the tool successfully in your own context?"),
    r("select_one s9", "use_freq", "How often do you use the tool?",
      hint="S9 frequency scale. Read the options."),
    r("select_multiple nonuse", "use_nonuse_reason",
      "Why do you not use the tool, or use it rarely?",
      relevant="${use_freq}='0' or ${use_freq}='1' or ${use_freq}='2'"),
    r("end_group"),
    # ---------- PER ----------
    r("begin_group", "per", "Perceptions", relevant="${adm_consent}='yes'"),
    r("select_one s4", "per_useful_ext",
      "To what extent is the tool useful for your production?", hint="S4 extent scale."),
    r("select_one s13", "per_conf_advice",
      "How confident are you to approach your advisor for advice?", hint="S13."),
    r("select_one yes_no", "per_wtp", "Would you pay to access this service?"),
    r("integer", "per_wtp_amount", "How much would you pay per month (local currency)?",
      relevant="${per_wtp}='yes'", constraint=POSNUM_C, cmsg="0 or more, or -98 / -99"),
    r("end_group"),
    # ---------- OUT ----------
    r("begin_group", "out", "Outcomes", relevant="${adm_consent}='yes'"),
    r("select_one s4", "out_impact_production",
      "What impact has the tool had on your production?", hint="S4."),
    r("select_multiple practices", "out_practice_prevent",
      "Which prevention practices have you adopted since the intervention?"),
    r("select_one s16", "out_contrib_pct",
      "What share of the change do you attribute to the tool?", hint="S16 contribution band."),
    r("end_group"),
    # ---------- ECO ----------
    r("begin_group", "eco", "Economics", relevant="${adm_consent}='yes'"),
    r("integer", "eco_rev_product_12m",
      "Revenue from selling the product in the last 12 months (local currency)",
      hint="0 = never sold; -99 = doesn't recall.",
      constraint=POSNUM_C, cmsg="0 or more, or -98 / -99"),
    r("select_one s17", "eco_share_ag_12m",
      "What share of household income came from agriculture in the last 12 months?", hint="S17."),
    r("end_group"),
    # ---------- NET (with repeat) ----------
    r("begin_group", "net", "Social network", relevant="${adm_consent}='yes'"),
    r("integer", "net_gen_n",
      "With how many people did you discuss the subject in the last 3 months?",
      constraint=". >= 0 and . <= 5", cmsg="0-5 (list at most five people)"),
    r("begin_repeat", "net_alters", "Person discussed with", rcount="${net_gen_n}"),
    r("text", "alter_name", "Name or identifier of this person", required="yes"),
    r("select_one sex", "alter_sex", "Sex of this person"),
    r("select_one alter_role", "alter_role", "Role of this person"),
    r("select_one s21", "alter_freq", "How often do you discuss with this person?", hint="S21."),
    r("select_one s22", "alter_trust", "How much do you trust this person's advice?", hint="S22."),
    r("end_repeat"),
    r("end_group"),
    # ---------- CLS ----------
    r("begin_group", "cls", "Closing"),
    r("text", "cls_enum_comment", "Enumerator: observations about this interview",
      appearance="multiline"),
    r("end_group"),
]

CHOICE_COLS = ["list_name", "name", L, "adm1"]
def c(lst, name, label, adm1=""):
    return [lst, name, label, adm1]

choices = [
    c("yes_no", "yes", "Yes"), c("yes_no", "no", "No"),
    c("sex", "female", "Female"), c("sex", "male", "Male"),
    c("mode", "in_person", "In person"), c("mode", "phone", "Phone (CATI)"),
    c("mode", "online", "Online self-administered"),
    c("arm", "control", "Control"), c("arm", "intervention", "Intervention"),
    c("enumerators", "enum_01", "Enumerator 01"),
    c("enumerators", "enum_02", "Enumerator 02"),
    c("enumerators", "enum_03", "Enumerator 03"),
    c("enumerators", "other", "Other"),
    c("adm1", "north", "Northern Province"), c("adm1", "south", "Southern Province"),
    c("adm2", "musanze", "Musanze", "north"), c("adm2", "burera", "Burera", "north"),
    c("adm2", "huye", "Huye", "south"), c("adm2", "nyanza", "Nyanza", "south"),
    c("role", "farmer", "Farmer"), c("role", "farmer_promoter", "Farmer promoter"),
    c("role", "agronomist", "Agronomist"), c("role", "other", "Other"),
    c("phone_type", "basic", "Basic phone"), c("phone_type", "feature", "Feature phone"),
    c("phone_type", "smartphone", "Smartphone"),
    c("symptoms", "yellowing", "Yellowing of leaves"),
    c("symptoms", "wilting", "Wilting"),
    c("symptoms", "premature_ripening", "Premature ripening"),
    c("symptoms", "other", "Other"),
    c("tools", "app", "Project app"), c("tools", "chatbot", "WhatsApp chatbot"),
    c("tools", "helpline", "Helpline / short code"), c("tools", "none", "None"),
    c("nonuse", "no_smartphone", "No smartphone"),
    c("nonuse", "airtime_cost", "Airtime/data too expensive"),
    c("nonuse", "no_skill", "Do not know how to use it"),
    c("nonuse", "other", "Other"),
    c("practices", "debudding", "De-budding"),
    c("practices", "tool_disinfection", "Disinfecting tools"),
    c("practices", "clean_material", "Clean planting material"),
    c("practices", "none", "None"),
    c("alter_role", "co_village_farmer", "Farmer in my village"),
    c("alter_role", "other_village_farmer", "Farmer in another village"),
    c("alter_role", "trader", "Trader"), c("alter_role", "extension", "Extension agent"),
    c("alter_role", "other", "Other"),
    # scales
    *[c("s4", str(v), l) for v, l in
      [(5, "Very high extent"), (4, "High extent"), (3, "Moderate extent"),
       (2, "Low extent"), (1, "Very low extent"), (0, "Not at all")]],
    *[c("s9", str(v), l) for v, l in
      [(7, "Daily"), (6, "At least 3 days a week"), (5, "Weekly"), (4, "Every two weeks"),
       (3, "Monthly"), (2, "Rarely"), (1, "Very rarely"), (0, "Never")]],
    *[c("s11", str(v), l) for v, l in
      [(5, "Very good, always works"), (4, "Good, mostly works"),
       (3, "Fair, sometimes fails"), (2, "Poor, often fails"),
       (1, "Very poor, almost never works")]],
    *[c("s13", str(v), l) for v, l in
      [(5, "Very confident"), (4, "Confident"), (3, "Somewhat confident"),
       (2, "Slightly confident"), (1, "Not at all confident")]],
    *[c("s16", str(v), l) for v, l in
      [(4, "81-100%"), (3, "51-80%"), (2, "50%"), (1, "1-49%"), (0, "0%")]],
    *[c("s17", str(v), l) for v, l in
      [(0, "0%"), (1, "1-10%"), (2, "11-40%"), (3, "41-60%"),
       (4, "61-90%"), (5, "91-100%")]],
    c("s17", "-99", "Don't know"),
    *[c("s21", str(v), l) for v, l in
      [(5, "Daily or almost daily"), (4, "A few times a week"), (3, "About once a week"),
       (2, "About once a month"), (1, "Less than monthly"), (0, "Never")]],
    *[c("s22", str(v), l) for v, l in
      [(5, "Completely"), (4, "Mostly"), (3, "Moderately"), (2, "Slightly"),
       (1, "Not at all")]],
]

settings_cols = ["form_title", "form_id", "version", "default_language", "style"]
settings = [["SSV Template Test Form", "ssv_template_test", "2026100501",
             "English (en)", "pages"]]

wb = Workbook()
bold = Font(bold=True, name="Arial")
normal = Font(name="Arial")

def fill(ws, cols, rows):
    ws.append(cols)
    for cell in ws[1]:
        cell.font = bold
    for row in rows:
        ws.append(row)
    for line in ws.iter_rows(min_row=2):
        for cell in line:
            cell.font = normal
    for i, col in enumerate(cols, 1):
        width = 14
        if col in (L, H, "relevant", "constraint"):
            width = 46
        ws.column_dimensions[ws.cell(row=1, column=i).column_letter].width = width

ws = wb.active; ws.title = "survey";  fill(ws, SURVEY_COLS, survey)
ws = wb.create_sheet("choices");      fill(ws, CHOICE_COLS, choices)
ws = wb.create_sheet("settings");     fill(ws, settings_cols, settings)

wb.save("ssv_template_test.xlsx")
print("written ssv_template_test.xlsx",
      f"({len(survey)} survey rows, {len(choices)} choices)")
