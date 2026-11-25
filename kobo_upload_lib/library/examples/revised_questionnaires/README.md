# Revised questionnaires — the three forms of *From Questionnaire to KPI*, rebuilt from the library blocks

The "after" side of `docs/From_Questionnaire_to_KPI.docx`, as deployable
XLSForms and as printable copies. Each form was assembled from the question
library blocks by a builder script in the parent folder, so the questions
keep their canonical names and land at the paths the warehouse expects.

| Questionnaire | Builder | XLSForm | Printable copy | Questions | Feeds |
|---|---|---|---|---|---|
| A. Farmer Impact Survey (ICT4BXW, Rwanda, phone) | `../build_fis_form.py` | `fis_from_blocks.xlsx` | `FIS_revised_questionnaire.docx` | 45 in 9 groups | KPI 6, 6a, 12, 12s |
| B. Analogue campaign feedback survey (ICT4BXW, Rwanda, distribution) | `../build_ac_form.py` (+ `../rw_gazetteer_ac.json`) | `ac_from_blocks.xlsx` | `AC_revised_questionnaire.docx` | 33 in 6 groups | KPI 6 / 6a only under the inclusive reading (see the explainer) |
| C. Annual outcome and practice-adoption survey (Uganda; the form titled "…ICT Decision Support Tools") | `../build_ugo_form.py` | `ugo_from_blocks.xlsx` | `UGO_revised_questionnaire.docx` | 68 in 10 groups, 4 repeats | KPI 12, 12s; KPI 6 via the recommended EXP addition |

All three validate with `xls2xform` and import into KoboToolbox as forms
(they carry a `settings` sheet). Deploy, submit a test interview, pull with
`kobo_sync.py`, and the crosswalk below turns every answer into a column.

## `crosswalk_additions.csv`

The three forms carry 80 question paths that `crosswalk.csv` did not yet
know — the variables the explainer marked Added, Recoded into a new name, or
Restructured into a repeat (the practice roster, area/yield, seasonal income,
the beneficiary mirror, the distribution record, the planning figures), plus
the one study extension (`fis_food_impact_band`, flagged as such). Append the
file to `crosswalk.csv` and regenerate the views:

```sh
tail -n +2 library/examples/revised_questionnaires/crosswalk_additions.csv >> crosswalk.csv
python3 generate_views.py crosswalk.csv > views.sql
psql -d ssv -f views.sql
```

With the additions applied, every path of the three forms is mapped (drift
0 for each) and three new repeat views appear: `v_frm_frm_area_yield`,
`v_frm_frm_practice`, `v_eco_eco_inc_seasonal`. This was checked against
the local warehouse: 24 views generate and apply without error.

## What the builders demonstrate that the earlier examples did not

* `build_fis_form.py` renames a block question to carry its recall window
  (`kno_3y` → `kno_problem_seen_2y`), changes a question's type to the short
  form of a scale (`per_knowledge_change` as S1, `use_intent` as S28), and
  keeps a study extension under a study prefix.
* `build_ac_form.py` drives a three-level cascade from a JSON gazetteer
  parsed out of the original form, and turns a block question into a derived
  flag (`exp_registered` → the `exp_materials_received` calculate) so that
  the inclusive KPI 6 reading is a KPI-map decision, not a form pretending
  the receiver registered.
* `build_ugo_form.py` adds three repeat groups as extensions, uses a codelist
  (`prc_code`, 29 practices) where the original had ninety questions, and
  appends two blocks labelled as recommended additions. Its location fields
  are text until a Uganda gazetteer cascade is supplied.
* `ssvlib.assemble_form` now drops a whole repeat group when its
  `begin_repeat` name is in `drop` (needed to leave the livestock roster out
  of the Uganda form).

## KPI rules these forms need in the KPI map

* KPI 12 for practice-adoption surveys: `adopter := EXISTS (row of
  v_frm_frm_practice WHERE prc_applied = 1 AND prc_code IN <project's
  promoted list>)`.
* KPI 6 inclusive reading for distribution surveys (if adopted):
  `registered := exp_materials_received = 1 AND use_intent = 1`.
* Sex for disaggregation on proxy interviews: `COALESCE(bnf_sex, rsp_sex)`
  when `rsp_is_beneficiary = 0`.

None of these changes an existing rule; each is a row for the form's KPI
map, which is where the explainer says such decisions belong.
