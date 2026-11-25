#!/usr/bin/env python3
"""Template for a new module block. Copy to build_library_<module>.py, replace
the three-letter module code and the rows, run it, then validate:

    python3 build_library_xyz.py && xls2xform ssv_xyz_block.xlsx /tmp/xyz.xml

Rules that keep the block warehouse-compatible:
  * the group name IS the module code (lower case) and every question name
    starts with '<module>_' — that is what puts answers at <module>/<name>;
  * use the vocabulary's canonical names exactly (see the vocabulary v1.2
    document, section 5) and add each new one to crosswalk.csv;
  * numeric questions admit the reserved codes via numeric_constraint();
  * yes/no questions use S["yes_no"]; scales come from S[...] in ssvlib.py.
"""
from ssvlib import r, c, S, numeric_constraint, write_block

MODULE = "xyz"                      # e.g. "rsp"
TITLE = "Module title"              # e.g. "Respondent identification"

age_c, age_msg = numeric_constraint(16, 120)

SURVEY = [
    r("begin_group", MODULE, TITLE, hint="Standardized Survey Vocabulary v1.2 — Module XYZ."),
    r("select_one yes_no", f"{MODULE}_example_flag", "An example yes/no question", required="yes"),
    r("integer", f"{MODULE}_example_age", "Age in completed years",
      hint="-98 refused, -99 don't know", constraint=age_c, cmsg=age_msg),
    r("select_one s4", f"{MODULE}_example_extent", "To what extent ... ?"),
    r("select_multiple example_list", f"{MODULE}_example_multi", "Which of these apply?"),
    r("text", f"{MODULE}_example_multi_oth", "Other (specify)",
      relevant=f"selected(${{{MODULE}_example_multi}}, 'other')"),
    r("end_group"),
]

CHOICES = S["yes_no"] + S["s4"] + [
    c("example_list", "a", "Option A"),
    c("example_list", "b", "Option B"),
    c("example_list", "other", "Other (specify)"),
]

write_block(f"ssv_{MODULE}_block.xlsx", SURVEY, CHOICES)
