#!/usr/bin/env python3
"""Assemble the ERAAL Activity Social Network Study 2025 (Uganda, in-person;
vocabulary source code SNS) from the Question Library blocks.

The source form (KoboToolbox, v10) asks coffee farmers in Luweero (Central,
Robusta) and Manafwa (Elgon, Arabica) how they learn about and adopt three
practices — stumping (rejuvenation), inorganic fertilizer and shade trees —
and who they discuss coffee farming with:

  A  location, respondent, household size, coffee area and trees, coffee
     income, cooperative membership, years in coffee;
  B  which practices are applied; per practice the first year, the extent,
     and yields before and after; the shade-tree roster;
  C  CSA training; advice on each practice from extension agents, fellow
     farmers and other sources, and when; access to demonstration plots;
  D  up to five people the respondent regularly discusses coffee with, and
     17 questions about each (the name generator);
  E  per practice: who most influenced the decision (to adopt, or not), was
     it the right decision and why, will more farmers adopt, and what would
     encourage or discourage them.

How the source maps onto the vocabulary:

  * a variable asked once per practice gets the practice as a suffix
    (out_adopt_year_stump, out_yield_change_fert_before ...);
  * C2-C4 and E are each one repeat over the three practices with fixed
    instances (exp_by_practice, per_by_practice), like EF1's use_by_tool, so
    per_decision_right, per_future_adopt and net_influencer keep their names
    and the practice is a column;
  * the name generator is net_gen_n plus the net_alters repeat; the 17
    per-person questions are alter_* fields (alter_trust is S22, discussion
    frequency is S21 on the four points the source offers);
  * the shade-tree roster is frm_trees; the demonstration plots are exp_demo_*;
  * questions the vocabulary has no variable for are sns_ extensions.

Recodes against the source: the phone number keeps the source's format (nine
digits, no leading 0 or +256); "when did you last ..." uses a four-point
study list (sns_when), since its bands do not match S20.

Output: sns_from_blocks.xlsx   (validate: xls2xform sns_from_blocks.xlsx /tmp/t.xml)
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from ssvlib import CODES, assemble_form, c, load_block, r  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
ORDER = ["01_ssv_adm", "02_ssv_rsp", "15_ssv_hhd", "16_ssv_frm", "03_ssv_pro", "11_ssv_eco", "09_ssv_out",
         "06_ssv_exp", "20_ssv_net", "08_ssv_per", "13_ssv_cls"]
STRUCTURAL = {"begin_group", "end_group", "begin_repeat", "end_repeat"}
KEEP = {"adm_enum_id", "adm_mode", "adm_consent_script", "adm_consent", "adm_consent_decline", "adm_end_declined",
        "adm_adm1", "adm_adm2", "adm_adm3", "adm_adm4", "adm_gps",
        "rsp_name", "rsp_sex", "rsp_age", "rsp_phone1", "rsp_educ_years", "rsp_group_member", "rsp_group_name",
        "hhd_size", "pro_exp_years", "eco_rev_product_12m", "exp_training",
        "net_gen_n", "net_alters", "alter_name", "alter_sex", "alter_role", "alter_freq", "alter_trust",
        "cls_enum_comment"}
NONNEG = (f"{CODES} or . >= 0", "0 or more, or -97 / -98 / -99")
YEAR = (f"{CODES} or (. >= 1960 and . <= 2025)", "A year from 1960 to 2025, or -97 / -98 / -99")
RATE15 = (f"{CODES} or (. >= 1 and . <= 5)", "1-5, or -97 / -98 / -99")
PRACTICES = [("stump", "coffee stumping"), ("fert", "inorganic fertilizer application"),
             ("shade", "shade tree integration")]
LUWEERO = "${adm_adm2}='luweero'"


def num(type_, name, label, cons=NONNEG, **kw):
    return r(type_, name, label, constraint=cons[0], cmsg=cons[1], **kw)


def by_position(values):
    expr = f"'{values[-1]}'"
    for i in range(len(values) - 2, -1, -1):
        expr = f"if(position(..) = {i + 1}, '{values[i]}', {expr})"
    return expr


def practice_header(prefix):
    return [r("calculate", f"{prefix}_practice", calc=by_position([p for p, _ in PRACTICES])),
            r("calculate", f"{prefix}_label", calc=by_position([lbl for _, lbl in PRACTICES])),
            r("note", f"{prefix}_note", "**${" + prefix + "_label}**")]


def yields(p, label, applied):
    """Kilograms before and after adopting the practice, in the form the respondent sells."""
    before, after = f"out_yield_change_{p}_before", f"out_yield_change_{p}_after"
    return [
        num("integer", before, f"How many kilograms of ${{sns_sell_form_label}} were you harvesting per year before {label}?",
            relevant=applied),
        num("integer", after, f"How many kilograms of ${{sns_sell_form_label}} do you currently harvest per year after {label}?",
            relevant=applied),
        r("text", f"sns_yield_down_{p}", "Reason for the reduced yield",
          relevant=f"${{{after}}} >= 0 and ${{{after}}} < ${{{before}}}")]


STUMP, FERT, SHADE = (f"selected(${{sns_gaps_applied}}, '{p}')" for p, _ in PRACTICES)
ADOPTION = [
    r("select_multiple sns_gap", "sns_gaps_applied", "Do you currently apply any of the following good agronomic practices "
      "in your coffee field or garden?", required="yes",
      constraint="not(selected(., 'none') and count-selected(.) > 1)", cmsg="'None of the above' cannot be combined"),
    r("select_one coffee_form", "sns_sell_form", "In what form do you usually sell your coffee?",
      cfilter="adm2=${adm_adm2}", relevant=f"{STUMP} or {FERT}"),
    r("calculate", "sns_sell_form_label", calc=(
        "if(${sns_sell_form}='embisi', 'fresh berries (Embisi)', if(${sns_sell_form}='kiboko', 'Kiboko (Enkalu)', "
        "if(${sns_sell_form}='kase', 'clean coffee (Kase)', if(${sns_sell_form}='zimbisi', 'fresh red berries (Zimbisi)', "
        "'parchment (Zinyumu)'))))")),
    r("note", "sns_stump_note", "**Technology B1: Coffee stumping**", relevant=STUMP),
    num("integer", "out_adopt_year_stump", "In which year did you first stump your coffee trees?", YEAR, relevant=STUMP),
    num("integer", "out_adopt_extent_stump", "How many of your coffee trees over 7 years old have you stumped?", relevant=STUMP,
        hint="If the farmer does not know, enter -99 and ask the next question."),
    num("decimal", "sns_stump_acres", "How many acres of coffee older than 7 years have you stumped?", relevant=STUMP),
    *yields("stump", "stumping", STUMP),
    r("note", "sns_fert_note", "**Technology B2: Inorganic fertilizer application**", relevant=FERT),
    num("integer", "out_adopt_year_fert", "In which year did you first apply fertilizer to your coffee?", YEAR, relevant=FERT),
    num("decimal", "out_adopt_extent_fert", "What is the land size (in acres) where you apply inorganic fertilizer?", relevant=FERT),
    num("integer", "sns_fert_times_yr", "How many times per year do you apply inorganic fertilizer in your coffee garden?",
        (f"{CODES} or (. >= 1 and . <= 6)", "1-6, or -97 / -98 / -99"), relevant=FERT),
    r("select_multiple sns_fert_type", "sns_fert_type", "What type of inorganic fertilizer do you use in your coffee garden?",
      relevant=FERT),
    r("text", "sns_fert_type_oth", "Other (specify)", relevant="selected(${sns_fert_type}, 'other')"),
    *yields("fert", "applying inorganic fertilizer", FERT),
    r("note", "sns_shade_note", "**Technology B3: Shade trees in coffee**"),
    r("select_one yes_no", "sns_shade_has", "Do you currently have any shade trees in your coffee field or garden?"),
    r("select_one sns_shade_origin", "sns_shade_origin", "How were the shade trees established in your coffee garden?",
      relevant="${sns_shade_has}='yes'"),
    num("integer", "out_adopt_year_shade", "In which year did you first integrate shade trees into your coffee farm?", YEAR,
        relevant="${sns_shade_has}='yes'"),
    r("begin_repeat", "frm_trees", "Which shade trees are present in your coffee garden?", relevant="${sns_shade_has}='yes'"),
    r("text", "tree_species", "Shade tree name", hint="Record the name as given, even in the local language.", required="yes"),
    num("integer", "tree_n", "How many of these trees do you have in your coffee garden?", required="yes"),
    r("select_multiple tree_benefit", "tree_benefit", "What are the benefits of these shade trees in your coffee garden?",
      required="yes"),
    r("text", "tree_benefit_oth", "Other (specify)", relevant="selected(${tree_benefit}, 'other')"),
    r("select_one yes_no", "tree_prune", "Do you prune these shade trees?", required="yes"),
    r("select_one tree_prune_freq", "tree_prune_freq", "How regularly do you prune them?", relevant="${tree_prune}='yes'",
      required="yes"),
    r("end_repeat", "frm_trees"),
]

ADVICE = [
    r("begin_repeat", "exp_by_practice", "Advice received on each practice", rcount=str(len(PRACTICES))),
    *practice_header("ex"),
    r("select_one yes_no", "exp_adv_ext", "Have you received advice on ${ex_label} from an extension agent?"),
    r("select_one sns_when", "exp_adv_ext_last", "When did you last receive it?", relevant="${exp_adv_ext}='yes'"),
    r("select_one yes_no", "exp_adv_farmer", "Have you learned about ${ex_label} from fellow farmers?"),
    r("select_one sns_when", "exp_adv_farmer_last", "When did you last receive advice on it from another farmer?",
      relevant="${exp_adv_farmer}='yes'"),
    r("select_one yes_no", "exp_adv_other", "Have you received information on ${ex_label} from any other source?"),
    r("text", "exp_adv_other_src", "Which other sources?", relevant="${exp_adv_other}='yes'"),
    r("select_one sns_when", "exp_adv_other_last", "When did you last receive it from those sources?",
      relevant="${exp_adv_other}='yes'"),
    r("end_repeat", "exp_by_practice"),
    r("select_one yes_no", "exp_demo", "Do you currently have, or have you ever had, access to a Stepwise coffee demonstration plot?"),
    r("select_one demo_site", "exp_demo_site", "Which Stepwise coffee demonstration plot?", cfilter="adm2=${adm_adm2}",
      relevant="${exp_demo}='yes'"),
    num("decimal", "exp_demo_km", "How far is the Stepwise demonstration site from your location (km)?", relevant="${exp_demo}='yes'"),
    r("select_one sns_when", "exp_demo_last", "When did you last access the Stepwise demonstration plot?", relevant="${exp_demo}='yes'"),
    r("select_one yes_no", "exp_demo_other", "Do you have, or have you had, access to any other coffee demonstration plot?"),
    num("decimal", "exp_demo_other_km", "How far is that demonstration site from your location (km)?",
        relevant="${exp_demo_other}='yes'"),
    r("select_one sns_when", "exp_demo_other_last", "When did you last access it?", relevant="${exp_demo_other}='yes'"),
]

ADOPTED = "${pe_adopted}='yes'"
INFLUENCE = [
    r("begin_repeat", "per_by_practice", "Influence and expectations, per practice", rcount=str(len(PRACTICES))),
    *practice_header("pe"),
    r("calculate", "pe_adopted", calc="if(selected(${sns_gaps_applied}, ${pe_practice}) or (${pe_practice}='shade' and "
      "${sns_shade_has}='yes'), 'yes', 'no')"),
    r("select_one influencer", "net_influencer", "Who most influenced your decision to adopt ${pe_label}?", relevant=ADOPTED),
    r("select_one influencer", "net_influencer_not", "Who influenced your decision NOT to adopt ${pe_label}?",
      relevant=f"not({ADOPTED})"),
    r("text", "net_influencer_oth", "Other (specify)",
      relevant="${net_influencer}='other' or ${net_influencer_not}='other'"),
    r("select_one s3", "per_decision_right", "I believe I made the right decision by "
      "${pe_decision} ${pe_label}."),
    r("text", "per_decision_why", "What was the main reason you feel this was the right (or wrong) decision?"),
    r("select_one s3", "per_future_adopt", "I believe more farmers in my area will adopt ${pe_label} in the near future."),
    r("text", "sns_encourage", "What do you think would encourage more farmers to adopt ${pe_label}?"),
    r("text", "sns_discourage", "What do you think would discourage farmers from adopting ${pe_label}?"),
    r("end_repeat", "per_by_practice"),
]
INFLUENCE.insert(5, r("calculate", "pe_decision", calc=f"if({ADOPTED}, 'adopting', 'NOT adopting')"))

ALTER_MORE = {
    "alter_role": [
        r("text", "alter_role_oth", "Other role (specify)", relevant="${alter_role}='other'"),
        r("select_one alter_origin", "alter_origin", "What is your primary relationship with this person?"),
        r("text", "alter_origin_oth", "Other relationship (specify)", relevant="${alter_origin}='other'"),
        r("select_one yes_no_dk", "alter_reciprocal", "Does this person also seek advice from you on coffee farming?")],
    "alter_freq": [
        num("integer", "alter_multiplex", "How often do you interact with this person outside farming (family ties, church or "
            "mosque, social events)?", RATE15,
            hint="1 never, 2 rarely (a few times a year), 3 occasionally (monthly), 4 often (a few times a month), 5 very often (weekly or more)"),
        r("select_one alter_proximity", "alter_proximity", "How close does this person live to you?"),
        r("select_one yes_no_dk", "alter_comember", "Are you both members of the same farmer group or cooperative?")],
    "alter_trust": [
        num("integer", "alter_similar", "How similar is this person to you in coffee farming style and experience?", RATE15,
            hint="1 very different, 2 different, 3 somewhat similar, 4 similar, 5 very similar"),
        r("select_one yes_no_dk", "alter_adopt_stump", "Has this person adopted coffee stumping?"),
        r("select_one yes_no_dk", "alter_adopt_fert", "Has this person adopted inorganic fertilizer in coffee?"),
        r("select_one yes_no_dk", "alter_adopt_shade", "Has this person adopted planting and managing shade trees in coffee?"),
        r("select_one alter_beliefsim", "alter_beliefsim", "To what extent do you and this person share beliefs or attitudes about "
          "coffee farming and land use (conservation, innovation, risk-taking)?"),
        r("select_one alter_compare", "alter_edudiff", "Compared to you, what is this person's level of education?"),
        r("select_one alter_age", "alter_agediff", "Compared to you, what is this person's age?")],
}

EXTENSIONS = {
    "adm_adm4": [r("text", "adm_adm5", "Village", required="yes")],
    "frm": [num("decimal", "frm_land_coffee", "How many acres of coffee do you cultivate?", hint="In acres", required="yes"),
            num("integer", "sns_coffee_trees", "How many coffee trees or stems do you have in your field or garden?"),
            num("integer", "sns_coffee_trees_7y", "How many coffee trees or stems over 7 years old do you have?",
                (f"{CODES} or (. >= 0 and . <= ${{sns_coffee_trees}})", "Cannot exceed the total number of trees"),
                hint="If the farmer does not know, enter -99 and ask the next question."),
            num("decimal", "sns_coffee_acres_7y", "How many acres of coffee with stems older than 7 years do you have?",
                (f"{CODES} or (. >= 0 and . <= ${{frm_land_coffee}})", "Cannot exceed the coffee area"), hint="In acres")],
    "out": ADOPTION,
    "exp_training": [r("text", "exp_training_provider", "Who conducted the training(s) on improving coffee production?",
                       hint="Persons and/or organisations", relevant="${exp_training}='yes'")] + ADVICE,
    "per": INFLUENCE,
    **ALTER_MORE,
}

REPLACE_LISTS = {
    "mode": [("in_person", "In person"), ("phone", "Phone")],
    "adm1": [("central", "Central Uganda"), ("eastern", "Eastern Uganda")],
    "adm2": [("luweero", "Luweero", "central"), ("manafwa", "Manafwa", "eastern")],
    "alter_role": [("farmer", "Farmer"), ("leader", "Leader"), ("extension", "Extension agent"), ("other", "Others")],
    "s21": [("5", "Daily or almost daily"), ("3", "About once a week"), ("2", "About once a month"), ("1", "Less than monthly")],
}
EXTENSION_CHOICES = (
    [c("sns_gap", n, lbl) for n, lbl in [("stump", "Stumping"), ("fert", "Fertilizer application"),
                                          ("shade", "Shade tree planting and management"), ("none", "None of the above")]]
    + [c("coffee_form", "embisi", "Fresh berries (Embisi)", "", "luweero"), c("coffee_form", "kiboko", "Kiboko (Enkalu)", "", "luweero"),
       c("coffee_form", "kase", "Clean coffee (Kase)", "", "luweero"),
       c("coffee_form", "zimbisi", "Fresh red berries (Zimbisi)", "", "manafwa"),
       c("coffee_form", "zinyumu", "Parchment (Zinyumu)", "", "manafwa")]
    + [c("sns_fert_type", n, lbl) for n, lbl in [("npk", "NPK"), ("urea", "Urea"), ("can", "CAN"), ("dap", "DAP"),
                                                  ("other", "Other (specify)")]]
    + [c("sns_shade_origin", n, lbl) for n, lbl in [("retained", "Found them and kept them when clearing land"),
                                                     ("planted", "Planted them intentionally"), ("both", "Both")]]
    + [c("tree_benefit", n, lbl) for n, lbl in [("pests", "Resistance to pests"), ("drought", "Resilience to drought"),
                                                 ("hail", "Resilience to hailstorms"), ("mulch", "Mulching"), ("yield", "Increased yield"),
                                                 ("shade", "Provides shade for coffee plants"), ("other", "Others (specify)")]]
    + [c("tree_prune_freq", n, lbl) for n, lbl in [("1y", "Once a year"), ("2y", "Twice a year"), ("2yrs", "Once in two years"),
                                                    ("never", "Never")]]
    + [c("sns_when", n, lbl) for n, lbl in [("4", "Last month"), ("3", "Last 3 months"), ("2", "Last 6 months"),
                                             ("1", "More than 6 months ago")]]
    + [c("demo_site", n, lbl, "", d) for n, lbl, d in [
        ("kikoma", "Kikoma Musale Stepwise demo - Ssekandi Dan", "luweero"),
        ("kyalugondo", "Kyalugondo Stepwise demo - Nakagwa Stella", "luweero"),
        ("zirobwe", "Zirobwe Stepwise demo - Hajjat Sseguya", "luweero"),
        ("butta_makai", "Butta Stepwise demo - Makai William", "manafwa"),
        ("butta_wamburu", "Butta Stepwise demo - Willy Wamburu", "manafwa"),
        ("nalondo", "Nalondo Stepwise demo - Walimbwa Robert Webooya", "manafwa"),
        ("bugobero", "Bugobero TC Stepwise demo - Waneloba Wilson", "manafwa"),
        ("manafwa_tc", "Manafwa TC Stepwise demo - David Wabwire", "manafwa"),
        ("kimaluli", "Kimaluli Stepwise demo - Muyelelo Tom", "manafwa")]]
    + [c("yes_no_dk", "yes", "Yes"), c("yes_no_dk", "no", "No"), c("yes_no_dk", "dont_know", "Don't know")]
    + [c("alter_origin", n, lbl) for n, lbl in [("family", "Close family (sibling, parent, cousin)"), ("neighbour", "Neighbour (not related)"),
                                                 ("group", "Member of the same cooperative or farmer group"),
                                                 ("friend", "Friend from outside the village"), ("religious", "Religious group member"),
                                                 ("business", "Business or market connection"), ("other", "Others")]]
    + [c("alter_proximity", n, lbl) for n, lbl in [("household", "Same household"), ("village", "Same village"),
                                                    ("nearby", "Nearby village"), ("far", "Several villages away")]]
    + [c("alter_beliefsim", str(n), lbl) for n, lbl in [(1, "Very different"), (2, "Somewhat different"), (3, "Neutral"),
                                                         (4, "Somewhat similar"), (5, "Very similar")]]
    + [c("alter_compare", str(n), lbl) for n, lbl in [(1, "Much lower"), (2, "Slightly lower"), (3, "About the same"),
                                                       (4, "Slightly higher"), (5, "Much higher")]]
    + [c("alter_age", str(n), lbl) for n, lbl in [(1, "Much younger"), (2, "Slightly younger"), (3, "About the same"),
                                                   (4, "Slightly older"), (5, "Much older")]]
    + [c("influencer", n, lbl) for n, lbl in [("household", "Spouse or household member"), ("lead_farmer", "Lead farmer or model farmer"),
                                               ("neighbour", "Neighbour farmer or friend"), ("coop_member", "Cooperative or group member"),
                                               ("gov_ext", "Government extension officer"), ("ngo_ext", "NGO or private extension officer"),
                                               ("coop_ext", "Cooperative extension officer"), ("other", "Others")]]
    + [c("yes_no", "yes", "Yes"), c("yes_no", "no", "No")]
)

RELABEL = {
    "adm_enum_id": "1.2 Name of the enumerator",
    "adm_consent_script": ("Read: We are researchers from the International Institute of Tropical Agriculture (IITA) studying how coffee "
                           "farmers learn about and adopt coffee rejuvenation through stumping, inorganic fertilizer and shade trees, and "
                           "how these practices spread from farmer to farmer. The interview takes about 45-60 minutes. Participation is "
                           "free and voluntary: you may skip any question or stop at any time. Your answers are confidential and used only "
                           "for research; names, including those of other farmers you mention, will be coded or removed. For questions, "
                           "contact the Principal Investigator, Dr. Haroon Sseguya, IITA, +256 701 289929."),
    "adm_consent": "Are you willing to participate in this interview?",
    "adm_consent_decline": "Please provide the reason(s) for declining",
    "adm_adm1": "A.1.1 Region", "adm_adm2": "A.1.2 District", "adm_adm3": "A.2.2 Subcounty", "adm_adm4": "A.2.3 Parish",
    "adm_gps": "A.2.5 GPS location of the respondent",
    "rsp_name": "A.2 Respondent's name (surname first, then other names)",
    "rsp_sex": "A.3 Respondent's gender", "rsp_age": "A.4 Respondent's age",
    "rsp_phone1": "A.5 Phone number of the respondent or closest household member",
    "rsp_educ_years": "A.6 Number of years of schooling completed",
    "hhd_size": "A.7 Total number of household members (including the respondent)",
    "eco_rev_product_12m": "A.11 What is your household's annual income from coffee?",
    "rsp_group_member": "A.12 Are you a member of any cooperative or farmer group in your community?",
    "rsp_group_name": "A.12.1 What is the name of your cooperative or farmer group?",
    "pro_exp_years": "A.13 How many years have you been in active coffee production?",
    "exp_training": "C1 Have you attended any Stepwise or Climate-Smart Agriculture (CSA) training on improving your coffee "
                    "production in the past 12 months?",
    "net_gen_n": "D How many people in your community do you regularly discuss coffee farming with? (list up to five)",
    "net_alters": "People you discuss coffee farming with",
    "alter_name": "Name or identifier of this person (surname, then other name)",
    "alter_sex": "Gender of this person", "alter_role": "Role of this person",
    "alter_freq": "How frequently do you discuss coffee farming with this person?",
    "alter_trust": "How much do you trust this person's advice on coffee farming?",
    "cls_enum_comment": "Enumerator: additional comments",
}
REHINT = {
    "adm_enum_id": "Enter the surname first, followed by the other names.",
    "adm_gps": "Wait until the accuracy is below 10 metres before recording.",
    "rsp_phone1": "Any working number in the household. Do not start with 0 or +256, e.g. 785532537.",
    "rsp_educ_years": "P1 = 1 ... P7 = 7, O-Level = 11, A-Level = 13.",
    "eco_rev_product_12m": "Uganda shillings (UGX).",
}
RELEVANT = {"adm_consent_script": "", "adm_consent": "", "adm_gps": "", "rsp_group_name": "${rsp_group_member}='yes'"}
GROUP_LABELS = {"adm": "Introduction, consent and location", "rsp": "Section A: Respondent", "hhd": "Section A: Household",
                "frm": "Section A: Coffee farm", "pro": "Section A: Coffee experience", "eco": "Section A: Coffee income",
                "out": "Section B: Adoption of coffee farming technologies", "exp": "Section C: Exposure and proximity",
                "net": "Section D: Social network (name generator)", "per": "Section E: Influence and expectations",
                "cls": "Closing"}
SETTINGS = {"form_title": "ERAAL Social Network Study 2025 (built from SSV blocks)", "form_id": "sns_ssv",
            "version": "2026100501", "default_language": "English (en)", "style": "pages"}


def main():
    drop = {row[1] for stem in ORDER for row in load_block(stem)[0] if row[0] not in STRUCTURAL and row[1] not in KEEP}
    drop |= {row[1] for stem in ORDER for row in load_block(stem)[0] if row[0] == "begin_repeat" and row[1] not in KEEP}
    out = os.path.join(HERE, "sns_from_blocks.xlsx")
    assemble_form(ORDER, out, SETTINGS, drop=drop, replace_lists=REPLACE_LISTS, extensions=EXTENSIONS,
                  extension_choices=EXTENSION_CHOICES, relabel=RELABEL, rehint=REHINT, relevant_edits=RELEVANT,
                  group_labels=GROUP_LABELS,
                  set_cols={"adm_mode": {"default": "in_person"}, "adm_enum_id": {"type": "text", "required": "yes"},
                            "adm_adm1": {"required": "yes"}, "adm_adm2": {"choice_filter": "adm1=${adm_adm1}", "required": "yes"},
                            "adm_adm3": {"type": "text", "choice_filter": ""}, "adm_adm4": {"type": "text", "choice_filter": ""},
                            "rsp_name": {"required": "yes"}, "rsp_sex": {"required": "yes"},
                            "rsp_phone1": {"constraint": "regex(., '^[1-9][0-9]{8}$')",
                                           "constraint_message::English (en)": "9 digits, without 0 or +256"},
                            "exp_training": {"type": "select_one yes_no"},
                            "net_gen_n": {"constraint": ". >= 0 and . <= 5", "constraint_message::English (en)": "0-5",
                                          "required": "yes"},
                            "net_alters": {"repeat_count": "${net_gen_n}", "relevant": "${net_gen_n} > 0"},
                            "alter_freq": {"type": "select_one s21"}})


if __name__ == "__main__":
    main()
