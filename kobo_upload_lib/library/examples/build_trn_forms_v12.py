"""Assemble the two training forms from the SSV v1.2 Question Library blocks
(vocabulary/v1.2/library-blocks/), following the paper questionnaires
"Training Registration Form" (Part 1) and "Follow-up Survey: Practices
Applied" (Part 2).

Part 1, one submission per TRAINING: ADM + EVT (no PRG block).
  * adm_mode is a calculate 'event_report', so interview consent and interview
    location do not apply (declared in ssv_exempt); the participant list has its
    own consent, evt_list_consent.
  * evt_class and evt_type are fixed (capacity_development / training).
  * evt_project (paper A2) offers the platform's project codes, from
    vocabulary/v1.2/prg_options/projects.csv. The KPI and programme are not asked:
    the platform takes them from the indicator the form is mapped to.
  * evt_adm1 / evt_adm2 are text: the block's lists are placeholders and there is
    no gazetteer yet. evt_country lists Africa's countries as the platform names them.
  * "Form completed by" and its date go to adm_enum_id (text) and adm_date.

Part 2, one submission per PERSON interviewed: ADM + PRG + RSP + FRM.
  * SSV v1.2 has no practice questions. The repeat frm/frm_practice (prc_*) is the
    study extension already used by the Uganda and AOS forms, with the same paths
    as their crosswalk rows. A practice is recorded once per crop and season.
  * prg_kpi has no default: no platform KPI measures practices applied (M&E to decide).
  * adm_mode offers interview modes only, so consent cannot be skipped.
  * The paper marks interviewer name, interview date and training event ID
    "paper only", so they are not in the form.

Output: ../../forms/training-TRN/v1.2/{trn_registration,trn_followup}_from_blocks.xlsx
"""
import csv
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
from ssvlib import assemble_form, load_block, r, c, CODES  # noqa: E402

ROOT = os.path.join(HERE, "..", "..")
BLOCKS = os.path.join(ROOT, "vocabulary", "v1.2", "library-blocks")
OUT = os.path.join(ROOT, "forms", "training-TRN", "v1.2")
SSV_VERSION = "1.2.0"
FORM_VERSION = "2026113001"
REGISTRATION_VERSION = "2026120102"   # PRG block removed; DR Congo named as the platform does
L, H = "label::English (en)", "hint::English (en)"
CONSENT_PLACEHOLDER = "[Insert the project's approved consent statement here before deploying.]"

# (code, label): ISO 3166-1 alpha-3 codes, names exactly as the platform stores them (frontend/src/lib/geo/africa.ts)
COUNTRIES = [
    ("dza", "Algeria"), ("ago", "Angola"), ("ben", "Benin"), ("bwa", "Botswana"), ("bfa", "Burkina Faso"),
    ("bdi", "Burundi"), ("cpv", "Cabo Verde"), ("cmr", "Cameroon"), ("caf", "Central African Republic"),
    ("tcd", "Chad"), ("com", "Comoros"), ("cog", "Congo"), ("civ", "Côte d'Ivoire"),
    ("cod", "DR Congo"), ("dji", "Djibouti"), ("egy", "Egypt"), ("gnq", "Equatorial Guinea"),
    ("eri", "Eritrea"), ("swz", "Eswatini"), ("eth", "Ethiopia"), ("gab", "Gabon"), ("gmb", "Gambia"),
    ("gha", "Ghana"), ("gin", "Guinea"), ("gnb", "Guinea-Bissau"), ("ken", "Kenya"), ("lso", "Lesotho"),
    ("lbr", "Liberia"), ("lby", "Libya"), ("mdg", "Madagascar"), ("mwi", "Malawi"), ("mli", "Mali"),
    ("mrt", "Mauritania"), ("mus", "Mauritius"), ("mar", "Morocco"), ("moz", "Mozambique"), ("nam", "Namibia"),
    ("ner", "Niger"), ("nga", "Nigeria"), ("rwa", "Rwanda"), ("stp", "São Tomé and Príncipe"), ("sen", "Senegal"),
    ("syc", "Seychelles"), ("sle", "Sierra Leone"), ("som", "Somalia"), ("zaf", "South Africa"),
    ("ssd", "South Sudan"), ("sdn", "Sudan"), ("tza", "Tanzania"), ("tgo", "Togo"), ("tun", "Tunisia"),
    ("uga", "Uganda"), ("zmb", "Zambia"), ("zwe", "Zimbabwe"),
]

STRUCTURAL = {"begin_group", "end_group", "end_repeat"}


def drop_all_but(stems, keep):
    """Every question (and repeat, which goes with its contents) of these blocks that is not kept."""
    return {row[1] for stem in stems for row in load_block(stem, BLOCKS)[0]
            if row[0] not in STRUCTURAL and row[1] and row[1] not in keep}


def text(label=None, hint="", required=None, **cols):
    """set_cols for a select that becomes free text."""
    out = {"type": "text", "choice_filter": "", "hint::English (en)": hint, **cols}
    if label:
        out[L] = label
    if required is not None:
        out["required"] = required
    return out


def calculate(expression):
    return {"type": "calculate", "calculation": expression, "required": "", "relevant": "", "constraint": "",
            "choice_filter": "", "appearance": "", "default": "", L: "", H: ""}


# --------------------------------------------------------------------- Part 1

def projects():
    """(code, name) of the platform's projects."""
    path = os.path.join(ROOT, "vocabulary", "v1.2", "prg_options", "projects.csv")
    with open(path, newline="", encoding="utf-8") as f:
        return [(row["code"], row["name"]) for row in csv.DictReader(f)]


def registration():
    keep_adm = {"adm_enum_id", "adm_mode", "adm_date", "adm_ssv_version"}
    keep_evt = {
        "evt_id", "evt_id_note", "evt_project", "evt_class", "evt_type", "evt_title", "evt_start", "evt_end",
        "evt_delivery", "evt_focus", "evt_focus_oth", "evt_partner", "evt_partner_oth", "evt_partner_type",
        "evt_country", "evt_adm1", "evt_adm2", "evt_place", "evt_venue",
        "evt_attendance_n", "evt_listed_n", "evt_list_consent",
        "evt_participants", "evt_part_no", "rsp_name", "rsp_sex", "rsp_age_band", "pro_org_name", "pro_job_title",
        "rsp_phone1", "rsp_program_id",
    }
    exempt = {"adm_consent": "event report (adm_mode event_report): no interview; the participant list has its own consent, evt_list_consent",
              "adm_adm1": "event report: the location is the training venue, evt_country / evt_adm1 / evt_adm2"}
    not_virtual = "${evt_delivery}!='virtual'"
    assemble_form(
        ["01_ssv_adm", "25_ssv_evt"], os.path.join(OUT, "trn_registration_from_blocks.xlsx"),
        {"form_title": f"Training registration (SSV v{SSV_VERSION})", "form_id": "trn_registration_ssv120",
         "version": REGISTRATION_VERSION, "default_language": "English (en)", "style": "pages"},
        drop=drop_all_but(["01_ssv_adm"], keep_adm) | drop_all_but(["25_ssv_evt"], keep_evt) | {"evt_content"},   # nothing left in it
        exempt=exempt, blocks_dir=BLOCKS, gate="",
        group_labels={"adm": "Form", "evt": "About the training",
                      "evt_org": "Organiser", "evt_loc": "Venue", "evt_part": "Attendance and consent"},
        replace_lists={
            "evt_projects": projects(),
            "evt_partners": [("iita", "International Institute of Tropical Agriculture (IITA)"),
                             ("iiam", "Instituto de Investigação Agrária de Moçambique (IIAM)"),
                             ("capad", "Confédération des Associations des Producteurs Agricoles pour le Développement (CAPAD)"),
                             ("other", "Other (write the full name)")],
            "evt_country": [*COUNTRIES, ("other", "Other")],
        },
        relabel={
            "evt_project": "Which project organised or funded this training?", "evt_title": "What is the title of the training?",
            "evt_start": "On what date did the training start?", "evt_end": "On what date did the training end?",
            "evt_delivery": "How was the training delivered?", "evt_focus": "What was the training mainly about?",
            "evt_partner": "Which partner organised the training?", "evt_partner_oth": "Full name of the organising partner",
            "evt_partner_type": "What type of organization is that partner?",
            "evt_country": "In which country was the training held?",
            "evt_attendance_n": "How many people attended in total, including anyone not on the participant list?",
            "evt_listed_n": "How many people are on the participant list?",
            "evt_list_consent": ("Read the consent statement to the group: " + CONSENT_PLACEHOLDER +
                                 " Did the listed participants agree to their details being recorded?"),
        },
        rehint={
            "evt_start": "", "evt_end": "Same as the start date for a one-day training.", "evt_focus": "",
            "evt_partner": "Pick from the partner register; if not listed, choose Other and write the full name.",
            "evt_partner_type": "IITA is CGIAR.", "evt_listed_n": "Must not be more than the total attendance.",
            "evt_list_consent": "If No, no participant is entered. The training is still recorded, but no one from it is counted.",
            "rsp_age_band": "", "evt_project": "Use the project name or code from the project register.",
        },
        set_cols={
            "adm_enum_id": text("Form completed by (name)", required="yes"),
            "adm_date": {L: "Date the form was completed", H: ""},
            "adm_mode": calculate("'event_report'"),
            "adm_ssv_version": {"calculation": f"'{SSV_VERSION}'"},
            "evt_id_note": {L: "Event ID: **${evt_id}**. Copy it onto every page of the paper participant list."},
            "evt_project": {"appearance": "minimal"},
            "evt_class": calculate("'capacity_development'"),
            "evt_type": calculate("'training'"),
            "evt_adm1": text("In which region, state or province?",
                             hint="For a virtual training, give the organising office's location."),
            "evt_adm2": text("In which district or LGA?"),
            "evt_place": {L: "In which town or village?", "relevant": not_virtual},
            "evt_venue": {L: "What is the name of the venue?", "relevant": not_virtual},
            "evt_attendance_n": {"required": "yes"},
            "rsp_age_band": {"required": ""},                     # the paper requires only sex and participant ID
            "rsp_program_id": {H: "The person's project register ID; if they have none, enter their phone number again."},
        },
    )


# --------------------------------------------------------------------- Part 2

CROPS = [("cassava", "Cassava"), ("maize", "Maize"), ("cowpea", "Cowpea"), ("soybean", "Soybean"), ("yam", "Yam"),
         ("banana_plantain", "Banana / plantain"), ("cocoa", "Cocoa"), ("coffee", "Coffee"), ("beans", "Beans"),
         ("other", "Other")]
UNITS = [("acre", "Acres"), ("ha", "Hectares")]
DECIDERS = [("husband", "Husband"), ("wife", "Wife"), ("joint", "Both husband and wife"), ("child", "Son / daughter"),
            ("other", "Other")]


def practices():
    """The canonical practice codelist of the AOS study form (the widest version in the library)."""
    import build_aos_form as aos
    return aos.PRACTICES


def followup():
    keep_adm = {"adm_mode", "adm_ssv_version", "adm_anon", "adm_audio", "adm_consent_script", "adm_consent",
                "adm_consent_decline", "adm_end_declined", "adm_adm1", "adm_adm2"}
    keep_rsp = {"rsp_name", "rsp_sex", "rsp_phone1", "rsp_program_id"}
    consented = "${adm_consent}='yes'"
    unique = ("starts-with(../prc_code, 'other') or count(../../frm_practice[prc_code = current()/../prc_code and "
              "prc_crop = current()/../prc_crop and prc_season = current()]) = 1")
    applied = "${prc_applied}='yes'"
    repeat = [
        r("note", "frm_practice_intro", "Add one row for each practice the training promoted, for each of the last two "
          "completed seasons. Ask about every row, including practices the person did not apply."),
        r("begin_repeat", "frm_practice", "Practice and season"),
        r("select_one prc_code", "prc_code", "Practice", required="yes", appearance="minimal"),
        r("text", "prc_detail", "Name the practice", required="yes", relevant="starts-with(${prc_code}, 'other')"),
        r("select_one frm_crops", "prc_crop", "Crop"),
        r("text", "prc_season", "Season", "Year and season letter, for example 2026 A; the year alone where there is "
          "one season.", required="yes", constraint="regex(., '^20[0-9]{2}( [A-C])?$') and " + f"({unique})",
          cmsg="Use the form 2026 A (or 2026), and record each practice once per crop and season."),
        r("select_one yes_no", "prc_applied",
          "In that season, did you apply this practice on this crop on your own farm?", required="yes"),
        r("decimal", "prc_area", "On what area?", relevant=applied, constraint=f"{CODES} or . >= 0",
          cmsg="0 or more, or -97 / -98 / -99"),
        r("select_one frm_land_unit", "prc_area_unit", "Unit", relevant=applied),
        r("select_one gen_decider", "prc_dm", "Who decided to apply it?", relevant=applied),
        r("end_repeat", "frm_practice"),
    ]
    assemble_form(
        ["01_ssv_adm", "27_ssv_prg", "02_ssv_rsp", "16_ssv_frm"], os.path.join(OUT, "trn_followup_from_blocks.xlsx"),
        {"form_title": f"Training follow-up: practices applied (SSV v{SSV_VERSION})", "form_id": "trn_followup_ssv120",
         "version": FORM_VERSION, "default_language": "English (en)", "style": "pages"},
        drop=drop_all_but(["01_ssv_adm"], keep_adm) | drop_all_but(["02_ssv_rsp"], keep_rsp) | drop_all_but(["16_ssv_frm"], set()),
        blocks_dir=BLOCKS, gate="", extensions={"frm": repeat},
        group_labels={"adm": "Interview set-up and consent", "prg": "KPI, programme and project",
                      "rsp": "Respondent", "frm": "Practices applied"},
        replace_lists={
            "mode": [("in_person", "In person"), ("phone", "Phone"), ("online", "Online"), ("workshop", "At a workshop or meeting")],
            "frm_crops": CROPS, "frm_land_unit": UNITS,
        },
        move={"rsp_program_id": "rsp"},                       # asked first, as on paper
        extension_choices=[c("prc_code", n, label) for n, label in practices()] + [c("gen_decider", n, label) for n, label in DECIDERS],
        relabel={
            "adm_mode": "How is this interview being done?",
            "adm_consent_script": "Read to the respondent: " + CONSENT_PLACEHOLDER,
            "adm_consent": "Does the respondent agree to be interviewed?",
            "adm_end_declined": "Thank the person and stop. Submit the form: refusals are kept.",
            "rsp_name": "Respondent's full name", "rsp_sex": "Sex", "rsp_phone1": "Current phone number",
            "rsp_program_id": "Participant ID (copied from the training participant list)",
        },
        rehint={"adm_mode": "", "rsp_phone1": "Optional. Enter the new number if it has changed.",
                "rsp_program_id": "Do not change it, even if the phone number has changed.", "rsp_sex": "", "rsp_name": ""},
        set_cols={
            "adm_ssv_version": {"calculation": f"'{SSV_VERSION}'"},
            # a refused interview has no location, so it is asked only after consent
            "adm_adm1": text("Where does the respondent farm? Region, state or province",
                             hint="The farm's location, not the training venue.", relevant=consented),
            "adm_adm2": text("District or LGA", required="", relevant=consented),
            "rsp": {"relevant": consented},
            "rsp_program_id": {"required": "yes"},
            "frm": {"relevant": consented},
        },
    )


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    registration()
    followup()
