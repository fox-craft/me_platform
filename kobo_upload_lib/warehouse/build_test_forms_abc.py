#!/usr/bin/env python3
"""Build the three-form standardization test suite:

  ssv_tpl_a_adoption.xlsx   — TPL-A tool-adoption follow-up
                              (adds per_ease + cmp_prefer_by_purpose to the
                              crosswalk; carries use_voice_notes, a NEW concept
                              deliberately NOT in the crosswalk yet)
  ssv_tpl_b_baseline.xlsx   — TPL-B baseline household
                              (HHD/FRM/FSN/ECO; frm_livestock repeat group;
                              PLANTED DEFECT: 'use_frequency' instead of the
                              canonical 'use_freq' — deliberately unmapped)
  ssv_tpl_c_monitoring.xlsx — TPL-C agent monitoring
                              (consent-waived administrative mode; MON module
                              with sex-disaggregated counts, total = m + f)
"""
from openpyxl import Workbook
from openpyxl.styles import Font

L = "label::English (en)"
H = "hint::English (en)"
CM = "constraint_message::English (en)"

SURVEY_COLS = ["type", "name", L, H, "required", "relevant", "constraint", CM,
               "appearance", "choice_filter", "repeat_count", "calculation"]

def r(type_, name="", label="", hint="", required="", relevant="",
      constraint="", cmsg="", appearance="", cfilter="", rcount="", calc=""):
    return [type_, name, label, hint, required, relevant,
            constraint, cmsg, appearance, cfilter, rcount, calc]

AGE_C = ". = -98 or . = -99 or (. >= 16 and . <= 120)"
EDU_C = ". = -98 or . = -99 or (. >= 0 and . <= 25)"
POS_C = ". = -98 or . = -99 or . >= 0"

ADM_CORE = [
    r("begin_group", "adm", "Administration"),
    r("select_one enumerators", "adm_enum_id", "Enumerator: select your name", required="yes"),
    r("select_one yes_no", "adm_consent",
      "Consent: purpose, duration, confidentiality and voluntary participation "
      "explained. Does the respondent agree to participate?", required="yes"),
    r("select_one mode", "adm_mode", "How is this interview administered?", required="yes"),
    r("select_one adm1", "adm_adm1", "Province", required="yes"),
    r("select_one adm2", "adm_adm2", "District", required="yes", cfilter="adm1=${adm_adm1}"),
    r("select_one arm", "adm_study_arm", "Study arm", hint="From the sample list."),
    r("end_group"),
]

CLS = [
    r("begin_group", "cls", "Closing"),
    r("text", "cls_enum_comment", "Enumerator: observations", appearance="multiline"),
    r("end_group"),
]

CONSENTED = "${adm_consent}='yes'"

# ---------------------------------------------------------------- Form A ----
FORM_A = ADM_CORE + [
    r("begin_group", "rsp", "Respondent identification", relevant=CONSENTED),
    r("text", "rsp_program_id", "Program/beneficiary ID"),
    r("select_one sex", "rsp_sex", "Sex of respondent", required="yes"),
    r("integer", "rsp_age", "Age in completed years", required="yes",
      constraint=AGE_C, cmsg="16-120, or -98 / -99"),
    r("select_one role", "rsp_role", "Respondent category", required="yes"),
    r("end_group"),
    r("begin_group", "use", "Usage and adoption", relevant=CONSENTED),
    r("select_one yes_no", "use_ever_own", "Have you ever used the tool in your own context?"),
    r("select_one s9", "use_freq", "How often do you use the tool?", hint="S9."),
    r("select_multiple nonuse", "use_nonuse_reason", "Why rarely or never?",
      relevant="${use_freq}='0' or ${use_freq}='1' or ${use_freq}='2'"),
    r("select_one yes_no", "use_voice_notes",
      "Do you use voice notes to report problems to your advisor?",
      hint="NEW CONCEPT — candidate for a later vocabulary version (not in v1.2); intentionally unmapped."),
    r("end_group"),
    r("begin_group", "per", "Perceptions", relevant=CONSENTED),
    r("select_one s4", "per_useful_ext", "How useful is the tool for your production?", hint="S4."),
    r("select_one s8", "per_ease", "Overall, how easy is the tool to use?", hint="S8."),
    r("end_group"),
    r("begin_group", "out", "Outcomes", relevant=CONSENTED),
    r("select_one s4", "out_impact_production", "Impact of the tool on your production?", hint="S4."),
    r("select_multiple practices", "out_practice_prevent", "Prevention practices adopted?"),
    r("end_group"),
    r("begin_group", "cmp", "Comparison", relevant=CONSENTED),
    r("select_one tools", "cmp_prefer_by_purpose",
      "Which tool would you prefer for diagnosis?"),
    r("end_group"),
] + CLS

# ---------------------------------------------------------------- Form B ----
FORM_B = ADM_CORE + [
    r("begin_group", "rsp", "Respondent identification", relevant=CONSENTED),
    r("text", "rsp_roster_id", "Roster ID"),
    r("text", "rsp_program_id", "Program/beneficiary ID"),
    r("select_one sex", "rsp_sex", "Sex of respondent", required="yes"),
    r("integer", "rsp_age", "Age in completed years", required="yes",
      constraint=AGE_C, cmsg="16-120, or -98 / -99"),
    r("integer", "rsp_educ_years", "Completed years of schooling",
      constraint=EDU_C, cmsg="0-25, or -98 / -99"),
    r("select_one role", "rsp_role", "Respondent category", required="yes"),
    r("end_group"),
    r("begin_group", "hhd", "Household demography", relevant=CONSENTED),
    r("select_one yes_no", "hhd_head", "Are you the head of this household?"),
    r("integer", "hhd_size", "How many people live in this household?",
      hint="Members resident at least 3 months per year.",
      constraint=". >= 1 and . <= 30", cmsg="1-30"),
    r("end_group"),
    r("begin_group", "frm", "Farm profile", relevant=CONSENTED),
    r("decimal", "frm_land_cultivated", "Area cultivated in the last 12 months (hectares)",
      constraint=". = -98 or . = -99 or (. >= 0 and . <= 100)", cmsg="0-100 ha, or -98 / -99"),
    r("select_multiple crops", "frm_crops", "Which crops do you grow?"),
    r("integer", "frm_livestock_n", "How many kinds of livestock do you keep?",
      constraint=". >= 0 and . <= 5", cmsg="0-5"),
    r("begin_repeat", "frm_livestock", "Livestock kept", rcount="${frm_livestock_n}"),
    r("select_one species", "lvstk_species", "Species", required="yes"),
    r("integer", "lvstk_n", "How many do you keep?", required="yes",
      constraint=". >= 1 and . <= 500", cmsg="1-500"),
    r("end_repeat"),
    r("end_group"),
    r("begin_group", "fsn", "Food security", relevant=CONSENTED),
    r("select_multiple months", "fsn_hunger_months",
      "In which months last year did the household have less food than needed?"),
    r("end_group"),
    r("begin_group", "eco", "Economics", relevant=CONSENTED),
    r("integer", "eco_rev_product_12m", "Revenue from the main product, last 12 months",
      hint="0 = never sold; -99 = doesn't recall.", constraint=POS_C, cmsg="0+, or -98 / -99"),
    r("select_one s17", "eco_share_ag_12m", "Share of income from agriculture?", hint="S17."),
    r("end_group"),
    r("begin_group", "use", "Usage", relevant=CONSENTED),
    r("select_one yes_no", "use_ever_own", "Have you ever used the tool in your own context?"),
    # PLANTED DEFECT: canonical name is use_freq. Kept wrong on purpose so the
    # unmapped-paths check (checks.sql #1) has something real to catch.
    r("select_one s9", "use_frequency", "How often do you use the tool?", hint="S9 — DEFECT."),
    r("end_group"),
    r("begin_group", "per", "Perceptions", relevant=CONSENTED),
    r("select_one s4", "per_useful_ext", "How useful is the tool for your production?", hint="S4."),
    r("end_group"),
] + CLS

# ---------------------------------------------------------------- Form C ----
FORM_C = [
    r("begin_group", "adm", "Administration"),
    r("select_one enumerators", "adm_enum_id", "Technician: select your name", required="yes"),
    r("calculate", "adm_mode", calc="'monitoring'"),
    r("select_one adm1", "adm_adm1", "Province", required="yes"),
    r("select_one adm2", "adm_adm2", "District", required="yes", cfilter="adm1=${adm_adm1}"),
    r("end_group"),
    r("begin_group", "rsp", "Agent identification"),
    r("select_one agents", "rsp_roster_id", "Scaling champion (from roster)", required="yes"),
    r("select_one sex", "rsp_sex", "Sex of the agent", required="yes"),
    r("select_one role", "rsp_role", "Agent role", required="yes"),
    r("end_group"),
    r("begin_group", "tec", "Device"),
    r("select_one yes_no", "tec_app_functional",
      "Is the app installed and working on the agent's device?",
      hint="Verify on the device, do not just ask."),
    r("end_group"),
    r("begin_group", "mon", "Monitoring"),
    r("text", "mon_tool_status", "Describe the problem with the tool",
      relevant="${tec_app_functional}='no'", appearance="multiline"),
    r("select_one yes_no", "mon_reg_2w",
      "Did the agent register any farmers in the last two weeks?",
      hint="Check on the dashboard."),
    r("integer", "mon_reg_total", "Total farmers registered (last 2 weeks)",
      relevant="${mon_reg_2w}='yes'", required="yes",
      constraint=". >= 0 and . <= 500", cmsg="0-500"),
    r("integer", "mon_reg_m", "... of whom male", relevant="${mon_reg_2w}='yes'",
      required="yes", constraint=". >= 0 and . <= ${mon_reg_total}",
      cmsg="Cannot exceed the total"),
    r("integer", "mon_reg_f", "... of whom female", relevant="${mon_reg_2w}='yes'",
      required="yes", constraint=". + ${mon_reg_m} = ${mon_reg_total}",
      cmsg="Male + female must equal the total"),
    r("select_one s26", "mon_rated_ability",
      "Technician: rate the agent's ability to use the tool", hint="S26, rater = enumerator."),
    r("select_one yes_no", "mon_issue_open", "Does the agent have an unresolved challenge?"),
    r("select_multiple actions", "mon_action_taken", "Corrective actions taken",
      relevant="${mon_issue_open}='yes'"),
    r("end_group"),
] + CLS

# ---------------------------------------------------------------- choices ----
CHOICE_COLS = ["list_name", "name", L, "adm1"]
def c(lst, name, label, adm1=""):
    return [lst, name, label, adm1]

SCALES = {
    "s4":  [(5, "Very high extent"), (4, "High extent"), (3, "Moderate extent"),
            (2, "Low extent"), (1, "Very low extent"), (0, "Not at all")],
    "s8":  [(4, "Very easy"), (3, "Somewhat easy"), (2, "Somewhat difficult"),
            (1, "Very difficult")],
    "s9":  [(7, "Daily"), (6, "At least 3 days a week"), (5, "Weekly"), (4, "Every two weeks"),
            (3, "Monthly"), (2, "Rarely"), (1, "Very rarely"), (0, "Never")],
    "s17": [(0, "0%"), (1, "1-10%"), (2, "11-40%"), (3, "41-60%"),
            (4, "61-90%"), (5, "91-100%")],
    "s26": [(5, "Very high"), (4, "High"), (3, "Moderate"), (2, "Low"), (1, "Very low")],
}

CHOICES = [
    c("yes_no", "yes", "Yes"), c("yes_no", "no", "No"),
    c("sex", "female", "Female"), c("sex", "male", "Male"),
    c("mode", "in_person", "In person"), c("mode", "phone", "Phone (CATI)"),
    c("arm", "control", "Control"), c("arm", "intervention", "Intervention"),
    c("enumerators", "enum_01", "Enumerator 01"), c("enumerators", "enum_02", "Enumerator 02"),
    c("enumerators", "enum_03", "Enumerator 03"), c("enumerators", "other", "Other"),
    c("adm1", "north", "Northern Province"), c("adm1", "south", "Southern Province"),
    c("adm2", "musanze", "Musanze", "north"), c("adm2", "burera", "Burera", "north"),
    c("adm2", "huye", "Huye", "south"), c("adm2", "nyanza", "Nyanza", "south"),
    c("role", "farmer", "Farmer"), c("role", "farmer_promoter", "Farmer promoter"),
    c("role", "scaling_champion", "Scaling champion"), c("role", "other", "Other"),
    c("tools", "app", "Project app"), c("tools", "chatbot", "WhatsApp chatbot"),
    c("tools", "helpline", "Helpline / short code"),
    c("nonuse", "no_smartphone", "No smartphone"),
    c("nonuse", "airtime_cost", "Airtime/data too expensive"),
    c("nonuse", "no_skill", "Do not know how to use it"), c("nonuse", "other", "Other"),
    c("practices", "debudding", "De-budding"),
    c("practices", "tool_disinfection", "Disinfecting tools"),
    c("practices", "clean_material", "Clean planting material"), c("practices", "none", "None"),
    c("crops", "banana", "Banana"), c("crops", "coffee", "Coffee"),
    c("crops", "beans", "Beans"), c("crops", "maize", "Maize"),
    c("crops", "cassava", "Cassava"), c("crops", "other", "Other"),
    c("species", "cattle", "Cattle"), c("species", "goats", "Goats"),
    c("species", "sheep", "Sheep"), c("species", "pigs", "Pigs"),
    c("species", "poultry", "Poultry"), c("species", "rabbits", "Rabbits"),
    c("months", m.lower(), m) if False else None,  # placeholder replaced below
]
CHOICES = [x for x in CHOICES if x]
for m in ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
          "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]:
    CHOICES.append(c("months", m.lower(), m))
CHOICES.append(c("months", "none", "None"))
for i in range(1, 7):
    CHOICES.append(c("agents", f"sc_{i:03d}", f"Scaling champion {i:03d}"))
CHOICES += [
    c("actions", "retrain", "Re-trained on the tool"),
    c("actions", "free_storage", "Freed device storage"),
    c("actions", "update_app", "Updated the app"),
    c("actions", "escalate", "Escalated to project support"),
    c("actions", "follow_up_visit", "Planned a follow-up visit"),
]
for lst, opts in SCALES.items():
    for v, lab in opts:
        CHOICES.append(c(lst, str(v), lab))
CHOICES.append(c("s17", "-99", "Don't know"))

FORMS = [
    ("ssv_tpl_a_adoption",   "SSV TPL-A Adoption Follow-up", FORM_A),
    ("ssv_tpl_b_baseline",   "SSV TPL-B Baseline Household", FORM_B),
    ("ssv_tpl_c_monitoring", "SSV TPL-C Agent Monitoring",   FORM_C),
]
VERSION = "2026100501"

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
        ws.column_dimensions[ws.cell(row=1, column=i).column_letter].width = \
            46 if col in (L, H, "relevant", "constraint", CM) else 15

for form_id, title, survey in FORMS:
    wb = Workbook()
    ws = wb.active; ws.title = "survey";  fill(ws, SURVEY_COLS, survey)
    ws = wb.create_sheet("choices");      fill(ws, CHOICE_COLS, CHOICES)
    ws = wb.create_sheet("settings")
    fill(ws, ["form_title", "form_id", "version", "default_language", "style"],
         [[title, form_id, VERSION, "English (en)", "pages"]])
    wb.save(f"{form_id}.xlsx")
    print(f"written {form_id}.xlsx ({len(survey)} survey rows)")
