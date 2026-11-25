# From Kobo to the dashboards (pipeline)

Every night the platform turns KoboToolbox submissions into KPI results. This page explains what happens, so data
managers know what to expect and what to check.

## The steps

```mermaid
flowchart LR
    A[dump<br/>copy submissions<br/>into the database] --> B[geom<br/>one row per submission:<br/>KPI, place, point]
    B --> C[extract<br/>compute KPI values<br/>per period, area, disaggregate]
    C --> D[outcomes<br/>status: new]
    D --> E[review<br/>verified or flagged]
```

| Step | What it does |
|---|---|
| **dump** | For each project with form-based indicators, downloads every submission of each form and stores it as one **data log**. A project's forms are downloaded first and saved together, so you get a complete load or none. |
| **geom** | Explodes the newest load of each form into one **submission** row each: the KPI it reports, the admin areas and a map point. These rows feed the GIS map and the platform's filters. |
| **extract** | For each indicator, reads its block from the latest load, computes the values by **period × area × disaggregate**, adds progress and variance from the targets, and writes them as **new** outcomes. |

Reruns are safe: earlier *unreviewed* pipeline results of an indicator are replaced, while **verified or manually
entered** values are never overwritten.

## When it runs

A scheduler runs the whole pipeline **every night at 02:00 UTC**. You can also run it from the server
([Monitoring](../it-admin/monitoring.md)).

## What a submission needs to be counted

- Answers its **KPI question** (the library's KPI block, field name ending `_kpi`), so it is counted for one KPI.
- Carries the **core fields** the indicator's mapping uses (value question, disaggregations, admin areas, filters).
- Belongs to an indicator mapped to that form and block ([ProjectKPIs](../dashboard-admin/framework/project-kpis.md)).
- Has a **date**: by default the submission time (Kobo cannot back-date it); a form may name its own date question.

## Aggregation

Counts rows, distinct counts, sums, averages (optionally weighted), percentages (share of positive answers),
ratios, or the latest value. Trends use the same rules as the dashboards.

## Checking results

1. **Admin → Data → Data logs:** is the form's load recent? Is the submission count what Kobo shows?
2. **Admin → Data → Outcomes:** new results appear as *new*. Open one to see the contributing submissions.
3. **Verify or flag** ([Reviewing outcomes](../dashboard-admin/framework/outcomes.md)).

## Demonstration data

A deployment can generate **synthetic** submissions and outcomes to try the dashboards before real data exists. They
are replaced when real forms are connected to the indicators.

## The SSV warehouse

The vocabulary also has a SQL **warehouse** for cross-project analysis (canonical views, quality checks, KPI queries).
That is described in the [SSV data team track](ssv/data-team.md).
