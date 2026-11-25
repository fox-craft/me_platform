"""Assemble the scaling-event report (SEV) from the SSV v1.2 Question Library blocks:
ADM + PRG + EVT + INV + CLS (vocabulary/v1.2/library-blocks/); version 1.2.1.

The AID-I GLR (Burundi), AID-I Mozambique and RUNRES Phase II (Rwanda) forms
record one submission per participant, with the event's details repeated on
each. This form records one submission per EVENT, with the participants as
instances of evt/evt_participants, so events and participants count
separately without double counting.
  * ADM: adm_mode is a calculate 'event_report' (interview consent and
    interview location do not apply: declared in ssv_exempt); adm_date is the
    reporting date; adm_ssv_version stamps '1.2.0'; the reporter is adm_enum_id.
  * EVT: project, partner and location lists filled with the three projects'
    values; class, type and focus use the SSV v1.2 lists (the source form's
    dataSCRIBE codes are not available; source labels are recoded at migration).
  * INV: the two innovations seen in the data; readiness on S40 (0-9).
  * CLS: cls_enum_comment.

Output: ../../forms/scaling-events-SEV/v1.2/sev_from_blocks.xlsx
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
from ssvlib import assemble_form, load_block  # noqa: E402

ROOT = os.path.join(HERE, "..", "..")
BLOCKS = os.path.join(ROOT, "vocabulary", "v1.2", "library-blocks")
ORDER = ["01_ssv_adm", "27_ssv_prg", "25_ssv_evt", "26_ssv_inv", "13_ssv_cls"]   # 27 PRG: KPI, program, project (cascading)
STRUCTURAL = {"begin_group", "end_group", "begin_repeat", "end_repeat"}
KEEP_ADM_CLS = {"adm_enum_id", "adm_enum_id_oth", "adm_mode", "adm_ssv_version", "adm_date", "cls_enum_comment"}
EXEMPT = {"adm_consent": "event report (adm_mode event_report): no interview; the participant list has its own consent, evt_list_consent",
          "adm_adm1": "event report: the location is the event venue, evt_adm1 / evt_adm2"}
L = "label::English (en)"

REPLACE_LISTS = {
    "evt_projects": [("aid_i_glr", "AID-I GLR (Great Lakes Region)"),
                     ("aid_i_moz", "IITA Accelerated Innovation Delivery Initiative (AID-I) for Mozambique"),
                     ("runres_ii", "RUNRES Phase II (City Regions Food Systems, rural-urban nexus)")],
    "evt_partners": [("iita", "International Institute of Tropical Agriculture (IITA)"),
                     ("iiam", "Instituto de Investigação Agrária de Moçambique (IIAM)"),
                     ("capad", "Confédération des Associations des Producteurs Agricoles pour le Développement (CAPAD)"),
                     ("other", "Other (specify)")],
    "inv_list": [("seed", "Seed (improved variety)"), ("hqcpf_feed", "High-Quality Cassava Peel Flour (HQCPF) for animal feed"),
                 ("other", "Other (specify)")],
    "inv_crops": [("cassava", "Cassava"), ("maize", "Maize"), ("not_crop", "Not crop-based"), ("other", "Other (specify)")],
    # who reports: each project's focal point until the projects name their reporters (24 Nov 2026)
    "enumerators": [("glr_focal", "AID-I GLR focal point"), ("moz_focal", "AID-I Mozambique focal point"),
                    ("runres_focal", "RUNRES Phase II focal point"), ("other", "Other (specify)")],
}
RELABEL = {"adm_enum_id": "Who is reporting this event?", "adm_date": "Date of this report",
           "cls_enum_comment": "Comments on this event (optional)"}
REHINT = {"adm_date": "Defaults to today.", "cls_enum_comment": "",
          # designer notes from the blocks, cleared as the guide's Step 6 requires (24 Nov 2026)
          **{n: "" for n in ("adm_enum_id", "evt_project", "evt_class", "evt_type", "evt_focus", "evt_partner",
                             "evt_adm1", "rsp_age_band", "inv_name", "inv_crop")}}
GROUP_LABELS = {"adm": "Reporter", "prg": "KPI, program and project", "evt": "Event", "inv": "Innovation", "cls": "Closing"}
SSV_VERSION = "1.2.1"     # v1.2.0 plus block 27 PRG; the deploy script stamps the version it is given
SETTINGS = {"form_title": f"Scaling event report (built from SSV v{SSV_VERSION} blocks)", "form_id": "sev_event_report_ssv121",
            "version": "2026112401", "default_language": "English (en)", "style": "pages"}


def drop_set():
    rows = [row for stem in ("01_ssv_adm", "13_ssv_cls") for row in load_block(stem, BLOCKS)[0]]
    names = {row[1] for row in rows if row[0] not in STRUCTURAL and row[1] not in KEEP_ADM_CLS}
    return names | {"evt_participant_form_pattern", "inv_items_pattern"}


def main():
    assemble_form(ORDER, os.path.join(ROOT, "forms", "scaling-events-SEV", "v1.2", "sev_from_blocks.xlsx"), SETTINGS, drop=drop_set(), exempt=EXEMPT,
                  blocks_dir=BLOCKS, replace_lists=REPLACE_LISTS, relabel=RELABEL, rehint=REHINT,
                  group_labels=GROUP_LABELS, gate="",
                  set_cols={"adm_mode": {"type": "calculate", "calculation": "'event_report'", "required": "", L: "",
                                         "hint::English (en)": ""},
                            "adm_ssv_version": {"calculation": f"'{SSV_VERSION}'"}})


if __name__ == "__main__":
    main()
