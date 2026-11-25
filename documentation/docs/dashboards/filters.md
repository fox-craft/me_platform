# Filters

The filter bar at the top right of each dashboard narrows what you see. It shows your active filters as removable
chips (two per filter, then "+N more") and a **Filters** button that opens the filter drawer.

## What you can filter by

| Filter | Notes |
|---|---|
| **Period** | presets such as years, plus quarter and month |
| **Program / Project** | the page's own program or project takes the place of the ones you picked |
| **KPI** | one or several |
| **Location** | a cascade: **region** of Africa → **country** → **sub-national area**. Countries show their flag |
| **Disaggregates** | such as sex or age group. Values of one disaggregate are alternatives; different ones combine |

Every filter takes several values; values of one field are alternatives ("2024 or 2025"), different fields combine.

## How filters behave

- They **carry over when you drill down** (from institution to program to project), so you keep your context.
- Each KPI's headline is its **latest year with data inside your filter**: filter to 2024 and you see 2024, not a
  later year.
- The same filters drive the [map](gis-map.md) (minus the filters that only apply to outcomes).
- Sub-national areas come from the data and, when the deployment has it, a gazetteer, so a country with no data yet
  may show few options.

!!! tip
    Clear a chip with its ✕, or open the drawer to change several at once.
