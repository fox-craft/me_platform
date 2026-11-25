#!/usr/bin/env python3
"""Assemble the USAID ERAAL Activity IITA-NARO Annual Outcome Survey 2024, v7
(Uganda; vocabulary source code AOS) from the Question Library blocks.

The source is the 2023/24 round of the instrument whose earlier round is ICT
(build_ugo_form.py): the same consent, socio-demographics with the
beneficiary / respondent split, land tenure, seasonal on- and off-farm income,
coffee, bean and maize area, yield and some ninety practice questions (applied?
who decided? on what area?), and the resilience module. This builder takes
the ugo design (practices as the frm_practice repeat, area/yield and seasonal
income as repeats) and changes what differs:

  * the seasons are July-December 2023 and January-May 2024 (codes s2023b and
    s2024a; ICT's are s2021b and s2022a, so the two rounds stay apart);
  * area/yield and seasonal income use ugo's calculated repeats
    (ugo.season_repeats) with these seasons;
  * the source has no ICT tool or training questions, so ugo's recommended
    additions (KNO, USE, EXP) are not added, and it asks no PO member number,
    so rsp_program_id is not asked;
  * new in this round: the number of pest traps (prc_count, asked for the
    pest-trap practice), the pesticide names for coffee, what was used for
    sorting, grading, storage and drying (prc_detail, now also asked for those
    practices), and "other pest and disease management" and "other cultural
    practices" as their own practice codes;
  * the GPS reading, which the source takes at the end of the interview, stays
    in the adm group (the hint says when to take it).

Output: aos_from_blocks.xlsx   (validate: xls2xform aos_from_blocks.xlsx /tmp/t.xml)
"""
import copy
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import build_ugo_form as ugo  # noqa: E402
from ssvlib import assemble_form, c, load_block, r  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
ORDER = ["01_ssv_adm", "02_ssv_rsp", "15_ssv_hhd", "16_ssv_frm", "11_ssv_eco", "19_ssv_res", "13_ssv_cls"]
KEEP = ugo.KEEP - {"kno_tool_aware", "kno_tool_aware_oth", "use_ever_own", "use_freq", "exp_registered",
                   "exp_training_named", "rsp_program_id"}
STRUCTURAL = {"begin_group", "end_group", "begin_repeat", "end_repeat"}

PRACTICES = []
for code, label in ugo.PRACTICES:
    if code == "other":
        PRACTICES += [("other_pdm", "Other pest and disease management (specify)"),
                      ("other_cultural", "Other cultural practice (specify)")]
    PRACTICES.append((code, label))
DETAIL_CODES = ["improved_variety", "pesticide", "other_pdm", "other_fertility", "other_cultural",
                "ph_sorting", "ph_grading", "ph_storage", "ph_drying", "other"]

EXTENSION_CHOICES = (
    [ch for ch in ugo.EXTENSION_CHOICES if ch[0] not in ("season", "prc_code")]
    + [c("season", "s2023b", "July - December 2023"), c("season", "s2024a", "January - May 2024")]
    + [c("prc_code", n, lbl) for n, lbl in PRACTICES]
)

AREA_YIELD, INCOME = ugo.season_repeats((("s2023b", "July to December 2023"), ("s2024a", "January to May 2024")), "2023/24")

EXTENSIONS = {k: copy.deepcopy(v) for k, v in ugo.EXTENSIONS.items() if k != "use_freq"}
EXTENSIONS["eco"] = INCOME
_crops = EXTENSIONS["frm_crops"]
_start = next(i for i, row in enumerate(_crops) if row[0] == "begin_repeat" and row[1] == "frm_area_yield")
_end = next(i for i, row in enumerate(_crops) if row[0] == "end_repeat" and row[1] == "frm_area_yield")
_crops[_start:_end + 1] = AREA_YIELD
_detail = next(row for row in _crops if row[1] == "prc_detail")
_detail[2] = "Details: variety or product names; what was used for sorting, grading, storage or drying; the other practice"
_detail[5] = "${prc_applied}='yes' and (" + " or ".join(f"${{prc_code}}='{p}'" for p in DETAIL_CODES) + ")"
_crops.insert(next(i for i, row in enumerate(_crops) if row[1] == "prc_dm") + 1,
              r("integer", "prc_count", "How many pest traps do you have in this crop?",
                relevant="${prc_applied}='yes' and ${prc_code}='pest_traps'", constraint=ugo.NONNEG[0], cmsg=ugo.NONNEG[1]))

RELABEL = dict(ugo.RELABEL)
RELABEL.update({
    "adm_consent_script": ("Read: We are inviting you to take part in the annual outcome survey of the USAID ERAAL Activity "
                           "(Enhancing Resilience and Adaptive Agricultural Livelihoods in Uganda), carried out by IITA and NARO. "
                           "We will ask about your household, your land and income, your coffee, beans and maize in the 2023/24 "
                           "seasons, and shocks you faced. The interview takes about 25-30 minutes. Participation is voluntary "
                           "and answers are confidential."),
    "adm_consent": "Are you willing to participate in this interview?",
    "rsp_group_name": "Producer organization (PO), farmer group or cooperative name",
    "rsp_phone1": "Phone number of the respondent (household head) or the closest person in the household",
    "rsp_educ_years": "Number of years spent in formal education by the respondent (household head)",
    "frm_crops": "What major crops did you grow in 2023/24?",
})
REHINT = dict(ugo.REHINT)
REHINT.update({"adm_gps": "Take the reading at the homestead at the end of the interview; wait for an accuracy below 10 metres.",
               "rsp_group_member": "Ask the beneficiary whether they belong to a PO, farmer group or cooperative."})
GROUP_LABELS = {k: v for k, v in ugo.GROUP_LABELS.items() if k not in ("kno", "use", "exp")}
SETTINGS = {"form_title": "USAID ERAAL Annual Outcome Survey 2024 (built from SSV blocks)", "form_id": "aos_ssv",
            "version": "2026100502", "default_language": "English (en)", "style": "pages"}


def drop_set():
    names = {row[1] for stem in ORDER for row in load_block(stem)[0] if row[0] not in STRUCTURAL and row[1] not in KEEP}
    return names | {"frm_livestock"}          # the livestock repeat group is not asked in this survey


def main():
    assemble_form(ORDER, os.path.join(HERE, "aos_from_blocks.xlsx"), SETTINGS, drop=drop_set(),
                  replace_lists={k: v for k, v in ugo.REPLACE_LISTS.items() if k not in ("kno_tool_aware", "exp_training_named")},
                  extensions=EXTENSIONS, extension_choices=EXTENSION_CHOICES, relabel=RELABEL, rehint=REHINT,
                  relevant_edits=ugo.RELEVANT, group_labels=GROUP_LABELS,
                  set_cols={"adm_mode": {"default": "in_person"}, "adm_enum_id": {"type": "text", "required": "yes"},
                            "adm_adm2": {"type": "text", "choice_filter": ""}, "adm_adm3": {"type": "text", "choice_filter": ""},
                            "adm_adm4": {"type": "text", "choice_filter": ""},
                            "frm_land_unit": {"default": "acre"},
                            "res_coping": {"type": "text"},
                            "res_ability_now": {"type": "select_one res_ability"}, "res_ability_next": {"type": "select_one res_ability"},
                            "rsp_sex": {"required": "yes"},
                            "rsp_phone1": {"constraint": "regex(., '^[1-9][0-9]{8}$')",
                                           "constraint_message::English (en)": "9 digits, without the leading 0 or +256"}},
                  move={"rsp_is_beneficiary": "rsp_group_name"})


if __name__ == "__main__":
    main()
