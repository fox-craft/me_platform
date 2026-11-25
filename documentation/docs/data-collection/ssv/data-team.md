# Data team's track

For the warehouse team, KPI owners, analysts and vocabulary maintainers.

## Maintaining the SSV

| Document | PDF | HTML |
|---|---|---|
| Maintaining the SSV, with Exercises F and G (extend a block, add a block) | [PDF](../../assets/ssv/3-Data-team/01_Maintaining_the_SSV_and_Exercises_F-G.pdf) | [HTML](../../assets/ssv/3-Data-team/html/01_Maintaining_the_SSV_and_Exercises_F-G.html) |
| Answer keys F and G | [PDF](../../assets/ssv/3-Data-team/02_Answer_Keys_F-G.pdf) | [HTML](../../assets/ssv/3-Data-team/html/02_Answer_Keys_F-G.html) |

Exercise datasets and tutor notes are in the SSV package (`3-Data-team/exercise-datasets`); the
[styled training pages](../../assets/ssv/1-Form-designers/offline-html/maintaining.html) carry the same exercises.

## The pipeline explainers

Seven explainers walk a record from form to KPI:

| # | Explainer | PDF | HTML |
|---|---|---|---|
| 1 | Forms and deployment | [PDF](../../assets/ssv/3-Data-team/03_Pipeline_Explainer_1_Forms_and_Deployment.pdf) | [HTML](../../assets/ssv/3-Data-team/html/03_Pipeline_Explainer_1_Forms_and_Deployment.html) |
| 2 | Extraction and reconciliation | [PDF](../../assets/ssv/3-Data-team/04_Pipeline_Explainer_2_Extraction_and_Reconciliation.pdf) | [HTML](../../assets/ssv/3-Data-team/html/04_Pipeline_Explainer_2_Extraction_and_Reconciliation.html) |
| 3 | The spine | [PDF](../../assets/ssv/3-Data-team/05_Pipeline_Explainer_3_The_Spine.pdf) | [HTML](../../assets/ssv/3-Data-team/html/05_Pipeline_Explainer_3_The_Spine.html) |
| 4 | Canonical views | [PDF](../../assets/ssv/3-Data-team/06_Pipeline_Explainer_4_Canonical_Views.pdf) | [HTML](../../assets/ssv/3-Data-team/html/06_Pipeline_Explainer_4_Canonical_Views.html) |
| 5 | Quality checks and remediation | [PDF](../../assets/ssv/3-Data-team/07_Pipeline_Explainer_5_Quality_Checks_and_Remediation.pdf) | [HTML](../../assets/ssv/3-Data-team/html/07_Pipeline_Explainer_5_Quality_Checks_and_Remediation.html) |
| 6 | KPI queries | [PDF](../../assets/ssv/3-Data-team/08_Pipeline_Explainer_6_KPI_Queries.pdf) | [HTML](../../assets/ssv/3-Data-team/html/08_Pipeline_Explainer_6_KPI_Queries.html) |
| 7 | Testing and demonstration data | [PDF](../../assets/ssv/3-Data-team/09_Pipeline_Explainer_7_Testing_and_Demonstration_Data.pdf) | [HTML](../../assets/ssv/3-Data-team/html/09_Pipeline_Explainer_7_Testing_and_Demonstration_Data.html) |

## Warehouse reference and design

| Document | PDF | HTML |
|---|---|---|
| Warehouse schema reference | [PDF](../../assets/ssv/3-Data-team/10_Warehouse_Schema_Reference.pdf) | [HTML](../../assets/ssv/3-Data-team/html/10_Warehouse_Schema_Reference.html) |
| Pipeline design notes | [PDF](../../assets/ssv/3-Data-team/11_Pipeline_Design_Notes.pdf) | [HTML](../../assets/ssv/3-Data-team/html/11_Pipeline_Design_Notes.html) |

The warehouse source (schema, crosswalk, views, sync, runbook) is in the repository under
`kobo_upload_lib/warehouse/`; its `INSTALL.md`, `README.md` and `RUNBOOK.md` are the commands to run it.

## How the two pipelines relate

| | Feeds | What it does |
|---|---|---|
| **Platform pipeline** | the dashboards | [dumps submissions, computes KPI outcomes](../pipeline.md) per project indicator |
| **SSV warehouse** | analysts, cross-project KPI queries | copies submissions unchanged, applies the crosswalk, checks quality, computes canonical views |

Both start from the same KoboToolbox submissions.
