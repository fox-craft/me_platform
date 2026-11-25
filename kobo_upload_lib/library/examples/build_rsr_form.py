#!/usr/bin/env python3
"""Assemble the IITA Rwanda Staff Retreat 2024 survey (vocabulary source code
RSR) from the Question Library blocks.

The source (on Ona) is a short, anonymous online survey of staff ahead of the
retreat: are you aware of the upcoming retreat, the top three topics you would
like covered, the icebreaker activities you like most, and a comment.

How the source maps onto the vocabulary — the reference design for an
anonymous internal survey:

  * adm_anon is 'yes', so the anonymity notice is shown instead of the consent
    script and question, and no name, phone, enumerator or location is asked;
    the groups are not consent-gated (gate="");
  * adm_mode is 'online' (self-administered);
  * awareness of the retreat is kno_event_aware;
  * the three topics are the nds_topic_ranked repeat with exactly three
    instances (nds_topic_rank 1-3 from the instance position);
  * the icebreaker activities have no vocabulary variable and are the study
    extension rsr_icebreakers (+ rsr_icebreakers_oth);
  * the comment is cls_resp_comment.

Output: rsr_from_blocks.xlsx   (validate: xls2xform rsr_from_blocks.xlsx /tmp/t.xml)
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from ssvlib import assemble_form, c, load_block, r  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
ORDER = ["01_ssv_adm", "05_ssv_kno", "12_ssv_nds", "13_ssv_cls"]
STRUCTURAL = {"begin_group", "end_group", "begin_repeat", "end_repeat"}
KEEP = {"adm_mode", "adm_anon", "adm_anon_notice", "kno_event_aware", "nds_topic_ranked", "nds_topic", "nds_topic_rank",
        "cls_resp_comment"}
ORDINAL = "if(position(..) = 1, 'first (1st)', if(position(..) = 2, 'second (2nd)', 'third (3rd)'))"

EXTENSIONS = {
    "nds_topic_ranked": [r("calculate", "nds_topic_ordinal", calc=ORDINAL)],
    "cls": [
        r("select_multiple rsr_icebreakers", "rsr_icebreakers", "Select the icebreaker activities that you like the most",
          hint="For more about these activities, see https://www.quizbreaker.com/icebreakers-for-adults"),
        r("text", "rsr_icebreakers_oth", "Kindly provide the other icebreaker activity you love the most",
          relevant="selected(${rsr_icebreakers}, 'other')")],
}
EXTENSION_CHOICES = [c("rsr_icebreakers", n, lbl) for n, lbl in [
    ("sweet_stories", "Sweet stories"), ("neighbours", "Neighbours"), ("first_job", "My first job"), ("other", "Other (specify)")]]
RELABEL = {
    "adm_anon_notice": ("IITA Rwanda Staff Retreat 2024 is a collaborative event to foster teamwork, enhance communication "
                        "and align organizational goals: a chance to reflect on past achievements, plan for the future and "
                        "take part in team-building activities in a relaxed setting. Ideas and responses will remain anonymous."),
    "kno_event_aware": "Are you aware of the upcoming Staff Retreat?",
    "nds_topic_ranked": "Kindly provide the top 3 issues or topics you would like to be covered during the retreat",
    "nds_topic": "Please share the ${nds_topic_ordinal} topic you would like to see covered during the retreat",
    "cls_resp_comment": "Comment",
}
GROUP_LABELS = {"adm": "IITA Rwanda Staff Retreat 2024", "kno": "The retreat",
                "nds": "Your proposed activities and suggestions", "cls": "Icebreakers and comment"}
SETTINGS = {"form_title": "IITA Rwanda Staff Retreat 2024 (built from SSV blocks)", "form_id": "rsr_ssv",
            "version": "2026100501", "default_language": "English (en)", "style": "pages"}


def drop_set():
    """Every block question not kept, and every repeat not kept."""
    rows = [row for stem in ORDER for row in load_block(stem)[0]]
    return ({row[1] for row in rows if row[0] not in STRUCTURAL and row[1] not in KEEP}
            | {row[1] for row in rows if row[0] == "begin_repeat" and row[1] not in KEEP})


EXEMPT = {  # anonymous staff survey: no consent interview, no identity, no location (see the docstring)
    "adm_consent": "anonymous: the anonymity notice replaces the consent question",
    "adm_adm1": "anonymous: no location is asked",
    "rsp_sex": "anonymous: no respondent details are asked",
    "rsp_id": "anonymous: no respondent ID; the survey does not feed the respondent-count KPIs",
}

def main():
    assemble_form(
        ORDER, os.path.join(HERE, "rsr_from_blocks.xlsx"), SETTINGS, drop=drop_set(), exempt=EXEMPT,
        extensions=EXTENSIONS, extension_choices=EXTENSION_CHOICES,
        relabel=RELABEL, group_labels=GROUP_LABELS, gate="",
        set_cols={"adm_mode": {"type": "calculate", "calculation": "'online'"}, "adm_anon": {"calculation": "'yes'"},
                  "nds_topic_ranked": {"repeat_count": "3"}, "nds_topic": {"required": "yes"}})


if __name__ == "__main__":
    main()
