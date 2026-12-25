# KPIs

**Admin → M&E Framework → KPIs** lists the institutional indicators (the production framework starts with 20, PR1 to
PR20) with each KPI's latest institution-level value and status.

## What a KPI holds

| Field | Meaning |
|---|---|
| **Code, name, details** | identity, for example `PR1` |
| **Unit** | what the value measures |
| **Aggregation method** | how many values become one: count, distinct count, sum, average, weighted average, percentage, ratio or latest |
| **Source** | the organisation unit that supplies the data (a service unit under Amilen) |
| **Donor relevant** | shown to donor-restricted roles |
| **Sensitive** | its breakdowns and individual data need the sensitive-data permission |
| **Disaggregation defaults** | the default breakdowns (for example sex), admin-area mapping and filters, which indicators may inherit |

## Targets and baselines

Targets are set per **year** and, where relevant, per program, project and area. Institution-level annual targets have
no program or project. A target is what the [status rule](../../dashboards/kpi-status.md) compares against; a baseline
is the starting value.

## Detail page

Open a KPI to see its latest value, the programs and projects reporting it, and a **Compare** action that opens the
[comparison](../../dashboards/compare.md).

!!! warning "Changing a KPI's method"
    A different aggregation method changes how every project's values are computed at the next pipeline run. Existing
    verified outcomes are not recomputed.
