# M&E framework

The framework is the structure results hang from:

```text
Program ──┬── linked KPIs
          └── Projects ──┬── Activities
                         ├── Indicators (ProjectKPI: a KPI read from a block of a form)
                         └── Forms ── data collectors
KPI ── targets and baselines (per year, program, project, area)
```

| Page | Purpose |
|---|---|
| [KPIs](kpis.md) | the institutional indicators, their units, aggregation and targets |
| [Programs](programs.md) | the programs and which KPIs they report |
| [Projects and activities](projects.md) | projects, partners, budgets, countries and activities |
| [Forms and data collectors](forms.md) | link FormBuilder forms to a project and assign enumerators |
| [Indicators from forms](project-kpis.md) | tell the pipeline which part of a form feeds which KPI |
| [Reviewing outcomes and data logs](outcomes.md) | approve, flag or reject computed results |

All of these are under **Admin → M&E Framework** and **Admin → Data**. Lists show each row with a **View dashboard**
action next to edit and delete, and every row opens a detail page.
