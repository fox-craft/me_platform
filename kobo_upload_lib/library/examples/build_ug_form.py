#!/usr/bin/env python3
"""Assemble the expert-elicitation workshop "Analysing Expert Perceptions of
Farmer Business Models in the Context of Climate-Smart Agriculture Technology
Adoption — a SWOT-AHP analysis of smallholder coffee farmers in Uganda"
(vocabulary source code UG) from the Question Library blocks.

The source form is filled in by coffee-sector experts on their own phones
during a one-day Delphi workshop. It has four parts, which map onto the PRO
and ELI modules:

  1. who the expert is      -> PRO (expert category, experience, organization,
                               business model) and rsp_age;
  2. rank the nine business-model-canvas elements 1-9
                            -> eli_rank_item, a repeat over the elements;
  3. accept or reject each element's proposed sub-items and add new ones
                            -> eli_item_validate (a repeat over the elements,
                               choices filtered to the element) and the
                               eli_item_added repeat;
  4. the completed farmer business model, then a SWOT of what promotes or
     holds back farmers' adherence to it
                            -> eli_model_complete (a repeat over the
                               elements) and eli_swot_s/w/o/t (one repeat
                               each).

Parts 1-3 follow the published form page by page. The model completion and
the SWOT are described in the study protocol but not on the form pages, so
they are built here from the vocabulary's definitions of the ELI variables.

The ELI block ships these variables as [DESIGN REQUIRED] notes; this builder
is the reference design for them. Element and sub-item codes are study
specific; the variable names are not.

Output: ug_from_blocks.xlsx   (validate: xls2xform ug_from_blocks.xlsx /tmp/t.xml)
"""
import os
import sys

from openpyxl import load_workbook

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from ssvlib import CODES, c, load_block, r  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
ORDER = ["01_ssv_adm", "02_ssv_rsp", "03_ssv_pro", "14_ssv_eli", "13_ssv_cls"]
KEEP = {
    "adm_mode", "adm_consent_script", "adm_consent", "adm_consent_undstd", "adm_consent_reexplain",
    "adm_consent_decline", "adm_end_declined", "adm_eligible", "adm_eligible_end",
    "rsp_age",
    "pro_expert_cat", "pro_exp_years", "pro_org_name", "pro_org_years", "pro_org_focus", "pro_org_model",
    "cls_resp_comment",
}
STRUCTURAL = {"begin_group", "end_group", "begin_repeat", "end_repeat"}

# The nine business-model-canvas elements, in the order the form ranks them.
ELEMENTS = [("customers", "Customers"), ("value_prop", "Value proposition"), ("channels", "Channels"),
            ("relationships", "Customer relationships"), ("revenue", "Revenue streams"),
            ("key_activities", "Key activities"), ("partnerships", "Key partnerships"),
            ("cost_structure", "Cost structure"), ("key_resources", "Key resources")]
# Proposed composition of each element (part 3 of the form); experts accept, reject or add. Codes carry
# the source form's element prefix (CS_, VP_, CH_ ...) so they stay unique and exported columns stay short.
PREFIX = {"customers": "cs", "value_prop": "vp", "channels": "ch", "relationships": "rl", "revenue": "rs",
          "key_resources": "kr", "key_activities": "ka", "partnerships": "pa", "cost_structure": "co"}
SUBITEMS = {
    "customers": [("farmer", "Fellow farmer"), ("middlemen", "Middlemen"), ("cooperative", "Cooperative")],
    "value_prop": [("flowering", "Flowering coffee"), ("red", "Red cherries"), ("dried", "Dried cherries"),
                   ("faq", "Fair average quality (FAQ)"), ("powdered", "Powdered coffee")],
    "channels": [("direct", "Direct"), ("virtual", "Virtual"), ("both", "Direct and virtual")],
    "relationships": [("first_time", "First-time relationship"), ("existing", "Existing relationship"),
                      ("one_time", "One-time relationship"), ("internal", "Internal"), ("external", "External"),
                      ("loyalty", "Customer loyalty"), ("feedback", "Feedback"), ("free_deliv", "Free delivery"),
                      ("discount", "Discount prices"), ("credit", "Give product on credit")],
    "revenue": [("farm_sales", "On-farm sales"), ("credit", "Credit / loan schemes"), ("remittance", "Remittance")],
    "key_resources": [("human", "Human"), ("financial", "Financial"), ("environment", "Environmental"),
                      ("admin", "Administrative"), ("training", "Training")],
    "key_activities": [("on_farm", "On-farm"), ("off_formal", "Off-farm, formal"), ("off_inform", "Off-farm, informal")],
    "partnerships": [("informal", "Informal"), ("formal", "Formal"), ("both", "Formal and informal")],
    "cost_structure": [("fertilizers", "Fertilizers"), ("chemicals", "Chemicals"), ("seed", "Seed"), ("labour", "Labour"),
                       ("harvesting", "Harvesting"), ("marketing", "Marketing"), ("transport", "Transportation"),
                       ("assets", "Buying fixed assets")],
}


def by_position(values):
    """XPath picking values[i] for the i-th instance of the enclosing repeat."""
    expr = f"'{values[-1]}'"
    for i in range(len(values) - 2, -1, -1):
        expr = f"if(position(..) = {i + 1}, '{values[i]}', {expr})"
    return expr


def element_header(prefix):
    """Two calculates naming the element of this repeat instance, and a note showing it."""
    return [r("calculate", f"{prefix}_element", calc=by_position([e for e, _ in ELEMENTS])),
            r("calculate", f"{prefix}_element_label", calc=by_position([lbl for _, lbl in ELEMENTS])),
            r("note", f"{prefix}_element_note", "**${" + prefix + "_element_label}**")]


def swot_repeat(letter, word, prompt):
    return [r("begin_repeat", f"eli_swot_{letter}_list", f"{word} — one entry each"),
            r("text", f"eli_swot_{letter}", prompt, required="yes"),
            r("end_repeat", f"eli_swot_{letter}_list")]


N = len(ELEMENTS)
ELI = [   # rows of the ELI group, inserted after its begin_group
    r("note", "eli_rank_intro", "Round 1. Rate how important each element of a business model is for a smallholder coffee farmer "
      "adopting climate-smart agriculture technologies, from 1 (least important) to 9 (very important)."),
    r("begin_repeat", "eli_rank", "Importance of the business-model elements", rcount=str(N)),
    *element_header("eli_rank"),
    r("integer", "eli_rank_item", "Importance of ${eli_rank_element_label} (1 = least important, 9 = very important)",
      required="yes", constraint=f"{CODES} or (. >= 1 and . <= 9)", cmsg="1-9, or -97 / -98 / -99"),
    r("end_repeat", "eli_rank"),
    r("note", "eli_validate_intro", "Round 2. For each element, tick the proposed components you accept. Leave unticked the ones you "
      "reject. Components you would add are recorded after this round."),
    r("begin_repeat", "eli_validate", "Composition of each element", rcount=str(N)),
    *element_header("eli_validate"),
    r("select_multiple eli_subitem", "eli_item_validate", "Which proposed components of ${eli_validate_element_label} do you accept?",
      hint="Unticked = rejected.", cfilter="element=${eli_validate_element}"),
    r("end_repeat", "eli_validate"),
    r("select_one yes_no", "eli_item_add_any", "Would you add any components that are not on the lists?", required="yes"),
    r("begin_repeat", "eli_item_added", "Components to add — one entry each", relevant="${eli_item_add_any}='yes'"),
    r("select_one eli_element", "eli_item_add_element", "Element", required="yes"),
    r("text", "eli_item_add_text", "Component to add", required="yes"),
    r("end_repeat", "eli_item_added"),
    r("note", "eli_model_intro", "Round 3. Complete a business model for a smallholder coffee farmer adopting climate-smart "
      "agriculture technologies, using the components validated in round 2."),
    r("begin_repeat", "eli_model", "Farmer business model", rcount=str(N)),
    *element_header("eli_model"),
    r("text", "eli_model_complete", "What should the farmer's business model contain for ${eli_model_element_label}?", appearance="multiline"),
    r("end_repeat", "eli_model"),
    r("note", "eli_swot_intro", "Round 4. What could promote or hold back smallholder coffee farmers' adherence to a business model "
      "when they take up climate-smart agriculture technologies? Add as many entries as you need under each heading."),
    *swot_repeat("s", "Strengths", "Strength (internal to the farmer or the farm business)"),
    *swot_repeat("w", "Weaknesses", "Weakness (internal to the farmer or the farm business)"),
    *swot_repeat("o", "Opportunities", "Opportunity (external)"),
    *swot_repeat("t", "Threats", "Threat (external)"),
]

EXTENSIONS = {
    "eli": ELI,
    "pro_org_model": [r("text", "pro_org_model_which", "If yes, which business model does your organization follow when engaging in business?",
                        relevant="${pro_org_model}='yes'")],
}

REPLACE_LISTS = {
    "adm1": [("central", "Central"), ("eastern", "Eastern"), ("northern", "Northern"), ("western", "Western")],
    "pro_expert_cat": [("coffee_farming", "Coffee farming experience in Uganda for 10 years or more"),
                       ("coffee_sector", "Worked in the coffee sector for 10 years or more"),
                       ("coffee_business", "Engaged in coffee business for 10 years or more"),
                       ("smallholders", "Engaged with smallholder coffee farmers for 10 years or more"),
                       ("business", "General business knowledge")],
}

RELABEL = {
    "adm_adm1": "Region of Uganda where you mainly work",
    "adm_consent_script": ("This form collects expert opinions on business models for smallholder coffee farmers adopting "
                           "climate-smart agriculture technologies, during today's Delphi workshop. It takes about 45 minutes "
                           "across the sessions. Your answers are confidential and reported only in aggregate. Taking part is "
                           "voluntary and you may stop at any time."),
    "adm_consent": "Do you agree to take part?",
    "adm_consent_undstd": "Did you understand the explanation of the study given at the start of the workshop?",
    "adm_consent_reexplain": "Please ask the facilitator to explain the study again before you continue.",
    "adm_consent_decline": "Reason for declining (optional)",
    "adm_end_declined": "Thank you. Please submit the form now.",
    "adm_eligible": "Do you meet at least one of the expert selection criteria (listed in the next question)?",
    "adm_eligible_end": "Thank you. This study is limited to experts who meet at least one criterion. Please submit the form now.",
    "rsp_age": "Your age (completed years)",
    "pro_expert_cat": "Which of the expert criteria do you meet? (select all that apply)",
    "pro_exp_years": "Number of years of experience in the field",
    "pro_org_name": "Name of your organization",
    "pro_org_years": "Number of years your organization has been in operation",
    "pro_org_focus": "Main focus of your organization",
    "pro_org_model": "Does your organization operate on a structured business model?",
    "cls_resp_comment": "Any other comments on the business-model elements or this exercise?",
}
REHINT = {"adm_consent_script": "", "adm_consent_decline": "", "adm_consent": "", "adm_eligible": "", "rsp_age": "", "pro_expert_cat": "", "pro_exp_years": "", "pro_org_years": ""}
RELEVANT = {"adm_consent_script": "", "adm_consent": ""}
GROUP_LABELS = {"adm": "Consent", "rsp": "About you", "pro": "1. Expert and organization profile", "eli": "2-4. Delphi rounds",
                "cls": "Closing"}
SETTINGS = {"form_title": "Expert perceptions of farmer business models, SWOT-AHP, Uganda (built from SSV blocks)",
            "form_id": "ug_ssv", "version": "2026100501", "default_language": "English (en)", "style": "pages"}


def drop_set():
    return {row[1] for stem in ORDER if stem != "14_ssv_eli" for row in load_block(stem)[0]
            if row[0] not in STRUCTURAL and row[1] not in KEEP}


def add_choice_filter_column(path):
    """The choices sheet written by ssvlib has no column for eli_subitem's filter; add 'element'."""
    wb = load_workbook(path)
    ws = wb["choices"]
    element = {f"{PREFIX[e]}_{s}": e for e, items in SUBITEMS.items() for s, _ in items}
    col = ws.max_column + 1
    ws.cell(row=1, column=col, value="element")
    ws.cell(row=1, column=col)._style = ws.cell(row=1, column=1)._style
    for row in range(2, ws.max_row + 1):
        if ws.cell(row=row, column=1).value == "eli_subitem":
            ws.cell(row=row, column=col, value=element[ws.cell(row=row, column=2).value])
    wb.save(path)


def main():
    from ssvlib import assemble_form
    out = os.path.join(HERE, "ug_from_blocks.xlsx")
    ext_choices = [c("eli_subitem", f"{PREFIX[e]}_{s}", lbl) for e, items in SUBITEMS.items() for s, lbl in items]
    ext_choices += [c("eli_element", e, lbl) for e, lbl in ELEMENTS]
    # The ELI block's rows ([DESIGN REQUIRED] notes plus eli_rank_item) are replaced by the design above.
    eli_names = {row[1] for row in load_block("14_ssv_eli")[0] if row[0] not in STRUCTURAL}
    assemble_form(ORDER, out, SETTINGS, drop=drop_set() | eli_names, replace_lists=REPLACE_LISTS,
                  extensions=EXTENSIONS, extension_choices=ext_choices,
                  relabel=RELABEL, rehint=REHINT, relevant_edits=RELEVANT, group_labels=GROUP_LABELS,
                  set_cols={"adm_mode": {"default": "workshop", "required": "yes"},
                            "pro_org_focus": {"type": "text"}, "pro_expert_cat": {"required": "yes"}})
    add_choice_filter_column(out)


if __name__ == "__main__":
    main()
