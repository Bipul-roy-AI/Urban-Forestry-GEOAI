# Data manifest

Every dataset the project uses or plans to use, with its exact identifier. NYC Open Data IDs open at `https://data.cityofnewyork.us/d/<id>`, and the API is `https://data.cityofnewyork.us/resource/<id>.json`. "In git" means a copy is committed. Otherwise, run the script listed.

Checked 7 Dec 2026; section B extended 10 Dec 2026 from search-result pages only (see `docs/Data_and_Literature_Update_2026-12.md`). Before a long download, re-check that the ID still resolves. NYC Open Data sometimes republishes a dataset under a new ID.

## A. Already used by the pipeline

### City layers (NYC Open Data, no key)

| Dataset | ID | Used by | In git? |
| --- | --- | --- | --- |
| Building footprints | `5zhs-2jue` | `audit_nyc_opendata.py`, `refine_lidar.py`, first-20 | Core extract archived as `.gz` in `outputs/bronx_crowns/fixed_plans/` |
| Planimetric sidewalks | `52n9-sdep` | shade receptors | Same archive |
| Planimetric curbs | `5xvt-8cbk` | site build | No |
| Forestry Planting Spaces | `82zj-84is` | `build_sites.py`, condition model | No |
| Forestry Tree Points | `hn5i-inap` (repo). Data.gov links a Forestry Tree Points page with ID `k5ta-2trh`: **check which is current** | sites, condition model | No |
| Forestry Work Orders | `bdjm-n7q4` | condition model; WP2 planting dates | No |
| Forestry Inspections | `4pt5-3vv4` | WP2 histories | No |
| Forestry Risk Assessments | `259a-b6s7` | WP2 (join by tree ID; no geometry) | No |
| Forestry Service Requests | `mu46-p9is` | audit | No |
| 2015 Street Tree Census | `uvpi-gqnh` | species performance, Bronx crowns | No |
| 2005 Street Tree Census | `29bw-z7pj` | WP3 growth (counted, not yet saved) | No |
| 2015 census block-face | `ju3b-rwpy` | audit | No |
| PLUTO | `64uk-42ks` | sites, condition model | No |
| Bus stop shelters | `t4f2-8md7` | WP1 exposure weight | No |
| Hydrants | `5bgh-vtsn` | clearances | No |
| DEP green infrastructure | `df32-vzax` | conflicts | No |
| Heat Vulnerability Index | `4mhf-duep` | prioritising | `data/raw/hvi_rankings.csv` |
| NYCCAS air quality | `c3uy-2p5r`; grid file `q68s-8qxv` | air exposure | `data/raw/nyccas_air_quality_mott_haven.csv` |
| 311 requests | `erm2-nwe9` | audit counts | No |
| Land cover 2017, 6-inch | `he6d-2qns`; cloud copy `https://data.source.coop/betanyc/nyc-land-cover-2017/land-cover-2017/nyc-land-cover-2017.tif` | Bronx crowns; WP1 canopy check | No |

### Elevation, imagery, weather

| Dataset | Source | Used by | In git? |
| --- | --- | --- | --- |
| LiDAR now in use, **flown Mar–Apr 2014** (USGS CMGP Post-Sandy NYC) | USGS EPT `NY_NewYorkCity` on public AWS; metadata [NOAA InPort 49891](https://www.fisheries.noaa.gov/inport/item/49891) | `download_lidar.py`, `refine_lidar.py` | 1 m rasters in `data/raw/lidar/` (whitelisted) |
| NAIP 2022–23 | Planetary Computer `naip` | canopy mask, NDVI | Split `.parts`; run `restore_pilot_rasters.py` |
| Sentinel-2 L2A | Planetary Computer `sentinel-2-l2a` | composites, condition model | No |
| Landsat C2 L2 (LST) | Planetary Computer `landsat-c2-l2` | LST composites | No |
| ECOSTRESS LST v002 | NASA CMR `ECO_L2T_LSTE` (Earthdata login) | LST | No |
| Weather | ERA5 via Open-Meteo, 2019–2025 | SOLWEIG and hot-day selection | `data/raw/weather/era5_openmeteo_mott_haven_2019_2025.json` |
| Soils | USDA SSURGO Soil Data Access | sites | `data/raw/ssurgo_*` |
| Tree allometry | USFS Urban Tree Database, RDS-2016-0005 | crowns | Derived tables in `outputs/first20/` |
| Species traits | USDA PLANTS API; NYC Parks species list | species KB | `data/species/` |

## B. New data needed for WP1–WP3

| Dataset | Why | Where (verified 7 Dec 2026) | Notes and traps |
| --- | --- | --- | --- |
| **NYC 2017 Topobathymetric LiDAR**, classified point cloud | WP1: replace the 2014 surfaces | NYC Open Data landing `7sc8-jtbz`; NOAA [InPort 64728](https://www.fisheries.noaa.gov/inport/item/64728) (point cloud) and [64732](https://www.fisheries.noaa.gov/inport/item/64732) (bare-earth DEM). The DEM bulk folder is `https://noaa-nos-coastal-lidar-pds.s3.us-east-1.amazonaws.com/dem/NYC_topobathy_BE_DEM_2017_9307/`. The NYS tile index layer "NYC - Topobathymetric 2017" is at `elevation.its.ny.gov` | Flown **3–17 May 2017, about 50% leaf-off**, so crowns may be thin or under-represented. Tiles are 2,500 × 2,500 ft. **Read the CRS and units from each LAZ header**: likely NY State Plane in feet, while the project grid is EPSG:32618 in metres. NOAA's copy has orthometric heights that can differ from the original. The whole city is about 180 GB, so download only tiles that intersect the Area A context box |
| **NYS "NYC 2021" LiDAR collection** | Possible newer surface; not used in WP1 (see protocol) | Named in the NYS elevation index services at `elevation.its.ny.gov` (Historic and Latest collections). Details not found. Added 10 Dec 2026 | **Acquisition date, leaf condition, point density, download path unknown.** Query the index layer and read its metadata before proposing it in a protocol addendum |
| **TNC/UVM NYC Land Cover 2021, canopy change 2017–2021, tree points and crowns** | WP1 data check 5 (report only); WP3 | Zenodo DOI 10.5281/zenodo.14053441, published 16 Dec 2024; 1.7 GB + 1.2 GB + 2.0 GB; EPSG:2263; CC BY-NC-SA 4.0. Added 10 Dec 2026 | Non-commercial licence. Captures only crowns above about 2.44 m and the top trees where crowns overlap. Not a census |
| Hyperlocal Temperature Monitoring | WP4 plausibility check only | NYC Open Data `qdq3-9eqn`: hourly air temperature, about 475 sites, summers 2018–2019. Added 10 Dec 2026 | Air temperature, not Tmrt. Years do not match the LiDAR |
| NYC Stormwater Flood Maps | WP7 rainfall scenarios | NYC Open Data collection (moderate 2.13 in/hr, extreme 3.66 in/hr with 2080 sea-level rise, limited 1.77 in/hr); feature services on `services2.arcgis.com`. Added 10 Dec 2026 | Verify layer IDs and whether any polygons fall in the core |
| Newer USGS 3DEP collection over the Bronx | WP1, if newer than 2017 | Check the USGS 3DEP / EPT catalogue for an NYC collection after 2017 | The 2022 USACE topobathy NY extent sits at -73.44° to -71.91° longitude, which is east of the Bronx (about -73.93°), so it does not cover the study area |
| 1995 Street Tree Census | WP3: growth from repeat censuses | NYC Open Data, search "1995 Street Tree Census" | Species codes and DBH classes differ between 1995, 2005 and 2015. Build a crosswalk |
| **2025 Street Tree Census** (Trees Count 2025) | WP2 external test; WP3 growth | NYC Parks; not released as of 7 Dec 2026 | Street trees are measured with **vehicle-mounted LiDAR and machine learning**, not volunteers, so measurement error differs from 2015. Do not train on it until the WP2 and WP3 models are frozen |
| NOAA Atlas 14 rainfall frequency | WP7 | NOAA HDSC PFDS | |
| US National Transportation Noise Map | WP6 | USDOT BTS | Exposure only |

## C. Date ranges to keep in mind (rule 5)

| Layer | Represents |
| --- | --- |
| 2014 LiDAR (current) | Mar–Apr 2014, leaf-off |
| 2017 LiDAR | May 2017, about half leaf-off |
| Land cover tree class | 2017 |
| NAIP | 2022–23 leaf-on |
| City sidewalks, footprints, planting spaces | Snapshot at download date (2024–2026) |
| Sentinel-2 NDVI composite | Summers 2019–2026: **after** many recorded tree outcomes |
| Condition labels | Record creation dates up to 2026 |
