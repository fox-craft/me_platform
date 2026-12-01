# Training registration and follow-up (TRN)

Two KoboToolbox forms built from the SSV 1.2.0 library blocks, following the paper questionnaires
"Training Registration Form" (Part 1) and "Follow-up Survey: Practices Applied" (Part 2). The paper copies are
labelled "SSV v1.4": that is the same vocabulary, released on this platform as 1.2.0.

| File in `v1.2/` | One submission per | Blocks | Form ID |
|---|---|---|---|
| `trn_registration_from_blocks.xlsx` | training (participants are a repeat) | ADM, EVT | `trn_registration_ssv120` |
| `trn_followup_from_blocks.xlsx` | person interviewed (practices are a repeat) | ADM, PRG, RSP, FRM + practice repeat | `trn_followup_ssv120` |

Do not edit the `.xlsx` files by hand. Change `library/examples/build_trn_forms_v12.py` and rebuild, from
`kobo_upload_lib/`:

    .venv/bin/python library/examples/build_trn_forms_v12.py

Both forms pass `xls2xform` with ODK Validate and the SSV core-field check (registration rebuilt without the PRG
block on 1 Dec 2026, form version `2026120102`, which also names the DR Congo as the platform does; follow-up unchanged since 30 Nov 2026). They have not been
uploaded to a KoboToolbox server or filled in on a device.

## Before deploying

1. **Consent statements.** Both forms show "[Insert the project's approved consent statement here before
   deploying.]". Replace `CONSENT_PLACEHOLDER` in the builder (the two parts may need different wording) and rebuild.
2. **Follow-up KPI (M&E decision).** The paper says it feeds "KPI 12 and 12s", which are SSV pilot numbers. The
   platform's PR12 counts *innovations accepted by scaling partners*, which a farmer practice survey does not
   measure. The form therefore has no default KPI, but the question is required: **do not start collection until
   M&E has said which KPI to pick**, or has defined a new one. The form also has no `use_freq` question.
3. **Projects.** Both forms take their project lists from `vocabulary/v1.2/prg_options/`. The registration form's
   project question (A2) offers every project in `projects.csv`; add a new project there (export from the platform)
   and rebuild. The follow-up form also asks KPI and programme: for PR6 its lists currently reach only
   `aid_i_glr` (SEED), `aid_i_moz` (SEED, FARSA) and `runres_ii` (NRM, VCMA). To add a project there, set it up in
   the platform, export the options (`library/export_prg_options.py`, not yet run against a live database),
   rebuild the PRG block (`library/build_prg_block.py`) and rebuild the forms.
4. **One form per project, or one shared form.** A form can now feed any number of indicators and projects. To
   share one, give **every** project's form link a routing rule (project page, Forms): question `evt/evt_project`,
   answer = that project's code. The pipeline then stores only each project's submissions. Routing does **not**
   restrict the FormBuilder: anyone with access to the form there sees all its submissions, so share a form only
   where that is acceptable; otherwise upload a copy per project.
5. **Check the lists** supplied by the builder (below).

## Upload to the FormBuilder

1. Sign in to the FormBuilder with the Data Manager account that should own the form.
2. **New → Upload an XLSForm**, choose the file, then **Deploy**.
3. Preview it and enter one test record, including two participants or two practice rows. Delete the test record.
4. In the platform, link the form to its project (project page, Forms), then assign data collectors.

## Lists supplied by the builder (please confirm)

| List | Content | Source |
|---|---|---|
| Organising partner | IITA, IIAM, CAPAD, Other (write the name) | the scaling-event (SEV) data; **not** a full partner register |
| Practices (31) | coffee, beans and maize practices, plus "other" codes with a name box | the AOS study form; probably needs the practices your trainings promote |
| Crops | cassava, maize, cowpea, soybean, yam, banana / plantain, cocoa, coffee, beans, other | proposed |
| Area unit | acre, hectare | Uganda study form |
| Who decided | husband, wife, both, son / daughter, other | Uganda study form |
| Country | Africa's countries with the platform's spelling, plus Other | platform |

## Where the forms differ from the paper

| Item | In the form |
|---|---|
| Project (A2) | Registration: picked from the platform's project codes. No KPI or programme question. Follow-up: picked in the KPI, programme and project questions (not on paper). |
| "Form completed by" and date | Stored in `adm_enum_id` (typed name, required) and `adm_date`. |
| Total attendance (C1) | Required. |
| Region and district (both parts) | Typed text: the vocabulary's lists are placeholders. Spelling will vary; agree it in training. |
| Town and venue (B4, B5) | Hidden for a virtual training. |
| Interview mode (Part 2 A1) | In person, Phone, Online, At a workshop or meeting. There is no "Other". The modes that skip consent are removed. |
| Refused interview | Location, respondent and practices are skipped; submit it so the refusal is kept. |
| Season (C3) | Typed as `2026 A`, or `2026` where there is one season. |
| Interviewer name, interview date, event ID (Part 2) | Not in the form, as the paper marks them "paper only". |
| Signature (Part 1 D) | Not in the form, as on paper. |

Gaps inherited from the paper, worth closing before collection:

* **No interview date in Part 2.** Records are dated by when they are typed in, so late data entry puts them in the
  wrong quarter. Adding `adm_date` would fix this.
* **No country in Part 2.** Its results cannot be filtered by country on the dashboards or map.
* **No GPS in either form.** These records will not appear as points on the map.
* Part 2 does not store the training event ID; it links to Part 1 only through the participant ID.

## Indicator settings in the platform

Use **Mapping rules** on the project's indicator (project page, Indicators). The project and programme come from
the indicator, not from the form. How it works: `kobo_pipeline/README.md`.

### Part 1: people trained (PR6)

| Step | Value |
|---|---|
| What counts | each entry of `evt/evt_participants` |
| Conditions | none; for a shared form use routing (above) |
| Measure | M&E to decide: **Count** = attendances (someone at two trainings counts twice); **Distinct count** = people |
| Identity (distinct count) | `rsp_program_id`, compared as *ID or phone number* (the form asks for the phone number when there is no ID) |
| Date and place | date `evt/evt_start`; country `evt/evt_loc/evt_country`; admin 1 `evt/evt_loc/evt_adm1` |
| Disaggregations | `sex`, `age_band` (values `1=15-24` ... `6=65+`), and `sex × age_band` |

The distinct-people version, as saved (`mapping`):

```json
{
  "schemaVersion": 2,
  "unit": {"level": "repeat", "path": "evt/evt_participants"},
  "measure": {"type": "distinct_count", "scope": "year", "onMissing": "exclude",
              "identity": [{"fields": [{"field": "evt/evt_participants/rsp_program_id", "clean": "id_or_phone"}]}]},
  "period": {"date": "evt/evt_start", "grain": "quarter"},
  "geography": {"country": "evt/evt_loc/evt_country", "admin1": "evt/evt_loc/evt_adm1"},
  "dimensions": [
    {"name": "sex", "field": "evt/evt_participants/rsp_sex", "type": "person", "missing": "unknown"},
    {"name": "age_band", "field": "evt/evt_participants/rsp_age_band", "type": "person", "missing": "unknown",
     "values": {"1": "15-24", "2": "25-34", "3": "35-44", "4": "45-54", "5": "55-64", "6": "65+"}}
  ],
  "combinations": [["sex"], ["age_band"], ["sex", "age_band"]]
}
```

* With a distinct count per year, a person is counted in the quarter and place they first appear: later quarters
  show newly counted people. Projects are counted separately, so someone in two projects counts twice overall.
* The share of women (paper "6a") is the `female` row divided by the total.
* Participants are counted only when the list consent is Yes (otherwise the form has no participant entries).
* **PR7 (external scientists)** cannot be mapped yet: the form does not ask a participant's organisation type or
  whether they are a scientist.
* **PR14 (scaling partners)** needs M&E's definition first; the form records only the organising partner.

### Part 2 (after the KPI decision)

"Share of practice rows applied": unit `frm/frm_practice`; Percentage of `frm/frm_practice/prc_applied`;
condition `adm/adm_consent` is `yes`, and, because this form still asks the KPI, `prg/prg_kpi` is the chosen KPI;
date `_submission_time`; disaggregation `sex` from `rsp/rsp_sex`. This is a share of practice-by-season rows,
**not** a share of farmers, and it does not identify sustained users.
