# Mott Haven exports

Open the [street exposure map](mott_haven_street_exposure.png) for an overview of pedestrian radiant heat and modeled air pollution. For GIS analysis, download the GeoTIFF and GeoJSON files below. The [study methods](../docs/Native_Pilot.md) describe the public sources, scenario assumptions and site checks.

[First 20 planting priorities, scenario comparisons and verification](first20/README.md)

[Bronx crown-width comparison, canopy footprints and exclusions](bronx_crowns/README.md) · [Fixed-plan shade sensitivity and sidewalk map](bronx_crowns/fixed_plans/README.md)

## Street heat and air pollution

| File | Coverage and units |
| --- | --- |
| [Street exposure map (PNG)](mott_haven_street_exposure.png) | Existing sidewalk heat, modeled cooling under native planting, annual NO₂ and annual PM₂.₅ |
| [Sidewalk heat and cooling (GeoTIFF)](mott_haven_sidewalk_heat.tif) | 1 m pixels, EPSG:32618. Band 1 is baseline mean radiant temperature in °C. Band 2 is the reduction in °C with the native plan. Four afternoon hours on 24 June 2025 |
| [Site exposure (CSV)](mott_haven_site_exposure.csv) | All 97 proposed planting sites. Heat is averaged over mapped sidewalks within 10 m. Air values come from the nearest modeled road segment, with distance and sampling passes |
| [Site heat only (CSV)](mott_haven_site_heat.csv) | Addressed planting points with mapped sidewalk within 10 m. Includes area sampled, baseline mean radiant temperature and modeled reduction |
| [Road-segment nitrogen dioxide (GeoJSON)](mott_haven_no2_road_segments.geojson) | NYS DEC annual modeled NO₂ in ppb. Includes segment ID and mobile-monitoring passes |
| [Road-segment fine particulate matter (GeoJSON)](mott_haven_pm25_road_segments.geojson) | NYS DEC annual modeled PM₂.₅ in µg/m³. Includes segment ID and mobile-monitoring passes |
| [Neighborhood air grid (GeoJSON)](mott_haven_air_cells.geojson) | NYC Health annual NO₂ and PM₂.₅ for December 2023–December 2024. The 12 intersecting cells retain their original 300 m resolution |

Each road layer covers 147 segments clipped to the study boundary. Concentrations apply to the original modeled segments over July 2022–June 2023. The GeoJSON layers use longitude and latitude. Site-table coordinates use EPSG:32618. [NYS DEC Bronx air monitoring](https://storymaps.arcgis.com/stories/70a8f9595a8c4f669bce0afd46b19380) · [NYC Health air grids](https://data.cityofnewyork.us/d/q68s-8qxv)

## Planting, shade and thermal scenarios

| File | Contents |
| --- | --- |
| [Planting locations (GeoJSON)](native_pilot_sites.geojson) · [Full site decisions (CSV)](../data/processed/optimiser/plan_native_matched_K30.csv) | Proposed native planting and deferred sites, species, soil treatment and site-check flags |
| [Species screening (CSV)](native_species_screen.csv) · [Native-status evidence (CSV)](../data/species/nyc_native_pilot_evidence.csv) | Screening of the pilot palette and cited evidence for eligible taxa |
| [Sidewalk shade comparison (PNG)](native_pilot_shade.png) | Shade map and hourly comparison for three hot afternoons |
| [Hourly shade (CSV)](native_hourly_shade.csv) · [Shade by sidewalk (GeoJSON)](native_sidewalk_shade.geojson) | Additional shaded area under the balanced and native plans at two assumed crown sizes |
| [Paired thermal results (CSV)](native_pilot_heat.csv) | Existing, balanced and native modeled radiant temperature across the core sidewalks on 24 June 2025 |
| [Hourly pedestrian heat archive](../data/processed/solweig/native_comparison/README.md) | 42 hourly 1 m GeoTIFFs, scenario masks, summary rasters, previews, model settings and file checksums. Includes the existing-canopy, balanced and native scenarios. |

The [project overview](../README.md) also covers the original balanced-plan maps, optimization outputs and condition-model results.

## LiDAR surfaces

The [gridding script](../scripts/download_lidar.py) produced these 1 m GeoTIFFs in WGS 84 / UTM zone 18N (EPSG:32618) from the public [USGS NY_NewYorkCity point cloud](https://s3-us-west-2.amazonaws.com/usgs-lidar-public/NY_NewYorkCity/ept.json). The study treats the acquisition date as unresolved. See the [source review](../docs/Native_Pilot.md).

| Download | Meaning |
| --- | --- |
| [Surface elevation](../data/raw/lidar/dsm_1m.tif) · [Terrain elevation](../data/raw/lidar/dtm_1m.tif) | Maximum retained return and minimum class-2 ground return respectively, in metres. The script fills missing cells from the nearest valid cell. These are the surfaces used by the first-20 shade analysis. |
| [Return density](../data/raw/lidar/density_1m.tif) | Count of retained points per 1 m² cell before gap filling. |
| [Class-based building mask](../data/raw/lidar/class_only/bldg_1m.tif) · [Class-based height](../data/raw/lidar/class_only/chm_1m.tif) · [Gridding summary](../data/raw/lidar/class_only/_lidar_summary.json) | Intermediate diagnostics. The local point cloud contains zero class-6 building returns, so this building mask is empty. The height layer includes elevated structures as well as vegetation. The first-20 study uses NYC footprints to identify buildings. |
| [Footprint-based building mask](../data/raw/lidar/bldg_1m.tif) · [Refined canopy mask](../data/raw/lidar/canopy_mask_1m.tif) · [Refined canopy height in metres](../data/raw/lidar/chm_1m.tif) · [Refinement summary](../data/raw/lidar/_lidar_summary.json) | Thermal-scenario inputs. The refinement uses NYC building footprints with a 1 m buffer, structure height and leaf-on imagery to identify candidate tree canopy. |

The [four-band aerial mosaic](../data/raw/naip/naip_2023_context.tif.parts) and the [1 m NAIP vegetation index](../data/raw/lidar/ndvi_naip_1m.tif.parts) are archived as numbered pieces. After cloning, run `python scripts/restore_pilot_rasters.py` from the repository root with Python 3.11 or newer. It reconstructs both original GeoTIFFs in place and verifies their SHA-256 checksums. The 0.6 m mosaic combines imagery from 19 July 2022 and 20 August 2023. [Mosaic script](../scripts/download_naip.py) · [Canopy refinement](../scripts/refine_lidar.py)
