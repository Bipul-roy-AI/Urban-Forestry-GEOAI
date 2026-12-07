# Native street trees in Mott Haven

> **Review note (7 Dec 2026).** The diversity rule was applied to retained and new trees together. The new cohort of 97 is 44% American hornbeam (43 trees). It is 56% Betulaceae (43 hornbeam and 11 hophornbeam). A single pest or drought event could remove most of the new cohort. Future plans should also cap the new cohort itself (for example ≤ 10% species, ≤ 20% genus, ≤ 30% family of new plantings). The LiDAR is the 2014 USGS Post-Sandy flight (see Geometry dates). See [the review](Review_and_Roadmap.md#a4).

We asked whether a plan limited to tree species documented as native to New York City can retain the pedestrian shade of the published balanced plan. The decision area is the 0.478 km² Third Avenue–Graham Triangle core. The comparison uses the same planting locations and the same expanded-soil sites. It evaluates substitution of species at existing candidate locations.

## What changed on the sidewalks

| Modelled measure | Published balanced plan | NYC-native plan |
| --- | ---: | ---: |
| Proposed plantings | 97 | 97 |
| Sites with expanded soil | 23 | 23 |
| Additional sidewalk shade at design crown size, mean over 12 observations | 909.0 m² | 911.3 m² |
| Additional sidewalk shade at 75% of design height and diameter, same observations | 611.0 m² | 611.5 m² |
| Change in mean sidewalk radiant temperature from the historical baseline, afternoon of 24 June 2025 | −0.70 °C | −0.70 °C |
| Sidewalk area where afternoon mean radiant temperature falls by more than 10 °C from that baseline | 1,750 m² | 1,750 m² |

The geometric analysis covers 64,274 m² of sidewalk. The native plan's additional shade varies from 6 m² less to 12 m² more than the balanced plan across individual afternoons and hours at design size. The difference between the two plans is small because the native selection deliberately matches the published crown diameters. The assumed size of the trees has a much larger effect on the result. Shade here is an area at a given moment averaged across observations, so the areas from different hours should not be added together.

The heat simulation gives a mean radiant temperature of 58.94 °C over the existing sidewalks and 58.24 °C under either planting plan. These values describe pedestrian exposure to radiation. Air temperature was supplied as the same weather input to all scenarios. Some locations differ despite the similar averages. Compared directly with the balanced plan, the native plan produces four-hour means more than 1 °C cooler on 31 m² and more than 1 °C warmer on 40 m². These figures apply to one simulated afternoon.

![Map of additional sidewalk shade from the native planting and hourly comparison across the three hot days](../outputs/native_pilot_shade.png)

## Species and sites

Of 41 street-tree entries marked approved in the repository, nine named species passed both the prior regional screen and a city-level check against the [New York Botanical Garden NYC EcoFlora checklist](https://www.nybg.org/content/uploads/2017/08/NYBG_NYCEcoFlora_Checklist_1Aug.pdf). The [evidence table](../data/species/nyc_native_pilot_evidence.csv) specifies the checklist page and the applicable variety or subspecies. The [full screening table](../outputs/native_species_screen.csv) includes the excluded rows. This is a conservative intersection with the project's existing pool. NYC's street list and city nativity answer different questions. [NYC Parks street species list](https://nycgovparks.org/sub_your_park/trees_greenstreets/species_list.html).

The native plan assigns trees at 97 sites and carries forward 24 deferrals (23 conflicting records and one private site). It uses eight of the nine eligible parent species. The solver first maximises the planted count, then minimises the sum of absolute changes in assumed crown diameter, then minimises species substitutions. A stable site/species hash resolves remaining ties. The published plan determines where expanded soil is available. Both plans use 23 soil installations under the existing cap of 30. The native alternative retains the published species at 18 sites and the assumed crown diameter at 92. At three sites a 6 m crown becomes 7 m and at two it becomes 5 m.

The site filters cover recorded wires, sidewalk width, and the repository's park/lawn and wet-site proxies. The calculation reads the numeric narrow-space and small-pit flags in the species table. Species, genus and family limits apply to all 473 retained trees plus the proposed plantings. Groups already above a limit receive no additions. Cultivars of an existing species count toward that species when checking native candidates. Missing measurements stay flagged. All 97 sites lack recorded pit dimensions, 83 have unknown jurisdiction, 40 proposed large trees need a wire check, and 3 black gum sites depend on the tidal-marsh proxy. Check every site against the city planting notes and utility locations before design.

American hornbeam accounts for 43 of the 97 proposed trees. It meets the diversity rule across retained and proposed trees combined. A planner who wants a more diverse new cohort can impose an additional limit and rerun the comparison. The species choices represent one feasible assignment. The new cohort includes 43 hornbeams whose evidence specifically covers subsp. *virginiana*, and 17 American lindens with evidence for named native varieties. The study does not establish nursery stock provenance. Species-specific municipal notes, including cultivar guidance, accompany the site CSV. Generic serviceberry and hawthorn records need a named taxon before they can enter this pool.

## Where are the heat and air pollution?

![Sidewalk radiant heat, cooling with the native plan, nitrogen dioxide and fine particles in Mott Haven](../outputs/mott_haven_street_exposure.png)

The heat panels show a four-hour mean from the 24 June 2025 SOLWEIG run on a 1 m sidewalk grid. The cooling panel subtracts the native plan from the historical-surface baseline. Darker blue marks a larger reduction. The example values below average the mapped sidewalk within 10 m of each planting point. The reduction reflects the whole planting plan, including neighbouring trees.

| Planting point | Sidewalk sampled | Existing radiant temperature | With native planting | Annual NO₂ on nearest road segment | Annual PM₂.₅ on nearest road segment |
| --- | ---: | ---: | ---: | ---: | ---: |
| A · 7 Bruckner Boulevard | 62 m² | 72.9 °C | 64.1 °C | 14.2 ppb | 6.6 µg/m³ |
| B · 313 East 141st Street | 81 m² | 71.1 °C | 54.3 °C | 9.7 ppb | 5.8 µg/m³ |

The lower panels show NYS DEC annual modeled concentrations on 147 road segments intersecting the study boundary for each pollutant, based on the 1 July 2022–30 June 2023 mobile-monitoring campaign. The ranges inside the pilot are 6.5–22.0 ppb for nitrogen dioxide and 5.6–8.7 µg/m³ for PM₂.₅, rounded to one decimal. The air values for A and B come from road segments about 14 m and 5 m from the planting points, respectively. These historical annual estimates cannot establish pollution on the 2025 heat-study day or a pollution change caused by planting. [DEC Bronx study](https://storymaps.arcgis.com/stories/70a8f9595a8c4f669bce0afd46b19380) · [Interactive Bronx air map](https://experience.arcgis.com/experience/08b1dcca4fa24f26a77d31ac9cd1ff91/page/Bronx/) · [DEC modeling methods](https://storymaps.arcgis.com/stories/45dbe1a32753463686e11203f6173ba2).

- [Site exposure table](../outputs/mott_haven_site_exposure.csv). All 97 proposed planting sites include nearby annual air estimates, source segment IDs, number of passes and point-to-segment distance in metres. Nine points have no mapped sidewalk pixel within 10 m, so their heat fields are blank. The 10 m sampling circles can overlap.
- [Two-band heat GeoTIFF](../outputs/mott_haven_sidewalk_heat.tif). Band 1 is baseline mean radiant temperature in °C. Band 2 is the reduction in °C under the native plan. The file uses EPSG:32618 at 1 m resolution, with NoData outside the modeled core sidewalks.
- [NYCCAS air grid](../outputs/mott_haven_air_cells.geojson). A second, independent view gives annual NO₂ and PM₂.₅ for December 2023–December 2024. The extract retains the full 12 source cells intersecting the pilot and their original 300 m resolution. The city data dictionary identifies these as year 16 layers. [NYC Health open data and dictionary](https://data.cityofnewyork.us/d/q68s-8qxv).

## Reading the maps

- [Planting locations](../outputs/native_pilot_sites.geojson) and [full site table](../data/processed/optimiser/plan_native_matched_K30.csv). The CSV contains metre coordinates in EPSG:32618. The GeoJSON uses longitude and latitude.
- [Sidewalk polygons](../outputs/native_sidewalk_shade.geojson) contain the mean additional square metres of geometric shade per observation time for each plan and crown scale. These are clipped NYC sidewalk features, whose shapes can span several frontages.
- [Hourly shade](../outputs/native_hourly_shade.csv) distinguishes shade from existing mapped features, additional shade from each plan, and total shaded area. Compare rows with matching time and size.
- [Pedestrian radiant heat](../outputs/native_pilot_heat.csv) compares four-hour mean radiant temperature and the area of core sidewalk where the afternoon mean changes by more than the stated threshold.

## Methods and uncertainty

**Geometric shade.** Each 1 m core sidewalk pixel outside buildings has a receptor 1.5 m above the DEM. A ray toward the sun is checked against the historical LiDAR surface and the proposed crowns, using local time and UTM grid convergence. Existing surface objects act as opaque columns. Proposed crowns have rounded tops and a clear trunk zone up to 45% of total height. Crown dimensions come from the pilot's size classes. The sensitivity run multiplies both planned height and diameter by 0.75. This is a size scenario with no assigned growth year. Fine twigs, canopy gaps, leaf transmission and trunk shadows are unresolved. Each sidewalk pixel counts once per time. The metric describes direct-beam obstruction when the sun is visible.

For each of 2023–2025 the script selects the June–August date with the highest mean air temperature across 13:00, 14:00, 15:00 and 16:00 EDT in the repository weather series. The resulting dates are 28 July 2023, 23 June 2024 and 24 June 2025. All plans use the same twelve sun positions. Cloud cover and wind are relevant to experienced heat but do not change the geometric shadow at a fixed time.

**Thermal simulation.** The SOLWEIG comparison uses the published 24 June 2025 weather setup, site crowns and 2022–23 aerial imagery. All three scenarios use the same rebuilt geometry and weather. Four hourly outputs ending at 14:00–17:00 EDT represent the afternoon window used in the published comparison. Results cover the core sidewalks on the common valid grid. The repository's earlier whole-plan cooled-area total also included sidewalks outside the core. The native matched plan's additive search score is a separate estimate. Interpret the thermal metrics as simulations of radiant exposure. Field validation, species-dependent leaf transmission and a growth model remain open.

**Geometry dates.** The source for this experiment is the USGS public EPT collection named `NY_NewYorkCity`. The previous pilot identified it as the city's 2017 capture. A diagnostic sample of 44,169 points within 150 m of the pilot centre (octree levels 0–7) has GPS time values of 79,914,722–80,382,685. Interpreted as adjusted GPS time, these correspond to March–April 2014. The EPT LAS headers indicate GPS week time although these values exceed the duration of a week, so the timestamp convention needs confirmation against the original flight metadata. NOAA also documents a [2013–14 USGS Post-Sandy NYC collection](https://www.fisheries.noaa.gov/inport/item/49891). The point-time comparison flags the year discrepancy without assigning collection identity from dates alone. Treat the surface as historical. The two planting plans are compared against identical existing geometry.

## Data and reproduction

The geographic inputs are [USGS EPT](https://s3-us-west-2.amazonaws.com/usgs-lidar-public/NY_NewYorkCity/ept.json), [NYC sidewalks](https://data.cityofnewyork.us/d/52n9-sdep), [NYC buildings](https://data.cityofnewyork.us/d/5zhs-2jue), USDA NAIP aerial imagery, and the dated NYC inventory and weather data in this repository. The native status cross-check records taxon-level findings and page references. The source checklist and imagery remain with their publishers. Public city layers can change on subsequent downloads.

The published pilot specifies Python 3.13 in its dependency file. This comparison ran under Python 3.12.16 with SciPy 1.18.1, pvlib 0.16.1, SOLWEIG 0.1.0b103, Rasterio 1.5.2, GeoPandas 1.2.1, NumPy 2.5.5 and pandas 3.1.2. Repeating the assignment, shade and figure steps in that environment reproduced their CSV, GeoJSON and PNG files byte for byte.

From the repository root, install the analysis dependencies in requirements.txt. Then run the steps below. The shade script retrieves the city polygons if missing. The LiDAR download caches tiles for reuse. All native result tables are written separately from the published comparison.

```bash
python scripts/native_pilot.py
python scripts/download_lidar.py
python scripts/native_pilot_shade.py
python scripts/native_pilot_figure.py
python scripts/download_naip.py --end-year 2023
python scripts/refine_lidar.py --naip-file data/raw/naip/naip_2023_context.tif
python scripts/solweig_scenarios.py --naip-file data/raw/naip/naip_2023_context.tif --include-current --plans balanced_K30 native_matched_K30 --output-dir data/processed/solweig/native_comparison
python scripts/native_pilot_heat.py data/processed/solweig/native_comparison
python scripts/street_exposure.py
```

For offline NAIP tile reuse, pass `--tile-cache` to the NAIP downloader with a directory of original GeoTIFFs named by STAC item ID. The heat run expects the 2022–23 mosaic in the pilot NAIP directory.
