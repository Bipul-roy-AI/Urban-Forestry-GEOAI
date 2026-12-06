# Mott Haven 3D planting planner

[Open the live planner](https://bipul-roy-ai.github.io/urban-forestry/) · [Software, data and research references](https://bipul-roy-ai.github.io/urban-forestry/credits.html)

Compare the existing landscape with the published shade-first and heat-first designs. Each design places 20 trees with five expanded pits. Select an inventory site to inspect the proposed species, dimensions, crown evidence and unresolved checks. The camera supports pan, zoom, rotation and an overhead view.

**Custom layout** lets you place, resize and remove illustrative trees at 77 provisionally screened inventory points. Select a point on the map or by address, enter a height and crown diameter in metres, then choose **Place tree**. **Export GeoJSON** saves the geometry, site ID, dimensions and provisional status. Export before closing or reloading the tab. A custom layout has no simulated shade or heat result. The site screen evaluates individual spaces. Combinations in a custom layout have no plan-level feasibility, spacing, species-diversity or cost assessment.

## How to read the map

| Visible feature | Data and interpretation |
| --- | --- |
| Buildings | 487 footprint parts intersect the core plus a 100 m context buffer. For 467 parts, height is the median of the archived 1 m LiDAR surface minus terrain inside the footprint, with a 1 m inset where possible. At least five valid cells and a median of at least 2 m are required. The other 20 appear as flat footprints. The scene uses a level ground plane and simplified flat roofs. Footprints and LiDAR represent different dates. |
| Existing canopy | 663 contiguous patches from the project's refined canopy-height raster. Map patches comprise cells over 2 m, with a minimum area of 9 m². Each has a generalized top at its median cell height and a display base at 62% of that height. These are canopy patches, which may contain several trees. The USGS LiDAR acquisition year remains unresolved in the pilot metadata. |
| Proposed trees | Symbols use each plan's fixed height and the selected crown-width assumption. Three tiers approximate the published crown profile above 45% of tree height. Trunk thickness is illustrative. The capped Bronx median changes widths only where the study supports a substitution. These dimensions have no assigned planting age. |
| Sidewalk shade | Colour summarizes modeled additional shaded area **within the entire sidewalk polygon**. It averages four hours, 13:00 to 16:00 EDT on 23 June 2024. The filled polygon locates the result and does not delineate an hourly shadow. The published totals under capped median crowns are 452.5 m² for shade-first and 263.5 m² for heat-first. |
| Baseline radiant heat | Published 1 m sidewalk mean radiant temperature from four modeled hours ending 14:00–17:00 EDT on 24 June 2025. All plans reference the same historical baseline. The display has no 20-tree post-planting thermal simulation. |
| Annual air pollution | NYS DEC modeled nitrogen dioxide in ppb and fine particulate matter in µg/m³ on road segments from July 2022 through June 2023. Click a road to inspect its value and number of passes. These historical concentrations are independent of the selected plan. |
| Aerial image | USDA NAIP 2022–23 RGB mosaic, reprojected to Web Mercator and downsampled for display. Tree symbols and footprints may differ from objects visible in this later image. |

[Study methods and LiDAR dating](../../docs/Native_Pilot.md) · [First-20 study](../../outputs/first20/README.md) · [Crown-width sensitivity and sidewalk results](../../outputs/bronx_crowns/fixed_plans/README.md) · [NYC footprints](https://data.cityofnewyork.us/d/5zhs-2jue) · [NYC sidewalks](https://data.cityofnewyork.us/d/52n9-sdep) · [DEC Bronx study](https://storymaps.arcgis.com/stories/70a8f9595a8c4f669bce0afd46b19380)

## Reproduce the scene

Run `python scripts/export_planner_3d.py` from the study checkout using GeoPandas, Shapely 2.1+, Rasterio, pyproj, NumPy and Pillow. The exporter checks the NAIP archive hash, site IDs, planting and soil counts, and that sidewalk polygon results sum to the published shade totals. Serve `interface/3d/` over HTTP with `python -m http.server --directory interface/3d`. The app serves its own scene data, aerial image, fonts and [MapLibre GL JS 5.12.0](https://www.npmjs.com/package/maplibre-gl/v/5.12.0) distribution. It needs no basemap key. Its WebGL map and controls display archived results. The scenario and site controls also expose tabular results when WebGL is unavailable.

## Attribution

MapLibre contributors supplied the browser renderer. The release includes earlier work by Mapbox, Evan Wallace and Mike Bostock. The accompanying component notices identify the code distributed with the renderer. Adobe supplied Source Sans Pro. [MapLibre 5.12.0 source](https://github.com/maplibre/maplibre-gl-js/tree/370565ba1eef0f270347585f9d8f964e002de73f) · [Renderer license](vendor/LICENSE.txt) · [Component notices](vendor/THIRD-PARTY-NOTICES.txt) · [Font notice](fonts/LICENSE-source-sans-pro.txt)

The Mott Haven study designed the site-selection rules and scenario comparison. Its thermal baseline used UMEP Developers’ SOLWEIG port 0.1.0b103. The geometric shade calculation used pvlib solar positions. [SOLWEIG model paper](https://doi.org/10.1007/s00484-008-0162-7) · [UMEP platform paper](https://doi.org/10.1016/j.envsoft.2017.09.020) · [pvlib paper](https://doi.org/10.21105/joss.05994)
