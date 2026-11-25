#!/usr/bin/env python3
"""Assemble the "KII guide: association between pro-vitamin A maize (pVAM)
consumption and exposure to aflatoxins and fumonisins in Northern Nigeria"
(vocabulary source code PVM) from the Question Library blocks (Standardized
Survey Vocabulary v1.2).

The source (on KoboToolbox) is a key-informant interview guide with seven
stakeholder sections (seed companies, HarvestPlus/CGIAR, NAR partners, the
Maize Association and farmer groups, processors, extension agents, women's
groups by FGD). One section applies per interview; almost every answer is an
audio recording.

How the source maps onto the vocabulary:

  * ADM: in-person interview, consent recorded (the source says each
    interview begins with introductions and consent for recording). The
    consent to record is a companion, adm_consent_record (S1); the audio
    questions show only when it is 'yes' and a typed-notes field
    (pvm_notes_txt) takes over when it is 'no'. Location is state (adm_adm1,
    default Kaduna) and LGA (adm_adm2, typed); adm_site_type and an
    optional adm_gps follow the block.
  * RSP: the stakeholder section becomes rsp_role (seven codes); rsp_name
    is the informant's name; rsp_sex is added (the source has none — the
    core field for disaggregation); rsp_phone1 is optional. The respondent
    ID is exempted: key informants are not on a program register and the
    form is one record per interview. For the women's-group FGD,
    rsp_group_size records the number of participants.
  * The "focal person" pre-fills (named individuals) are dropped: the
    person interviewed is recorded in rsp_name (PII rule, section 3.4), and
    the KII plan stays outside the form.
  * PRO: pro_org_name and pro_org_focus (typed) for every informant;
    pro_exp_years optional. The seed companies' sales figures become typed
    numbers (pro_seed_sold_t_2024/_2025 in tonnes, pro_pvam_share_pct), the
    association's membership pro_members_n, the extension agent's reach
    use_supported_n (counts over bands, section 3.4).
  * Open answers keep their module and concept and take the suffix _rec for
    an audio recording (proposed convention for v1.3, alongside _oth/_txt):
    pro_org_desc_rec, frm_varieties_rec, frm_seed_system_rec,
    frm_storage_rec, use_var_pref_rec, use_motivation_rec, per_accept_rec,
    cmp_pvam_quality_rec, nds_challenge_rec, nds_improve_rec, and so on.
    Where several sections ask the same concept with different wording, the
    form has ONE question whose prompt is a calculate keyed on rsp_role, so
    the dataset has one column per concept across all seven informant types
    (section 3.1: one name per question).
  * Coded answers replace open ones where a library scale fits: the
    proportion of farmers planting pVAM is S17 (use_pvam_share), farmers'
    awareness as rated by the extension agent is S26 (kno_farmer_aware,
    rater = respondent), maize consumption frequency is S21
    (fsn_maize_freq), the preferred maize type is a coded list
    (per_pref_type), the adoption rate a percentage (use_adopt_rate_pct).
    Each keeps its recording as a _rec companion so nothing said is lost.
  * NDS and CLS: challenges and recommendations are nds_challenge_rec and
    nds_improve_rec for all roles; the role-specific extra challenge
    questions of the seed companies and processors are kept as separate
    nds_ variables. cls_enum_comment and cls_resp_comment close.

Recodes against the source: "sources of seed" for processors is read as
sources of maize grain (frm_seed_system_rec prompt says so); "What data
will you collect today?" is the stakeholder selector, rsp_role.

Output: pvam_from_blocks.xlsx   (validate: xls2xform pvam_from_blocks.xlsx /tmp/t.xml)
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from ssvlib import CODES, S, assemble_form, c, load_block, r, scale_list  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
ORDER = ["01_ssv_adm", "02_ssv_rsp", "03_ssv_pro", "16_ssv_frm", "05_ssv_kno", "07_ssv_use", "08_ssv_per",
         "10_ssv_cmp", "18_ssv_fsn", "12_ssv_nds", "13_ssv_cls"]
STRUCTURAL = {"begin_group", "end_group", "begin_repeat", "end_repeat"}
KEEP = {"adm_enum_id", "adm_mode", "adm_consent_script", "adm_consent", "adm_consent_decline", "adm_end_declined",
        "adm_adm1", "adm_adm2", "adm_site_type", "adm_gps",
        "rsp_role", "rsp_name", "rsp_sex", "rsp_phone1",
        "pro_org_name", "pro_org_focus", "pro_exp_years",
        "frm_land", "frm_land_unit",
        "use_supported_n",
        "cls_enum_comment", "cls_resp_comment"}
EXEMPT = {"rsp_id": "key informants are not on a program register; one record per interview"}

ROLES = [("seed_co", "Seed company (Premier Seeds, Value Seeds)"), ("harvestplus", "HarvestPlus / CGIAR representative"),
         ("nar", "National agricultural research (NAR) partner"), ("maize_assoc", "Maize Association of Nigeria (Kaduna) / farmers' association"),
         ("processor", "Maize processor"), ("extension", "Extension agent (ADP representative)"),
         ("women_fgd", "Women's group / household consumers (FGD)")]
REC = "${adm_consent_record}='yes'"
NUM = lambda lo, hi: (f"{CODES} or (. >= {lo} and . <= {hi})", f"{lo}-{hi}, or -97 / -98 / -99")  # noqa: E731


def roles_in(codes):
    return "(" + " or ".join(f"${{rsp_role}}='{x}'" for x in codes) + ")"


def prompt_calc(name, prompts):
    """A calculate holding the role-specific wording of a shared question."""
    items = list(prompts.items())
    expr = f'"{items[-1][1]}"'   # double-quoted XPath strings: the prompts contain apostrophes
    for role, text in reversed(items[:-1]):
        expr = f'if(${{rsp_role}}=\'{role}\', "{text}", {expr})'
    return r("calculate", f"{name}_prompt", calc=expr)


def shared_rec(name, prompts, hint=""):
    """One audio question for a concept asked (differently) of several roles."""
    return [prompt_calc(name, prompts),
            r("audio", name, f"${{{name}_prompt}}", hint, required=REC, relevant=roles_in(prompts))]


def rec(name, label, roles, hint="", relevant_extra=""):
    rel = roles_in(roles) + (f" and {relevant_extra}" if relevant_extra else "")
    return r("audio", name, label, hint, required=REC, relevant=rel)


def num(type_, name, label, lo, hi, roles, hint=""):
    cons, msg = NUM(lo, hi)
    return r(type_, name, label, hint, required="yes", relevant=roles_in(roles), constraint=cons, cmsg=msg)


SEED, HP, NAR, MAN, PROC, EXT, FGD = "seed_co", "harvestplus", "nar", "maize_assoc", "processor", "extension", "women_fgd"

ADM_EXT = {
    "adm_consent": [r("select_one yes_no", "adm_consent_record", "Does the respondent agree to the interview being audio-recorded?",
                      hint="If no, type the key points of each answer in the notes field at the end instead.",
                      required="yes", relevant="${adm_consent}='yes'")],
}
RSP_EXT = {
    "rsp_role": [num("integer", "rsp_group_size", "Number of participants in the group discussion", 1, 50, [FGD])],
}
PRO_EXT = {
    "pro_org_focus": [
        *shared_rec("pro_org_desc_rec", {
            SEED: "Can you briefly describe your company's operations in maize seed production and distribution in Kaduna and surrounding regions?",
            HP: "Could you describe your role in pVAM research and dissemination activities in Kaduna or Northern Nigeria?",
            PROC: "What type of maize products do you process (e.g. flour, pap, snacks, animal feed)?",
            EXT: "Which areas do you cover as an agricultural extension agent?"}),
        # Seed companies: production and sales data
        r("text", "frm_varieties_txt", "What maize varieties do you currently produce and market (including pVAM and non-pVAM)?",
          required="yes", relevant=roles_in([SEED]), appearance="multiline"),
        num("decimal", "pro_seed_sold_t_2024", "What quantity of maize seed did the company sell in 2024, pVAM and non-pVAM together (metric tonnes)?", 0, 100000, [SEED]),
        num("decimal", "pro_seed_sold_t_2025", "What quantity of maize seed did the company sell in 2025, pVAM and non-pVAM together (metric tonnes)?", 0, 100000, [SEED]),
        num("decimal", "pro_pvam_share_pct", "What percentage of total sales was pro-vitamin A (pVAM) maize?", 0, 100, [SEED], hint="Percentage, without the sign."),
        rec("pro_sales_channel_rec", "Do you sell directly to farmers or to input dealers?", [SEED]),
        rec("pro_pvam_varieties_rec", "Could you specify the pVAM maize varieties you produce and their respective quantities?", [SEED], hint="Get the list of all maize varieties sold."),
        rec("pro_buyer_db_rec", "Do you maintain a database of your major buyers or distributors? If yes, can you describe the type of buyers and average purchase volumes?", [SEED]),
        r("select_one yes_no", "pro_referral_ok", "Can you link us up with your five major clients?", required="yes", relevant=roles_in([SEED])),
        rec("pro_sales_peak_rec", "What are your peak sales periods and patterns of recurrent purchases?", [SEED]),
        rec("nds_challenge_prod_rec", "What challenges is the company facing with regard to production and sales of pVAM maize seed?", [SEED]),
        # HarvestPlus: processors and market chain
        rec("pro_processors_rec", "What do you know about pVAM maize processors in Kaduna — scale, location and product types?", [HP]),
        # Maize association: membership
        num("integer", "pro_members_n", "How many members do you currently have in your chapter or association?", 0, 1000000, [MAN]),
    ],
}
FRM_EXT = {
    "frm_land_unit": [
        *shared_rec("frm_varieties_rec", {MAN: "What are the dominant maize varieties grown?"}, hint="Get the list of all maize varieties cultivated."),
        rec("frm_areas_rec", "Where are the major maize-growing areas among your members (locations, LGAs)?", [MAN]),
        *shared_rec("frm_area_pvam_rec", {SEED: "How do you assess the land area under pVAM cultivation relative to non-pVAM maize?"}),
        *shared_rec("frm_seed_system_rec", {
            MAN: "What are the sources of seed (seed companies, input dealers, local or open markets, NGOs, previous harvests, etc.)?",
            PROC: "What are your sources of maize grain (seed companies, input dealers, local or open markets, NGOs, own harvest, etc.)?"}),
        *shared_rec("frm_storage_rec", {
            MAN: "What are the main post-harvest storage and processing practices?",
            FGD: "How do you preserve your maize grains?"}),
    ],
}
KNO_EXT = {
    "kno": [
        rec("kno_adapt_rec", "How well have pVAM maize varieties adapted to the agro-ecological zones in Northern Nigeria?", [NAR]),
        rec("kno_findings_rec", "What research findings exist regarding yield performance, pest resistance or soil suitability?", [NAR]),
        rec("kno_trials_rec", "What ongoing or completed trials exist for pVAM varieties in the region?", [NAR]),
        rec("kno_dissem_rec", "How are findings shared with seed companies, extension agents or farmers?", [NAR]),
        rec("kno_data_rec", "Could you share available data or findings from recent surveys or annual reports on pVAM production and adoption in Kaduna?",
            [HP], hint="Request a link to available datasets from previous pVAM studies."),
        r("select_one s26", "kno_farmer_aware", "What level of awareness do farmers have about pVAM maize varieties?",
          hint="Rated by the key informant (rater = respondent).", required="yes", relevant=roles_in([EXT])),
        rec("kno_farmer_aware_rec", "Tell us more about farmers' awareness of pVAM varieties (well-informed or not).", [EXT]),
        r("select_one yes_no", "kno_pvam_aware", "Have you heard of, or consumed, pro-vitamin A maize before?", required="yes", relevant=roles_in([FGD])),
        rec("kno_pvam_aware_rec", "Tell us how you came to know of pro-vitamin A maize.", [FGD], relevant_extra="${kno_pvam_aware}='yes'"),
        rec("kno_local_name_rec", "If yes, what do you call it locally?", [FGD], relevant_extra="${kno_pvam_aware}='yes'"),
        r("select_one yes_no", "kno_health_benefit", "Are you aware of any health benefits associated with pro-vitamin A maize?", required="yes", relevant=roles_in([FGD])),
        rec("kno_health_benefit_rec", "Which health benefits are you aware of?", [FGD], relevant_extra="${kno_health_benefit}='yes'"),
    ],
}
USE_EXT = {
    "use_supported_n": [
        *shared_rec("use_var_pref_rec", {
            HP: "Which pVAM varieties have shown the highest adoption or performance in Kaduna?",
            MAN: "Which maize varieties (pVAM and non-pVAM) are most preferred among members?",
            PROC: "Which maize varieties do you prefer to source, and why?"}),
        *shared_rec("use_motivation_rec", {
            SEED: "What factors influence adoption or rejection (e.g. yield, colour preference, market price, taste)?",
            HP: "Are there specific agronomic traits (yield, drought tolerance, maturity, etc.) that influence farmers' preferences?",
            MAN: "What influences their variety choice — yield, taste, market price or seed availability?",
            FGD: "What influences your household's choice of maize type (taste, colour, cost, availability, health benefits)?"}),
        r("select_one s17", "use_pvam_share", "What proportion of farmers in your group currently plant pVAM maize?", required="yes", relevant=roles_in([MAN])),
        rec("use_pvam_share_rec", "Tell us more about how many of your farmers plant pVAM maize.", [MAN]),
        rec("out_adopt_trend_rec", "How has pVAM adoption evolved over recent years in your experience?", [HP]),
        num("decimal", "use_adopt_rate_pct", "What is the estimated pVAM adoption rate in your area (percentage of maize farmers)?", 0, 100, [EXT]),
        rec("exp_interventions_rec", "Are there any value-chain interventions or partnerships that have influenced adoption or awareness?", [HP]),
    ],
}
PER_EXT = {
    "per": [
        *shared_rec("per_accept_rec", {
            SEED: "How would you describe farmers' acceptance and adoption of pVAM varieties compared with white maize? Which, in the company's opinion, is more acceptable?",
            EXT: "What are farmers' perceptions of pVAM varieties compared with white maize?"}),
        r("select_one maize_type", "per_pref_type", "What type of maize do you prefer?", required="yes", relevant=roles_in([FGD])),
        rec("per_pref_why_rec", "Why do you prefer that type of maize?", [FGD]),
    ],
}
CMP_EXT = {
    "cmp": [
        *shared_rec("cmp_pvam_quality_rec", {
            NAR: "How do pVAM varieties compare with conventional maize in terms of input requirements?",
            PROC: "How do pVAM varieties compare in terms of quality, colour, taste or ease of processing?"}),
    ],
}
FSN_EXT = {
    "fsn": [
        r("select_one s21", "fsn_maize_freq", "How often do you consume maize and maize-based products?", required="yes", relevant=roles_in([FGD])),
        rec("fsn_maize_forms_rec", "In what form do you consume maize (products mainly eaten)?", [FGD]),
    ],
}
NDS_EXT = {
    "nds": [
        rec("nds_challenge_adopt_rec", "What challenges is the company facing with regard to adoption and acceptability of pVAM maize?", [SEED]),
        rec("nds_challenge_store_rec", "Are there storage or quality challenges specific to pVAM maize?", [PROC]),
        *shared_rec("nds_challenge_rec", {
            SEED: "What other challenges do you face in producing or marketing pVAM maize?",
            HP: "What are the main barriers to scaling up pVAM in the region?",
            NAR: "What are the main agronomic or institutional challenges in promoting pVAM varieties?",
            MAN: "What challenges do farmers face in sourcing, growing and marketing pVAM maize (e.g. seed availability, fertiliser cost, storage)?",
            PROC: "What are your main challenges as a maize processor?",
            EXT: "What challenges do farmers report regarding pVAM maize (access, performance, storage)?",
            FGD: "What challenges do you face in accessing or preparing pVAM maize?"}),
        *shared_rec("nds_improve_rec", {
            SEED: "What would you recommend to improve seed production, distribution and adoption of pVAM varieties?",
            HP: "What recommendations would you make for enhancing adoption and data tracking for future studies?",
            NAR: "What research or policy actions would you recommend moving forward?",
            MAN: "What recommendations would you make to improve adoption and productivity?",
            PROC: "What recommendations would you give for improving the supply and use of pVAM maize?",
            EXT: "What recommendations do you have for improving awareness and adoption?",
            FGD: "What suggestions do you have for improving its availability or awareness in your community?"}),
        r("text", "pvm_notes_txt", "Key points of the interview, by question (recording declined)",
          hint="Type the key points of each answer, in the order the questions were asked.", required="yes",
          relevant="${adm_consent_record}='no'", appearance="multiline"),
    ],
}
EXTENSIONS = {**ADM_EXT, **RSP_EXT, **PRO_EXT, **FRM_EXT, **KNO_EXT, **USE_EXT, **PER_EXT, **CMP_EXT, **FSN_EXT, **NDS_EXT}
EXTENSION_CHOICES = [
    *S["s17"], *S["s26"],
    *scale_list("s21", [(5, "Daily or almost daily"), (4, "A few times a week"), (3, "About once a week"),
                        (2, "About once a month"), (1, "Less than monthly"), (0, "Never")]),
    c("maize_type", "white", "White maize"), c("maize_type", "yellow", "Yellow maize"), c("maize_type", "pvam", "Pro-vitamin A maize (pVAM)"),
]
REPLACE_LISTS = {
    "adm1": [("kaduna", "Kaduna"), ("kano", "Kano"), ("katsina", "Katsina"), ("other", "Other state")],
    "rsp_role": ROLES,
    "site_type": [("office", "Office"), ("home", "Respondent's home"), ("field", "Field / farm"), ("workshop", "Meeting or workshop venue"),
                  ("market", "Market / processing site"), ("other", "Other")],
    "frm_land_unit": [("hectare", "Hectares"), ("acre", "Acres")],
}
RELABEL = {
    "adm_consent_script": ("Read to the respondent: My name is [ENUMERATOR] and I work with [ORGANISATION] on a study of the association "
                           "between pro-vitamin A maize consumption and exposure to aflatoxins and fumonisins in Northern Nigeria. "
                           "We would like to ask about your institution's or group's experience with pVAM. The interview takes about "
                           "[DURATION] minutes. Your answers are confidential and reported only in combination with others'. "
                           "Participation is voluntary: you may skip any question or stop at any time."),
    "adm_adm1": "State", "adm_adm2": "Local government area (LGA)",
    "rsp_role": "Which stakeholder are you interviewing today?",
    "rsp_name": "Name of the key informant (or of the group, for an FGD)",
    "rsp_sex": "Sex of the key informant",
    "rsp_phone1": "Phone number of the key informant (optional)",
    "pro_org_name": "Institution, company or group the informant represents",
    "pro_org_focus": "Informant's position or role in the institution",
    "pro_exp_years": "Years of experience in the maize sector (optional)",
    "frm_land": "What is the average farm size of maize growers in your group?",
    "frm_land_unit": "Unit of the farm size",
    "use_supported_n": "Approximately how many maize farmers do you support or engage with regularly?",
    "cls_enum_comment": "Interviewer observations (optional)",
    "cls_resp_comment": "Anything else the informant wants to add (optional)",
}
REHINT = {"rsp_sex": "For a women's group FGD, record Female.", "pro_org_focus": "", "frm_land": "", "use_supported_n": "",
          "rsp_phone1": "Optional. Digits only, without +234.", "adm_gps": "Optional; skip for phone interviews."}
GROUP_LABELS = {"adm": "Interview details and consent", "rsp": "Key informant", "pro": "Institution and role",
                "frm": "Varieties, land and seed", "kno": "Knowledge and research", "use": "Adoption and preferences",
                "per": "Perceptions", "cmp": "pVAM compared with conventional maize", "fsn": "Maize consumption",
                "nds": "Challenges and recommendations", "cls": "Closing"}
SETTINGS = {"form_title": "KII guide: pVAM consumption and aflatoxin/fumonisin exposure, Northern Nigeria (built from SSV v1.2 blocks)",
            "form_id": "pvam_kii_ssv", "version": "2026110201", "default_language": "English (en)", "style": "pages"}


def drop_set():
    rows = [row for stem in ORDER for row in load_block(stem)[0]]
    return ({row[1] for row in rows if row[0] not in STRUCTURAL and row[1] not in KEEP}
            | {row[1] for row in rows if row[0] == "begin_repeat" and row[1] not in KEEP})


def main():
    assemble_form(ORDER, os.path.join(HERE, "pvam_from_blocks.xlsx"), SETTINGS, drop=drop_set(), exempt=EXEMPT,
                  replace_lists=REPLACE_LISTS, extensions=EXTENSIONS, extension_choices=EXTENSION_CHOICES,
                  relabel=RELABEL, rehint=REHINT, group_labels=GROUP_LABELS,
                  relevant_edits={"adm_consent_script": "", "adm_consent": "", "adm_gps": "",
                                  "frm_land": roles_in([MAN]), "frm_land_unit": roles_in([MAN]),
                                  "use_supported_n": roles_in([EXT]), "pro_exp_years": ""},
                  set_cols={"adm_mode": {"default": "in_person"}, "adm_enum_id": {"type": "text", "required": "yes",
                                                                                    "label::English (en)": "Interviewer name"},
                            "adm_adm1": {"required": "yes", "default": "kaduna"},
                            "adm_adm2": {"type": "text", "choice_filter": "", "required": "yes"},
                            "rsp_role": {"required": "yes"}, "rsp_name": {"required": "yes"},
                            "pro_org_name": {"required": "yes"}, "pro_org_focus": {"type": "text", "required": "yes"},
                            "frm_land": {"required": "yes"}, "frm_land_unit": {"required": "yes"},
                            "use_supported_n": {"required": "yes", "constraint": NUM(0, 100000)[0],
                                                "constraint_message::English (en)": NUM(0, 100000)[1]},
                            "pro_exp_years": {"constraint": NUM(0, 70)[0], "constraint_message::English (en)": NUM(0, 70)[1]},
                            "rsp_phone1": {"constraint": "regex(., '^[0-9]{10,11}$')", "constraint_message::English (en)": "10-11 digits"}},
                  move={"rsp_role": "rsp", "rsp_group_size": "rsp_role", "pro_exp_years": "pro_org_focus"})


if __name__ == "__main__":
    main()
