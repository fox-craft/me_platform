# Indicators from forms (ProjectKPIs)

A **ProjectKPI** says: *this project reports this KPI, and its values come from this part of this form.* The nightly
pipeline reads exactly this mapping.

## What you configure

| Setting | Meaning |
|---|---|
| **KPI** and **program** | what is reported and under which program |
| **Form (asset)** | one of the project's linked forms |
| **Block** | the survey section (group or repeat group) holding this KPI's questions; one block per indicator |
| **Value question** | the answer to aggregate; empty for count-based KPIs |
| **Disaggregations** | questions to break results down by, for example `sex → rsp_sex` |
| **Admin areas** | questions that give country, region and sub-national area |
| **Filters** | rows to keep, for example consent = yes |
| **Aggregation method** | optional override of the KPI's own |
| **Inherit KPI defaults** | on by default: the indicator uses the KPI's disaggregation, admin and filter settings; switch off to define its own |

The form dialog lists the form's own groups, questions and choices, so you pick them instead of typing them.

## Rules the pipeline follows

- The **KPI of a submission** is the answer to the survey's KPI question (see the
  [KPI, program and project block](../../data-collection/form-designers.md#the-kpi-program-and-project-block)).
- The **period** defaults to the submission time; a form can name a date question instead.
- Results are produced per **period × area × disaggregate** and start as *new* outcomes.

More: [From Kobo to the dashboards](../../data-collection/pipeline.md).
