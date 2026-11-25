#!/usr/bin/env python3
"""Assemble the pVAM KII guide (PVM) from the SSV v1.3 Question Library blocks.

Same questionnaire as build_pvam_form.py (v1.2), which this script imports.
What changes with v1.3: the questions that were study extensions in the v1.2
build are now block questions, so they are taken from the blocks instead of
being added by hand: adm_consent_record (asked because adm_audio = 'yes'),
rsp_group_size, pro_members_n, pro_pvam_share_pct, pro_referral_ok and
fsn_maize_freq. Their names and paths are unchanged, so the data columns are the
same. New: adm_ssv_version stamps '1.3'.

Output: pvam_from_blocks_v13.xlsx
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, ".."))
import build_pvam_form as P  # noqa: E402
from ssvlib import assemble_form, load_block  # noqa: E402

BLOCKS = os.path.join(HERE, "..", "..", "vocabulary", "pilot", "library-blocks-v1.3")
FROM_BLOCKS = {"adm_consent_record", "rsp_group_size", "pro_members_n", "pro_pvam_share_pct", "pro_referral_ok", "fsn_maize_freq"}
KEEP = P.KEEP | FROM_BLOCKS | {"adm_audio", "adm_ssv_version"}
L, H = "label::English (en)", "hint::English (en)"


def without(rows):
    return [row for row in rows if row[1] not in FROM_BLOCKS]


EXTENSIONS = {}
for ext in (P.PRO_EXT, P.FRM_EXT, P.KNO_EXT, P.USE_EXT, P.PER_EXT, P.CMP_EXT, P.NDS_EXT):   # ADM_EXT, RSP_EXT: now block questions
    for after, rows in ext.items():
        EXTENSIONS[after] = without(rows)
EXTENSIONS["fsn_maize_freq"] = without(P.FSN_EXT["fsn"])            # fsn_maize_forms_rec follows the block question

SETTINGS = dict(P.SETTINGS, form_title=P.SETTINGS["form_title"].replace("v1.2", "v1.3"),
                form_id="pvam_kii_ssv13", version="2026110501")


def drop_set():
    rows = [row for stem in P.ORDER for row in load_block(stem, BLOCKS)[0]]
    return ({row[1] for row in rows if row[0] not in P.STRUCTURAL and row[1] not in KEEP}
            | {row[1] for row in rows if row[0] == "begin_repeat" and row[1] not in KEEP})


def main():
    SEED, MAN, FGD = P.SEED, P.MAN, P.FGD
    relevant = {"adm_consent_script": "", "adm_consent": "", "adm_gps": "",
                "frm_land": P.roles_in([MAN]), "frm_land_unit": P.roles_in([MAN]),
                "use_supported_n": P.roles_in([P.EXT]), "pro_exp_years": "",
                "rsp_group_size": P.roles_in([FGD]), "pro_members_n": P.roles_in([MAN]),
                "pro_pvam_share_pct": P.roles_in([SEED]), "pro_referral_ok": P.roles_in([SEED]),
                "fsn_maize_freq": P.roles_in([FGD])}
    relabel = dict(P.RELABEL,
                   adm_consent_record="Does the respondent agree to the interview being audio-recorded?",
                   rsp_group_size="Number of participants in the group discussion",
                   pro_members_n="How many members do you currently have in your chapter or association?",
                   pro_pvam_share_pct="What percentage of total sales was pro-vitamin A (pVAM) maize?",
                   pro_referral_ok="Can you link us up with your five major clients?")
    rehint = dict(P.REHINT, adm_consent_record="If no, type the key points of each answer in the notes field at the end instead.",
                  rsp_group_size="", pro_members_n="", pro_pvam_share_pct="Percentage, without the sign.", pro_referral_ok="",
                  fsn_maize_freq="")
    set_cols = {"adm_mode": {"default": "in_person"},
                "adm_enum_id": {"type": "text", "required": "yes", L: "Interviewer name"},
                "adm_audio": {"calculation": "'yes'"},
                "adm_adm1": {"required": "yes", "default": "kaduna"},
                "adm_adm2": {"type": "text", "choice_filter": "", "required": "yes"},
                "rsp_role": {"required": "yes"}, "rsp_name": {"required": "yes"},
                "pro_org_name": {"required": "yes"}, "pro_org_focus": {"type": "text", "required": "yes"},
                "frm_land": {"required": "yes"}, "frm_land_unit": {"required": "yes"},
                "use_supported_n": {"required": "yes", "constraint": P.NUM(0, 100000)[0], "constraint_message::English (en)": P.NUM(0, 100000)[1]},
                "pro_exp_years": {"constraint": P.NUM(0, 70)[0], "constraint_message::English (en)": P.NUM(0, 70)[1]},
                "rsp_phone1": {"constraint": "regex(., '^[0-9]{10,11}$')", "constraint_message::English (en)": "10-11 digits"},
                "rsp_group_size": {"required": "yes"}, "pro_members_n": {"required": "yes"},
                "pro_pvam_share_pct": {"required": "yes"}, "pro_referral_ok": {"required": "yes"},
                "fsn_maize_freq": {"required": "yes"}}
    move = {"rsp_role": "rsp", "rsp_group_size": "rsp_role", "pro_exp_years": "pro_org_focus",
            "pro_pvam_share_pct": "pro_seed_sold_t_2025", "pro_referral_ok": "pro_buyer_db_rec",
            "pro_members_n": "pro_processors_rec", "fsn_maize_freq": "fsn", "fsn_maize_forms_rec": "fsn_maize_freq"}
    assemble_form(P.ORDER, os.path.join(HERE, "pvam_from_blocks_v13.xlsx"), SETTINGS, drop=drop_set(), exempt=P.EXEMPT,
                  blocks_dir=BLOCKS, replace_lists=P.REPLACE_LISTS, extensions=EXTENSIONS,
                  extension_choices=P.EXTENSION_CHOICES, relabel=relabel, rehint=rehint, group_labels=P.GROUP_LABELS,
                  relevant_edits=relevant, set_cols=set_cols, move=move)


if __name__ == "__main__":
    main()
