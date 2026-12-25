# Amilen Data Collection and M&E Platform

This site is the user and operations guide for the platform. It is organised by **what you do**, not by how the
software is built: find your role below and start there.

<div class="grid cards" markdown>

-   **Dashboard guides**

    ---

    You look at results: institutional, program and project KPIs, the map, the data behind them.

    [:octicons-arrow-right-24: Dashboard guides](dashboards/index.md)

-   **Dashboard administration**

    ---

    You maintain the M&E framework (KPIs, programs, projects, forms) or manage people, roles and organisations.

    [:octicons-arrow-right-24: Administration](dashboard-admin/index.md)

-   **Data collection**

    ---

    You collect data, build forms, or run the pipeline that turns submissions into KPI results.

    [:octicons-arrow-right-24: Data collection](data-collection/index.md)

-   **IT administration**

    ---

    You run the platform: architecture, deployment, monitoring, restarts, backups, single sign-on.

    [:octicons-arrow-right-24: IT administration](it-admin/index.md)

</div>

## How the platform fits together

```mermaid
flowchart LR
    A[Enumerators fill in forms<br/>Enketo or KoboCollect] --> B[KoboToolbox<br/>forms and submissions]
    F[Form designers<br/>build forms with the SSV library] --> B
    B -->|nightly pipeline| C[M&E framework database<br/>outcomes: new, verified, flagged]
    D[M&E staff: KPIs, programs,<br/>projects, targets] --> C
    C --> E[Dashboards, map, data views]
    G[Keycloak sign-in] -.-> A
    G -.-> E
    G -.-> B
```

1. **The framework** (KPIs, programs, projects, targets) is defined in the platform by administrators.
2. **Forms** are built in KoboToolbox's FormBuilder from the Standardized Survey Vocabulary and linked to projects.
3. **Enumerators** are assigned to a form and receive a personal link; their submissions land in KoboToolbox.
4. **The pipeline** reads the submissions every night, computes KPI values and writes them as *new* outcomes.
5. **Reviewers** verify or flag the outcomes; verified results are what the dashboards show to restricted roles.
6. **Everyone signs in once** through Keycloak, and signing out of any app signs out of all of them.

## Which guide is mine?

| I am a… | Start with |
|---|---|
| Senior manager, program leader, donor or partner viewing results | [Dashboard guides](dashboards/index.md) |
| M&E officer who maintains KPIs, programs, projects and targets | [M&E framework](dashboard-admin/framework/index.md) |
| Administrator who invites users and sets their access | [Identity and access](dashboard-admin/iam/index.md) |
| Enumerator collecting data | [Enumerators](data-collection/enumerators.md) |
| Form designer | [Form designers](data-collection/form-designers.md) and the [SSV](data-collection/ssv/index.md) |
| Data manager or warehouse analyst | [Pipeline](data-collection/pipeline.md) and the [SSV data team track](data-collection/ssv/data-team.md) |
| IT administrator | [IT administration](it-admin/index.md) |
