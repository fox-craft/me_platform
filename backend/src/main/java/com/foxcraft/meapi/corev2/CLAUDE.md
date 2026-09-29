From the description of the M7E platform from the main project directory.
Create a version two of the core M&E framework in the backend which entails the following entities and nested fields
# KPI
- Details
- Code
- Unit
- Aggregation Method
# Program
- name
- summary

# ProgramKPIs
- Program
- Kpi

# Project
- name
- summary

# ProjectKPIs
- Project
- LocalIndicators
- Local Outcomes
- Program
- Kpi
- DataSourceConfig::jsonb
- Asset_uuid 
- Block_uuid -> this is the Syvey section/block key which is a one to one mapping with ProjectKpi. Each project KPi is a section in the survey.
- Value question null for count based methods
- DisaggregatorConfig::jsonb
    -   DisaggregatorMappings
    -   AggregateMethod
    -   AdminMappings
    -   FilterMappings

# KpiOutcome
 - Kpi
- Program
- Project
- Period (year, qaurter, month)
- Admin Level
    - Admin0_en
    - Region
    - Admin1_en
- Disaggregate::jsonb
- Value
- Trend (if baseline and target are available)
    - Progress
    - Variance
- OnTrack
- DatasetId - source data_log id

# KpiTargetBaseline
- Same structure as Outcome without Trend

# DataLog - data warehouse from multiple sources
- Id, -> dataset/data dump id
- ProjectId,
- ProgramId (optional)
- Kobo Asset_uuid
- Data/submissions/log::jsonb
- Geom::geometry(MultiPoint,4326) - the submissions' geopoints, set by the pipeline's extract_geom; GIST index created at startup
- Map: GET /v2/data-logs/tiles/{z}/{x}/{y}.mvt (layer data_logs; optional projectId, programId, assetUid; latestOnly defaults to true)
- Map: GET /v2/data-logs/geojson (FeatureCollection, one Point per submission; same filters plus bbox=west,south,east,north). Both built in PostGIS by DataLogGeoRepository

Apis
1. GET: Outcomes (with filters: KpiOutcome fields). Returns all KpiOutcome fields and minimal responses of Program, Project, kpi i.e. codes, id
2. OTHER Crud apis for Outcomes
3. Dashboard Metrics (with filters: KpiOutcome fields. Returns one aggregated values per Kpi after applying the filter on Outcomes alongside the Kpi code /id
4. CRUD endpoints for all the entities, Kpi, Program, Project, Outcome etc with software delete for verified Outcome.

Data
1. Seed Kpis, Programs, Projects, ProgramKpis, ProjectKpis
2. Seed Outcomes

Kobo Pipeline
1. Fetch Projects
2. For each project, dump submissions from kobo asset to DataLog. Atomic Operation.
3. In a new operation: for each projectKpi extract Outcomes and compute values and trends from the dumped data, store in Dataframe
4. Write all to KpiOutcomes in unverified state.

Notes on ProjectKpi and Kobo data source
Project Survey form is divided into sections or blocks,  with each project kpi having it's section/block
We have prepared a standard data dictionary for Kobo form element keys like block/kpi section key, question keys, choices keys etc.

When configuring a Projects and it's kpis and localised indicators, the UI form will pull asset/survey structure via Kobo rest services allowing user to select a block for an indicator and question for  values and Disaggregator to build the various configs by saving the asset key in the m&e database.
These project and kpi config will be used by the kobo.pipeline to Ingest data and extract outcomes.