# Data collection

How information gets from the field into the KPIs, who does each step, and where to read about it.

```mermaid
flowchart LR
    S[Standardized Survey Vocabulary<br/>library of question blocks] --> FD[Form designer<br/>builds the form in FormBuilder]
    FD --> L[Admin links the form<br/>to a project, assigns enumerators]
    L --> E[Enumerator fills in the form<br/>web form or KoboCollect]
    E --> K[(KoboToolbox submissions)]
    K -->|nightly pipeline| O[Outcomes: new → verified]
    O --> D[Dashboards]
```

## Who does what

| Role | Does | Guide |
|---|---|---|
| **Form designer** | builds a form from the SSV library, tests it, deploys it | [Form designers](form-designers.md), [SSV](ssv/index.md) |
| **M&E administrator** | links the form to a project, assigns enumerators, maps indicators | [Forms and data collectors](../dashboard-admin/framework/forms.md), [Indicators](../dashboard-admin/framework/project-kpis.md) |
| **Enumerator** | collects the data with a personal link | [Enumerators](enumerators.md) |
| **Data manager / pipeline owner** | watches the nightly load, reviews outcomes | [Pipeline](pipeline.md), [Reviewing outcomes](../dashboard-admin/framework/outcomes.md) |
| **Warehouse and vocabulary team** | maintains the SSV, the warehouse and its checks | [SSV data team track](ssv/data-team.md) |
| **Library loader (IT or data team)** | loads the SSV library and forms into KoboToolbox | [Loading the library](loading-the-library.md) |

## Guides in this section

- [Enumerators (filling in forms)](enumerators.md)
- [Form designers (building forms)](form-designers.md)
- [The Standardized Survey Vocabulary](ssv/index.md): overview and three tracks, with the generated PDFs and HTML
- [From Kobo to the dashboards (pipeline)](pipeline.md)
- [Loading the SSV library and forms](loading-the-library.md)
