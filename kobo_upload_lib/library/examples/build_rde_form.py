#!/usr/bin/env python3
"""Assemble "Restoring Degraded Environments for Improved Livelihoods in
Refugee Settlements and Host Communities in Uganda", protocol P01, plot
characterization for selecting demo plots of the Stepwise approach (Kamwenge
and Kikuube; vocabulary source code RDE), from the Question Library blocks.

The source is the GSTIC protocol P01 (build_gst_form.py) re-used by the REDAA
project: the same consent, location, socio-demographics and observed coffee
plot characterization, question for question. This builder therefore takes
GST's design and changes only what differs:

  * the districts are Kamwenge and Kikuube (Western region);
  * the introduction names the project and its objective (demo plots of the
    Stepwise approach);
  * "has the farmer hosted a demo garden before?" is exp_demo_hosted, a
    question of the vocabulary's exp_demo variable (whose sources include
    GST and RDE). GST, built earlier, carries the same question as the study
    extension gst_demo_hosted; the two should be read as one variable.

Recodes against the source are those of GST: varieties are a list, education
is years in school, group membership is rsp_group_member with the group name.

Output: rde_from_blocks.xlsx   (validate: xls2xform rde_from_blocks.xlsx /tmp/t.xml)
"""
import copy
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import build_gst_form as gst  # noqa: E402
from ssvlib import assemble_form, r  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))

EXTENSIONS = copy.deepcopy(gst.EXTENSIONS)
EXTENSIONS["rsp_name"] = [r("select_one yes_no", "exp_demo_hosted", "2.4 Has the farmer hosted a demo garden before?")]
REPLACE_LISTS = dict(gst.REPLACE_LISTS, adm2=[("kamwenge", "Kamwenge", "western"), ("kikuube", "Kikuube", "western")])
RELABEL = dict(gst.RELABEL, adm_consent_script=(
    "Read to the farmer: the project Restoring Degraded Environments for Improved Livelihoods in Refugee Settlements and "
    "Host Communities is selecting plots for demonstrations of the Stepwise approach. We would like to ask about you and "
    "your coffee and to look at the plot. Participation is voluntary."))
SETTINGS = {"form_title": "Restoring Degraded Environments, Uganda: plot characterization (built from SSV blocks)",
            "form_id": "rde_ssv", "version": "2026100501", "default_language": "English (en)", "style": "pages"}


def main():
    assemble_form(gst.ORDER, os.path.join(HERE, "rde_from_blocks.xlsx"), SETTINGS, drop=gst.drop_set(),
                  replace_lists=REPLACE_LISTS, extensions=EXTENSIONS, relabel=RELABEL, rehint=gst.REHINT,
                  relevant_edits={"adm_consent_script": "", "adm_consent": "", "adm_gps": ""},
                  group_labels=gst.GROUP_LABELS,
                  set_cols={"adm_mode": {"default": "in_person"}, "adm_enum_id": {"type": "text", "required": "yes"},
                            "adm_adm1": {"required": "yes", "default": "western"},
                            "adm_adm2": {"choice_filter": "adm1=${adm_adm1}", "required": "yes"},
                            "adm_adm3": {"type": "text", "choice_filter": ""}, "adm_adm4": {"type": "text", "choice_filter": ""},
                            "rsp_phone1": {"constraint": "regex(., '^[1-9][0-9]{8}$')",
                                           "constraint_message::English (en)": "9 digits, without the leading 0 or +256"},
                            "plt_area": {"constraint": gst.DEMO[0], "constraint_message::English (en)": gst.DEMO[1]}},
                  move={"rsp_group_member": "rsp", "rsp_group_name": "rsp_group_member"})


if __name__ == "__main__":
    main()
