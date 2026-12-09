# Data and literature update, 10 December 2026

A search for newer open data, recent methods and known problems, done before the WP1 protocol was frozen. **Nothing here was downloaded.** The workspace could not reach NYC Open Data, NYS GIS, Zenodo or NOAA, so every dataset fact below comes from a search-result page or catalogue record, not from opening the data. Every item marked "verify" must be checked on a machine with access before it is relied on.

**Reading status.** No paper below was read in full. Each was seen as an abstract or search snippet. DOIs were resolved against OpenAlex (record exists, title and first author match). Treat each claim as "what the abstract or snippet says" and open the paper before using a number from it.

## 1. Datasets

### 1.1 Newer or better than what the manifest had

| Item | What it is | Facts from the record | Status and use |
| --- | --- | --- | --- |
| **NYC 2021 LiDAR (State of New York)** | A 2021 collection over NYC. The TNC/UVM data below were built from it | NYS elevation indexes list a collection named "NYC 2021" (Historic and Latest index services). The TNC record says "2021 LiDAR from the State of New York". **No acquisition dates, leaf condition, point density or download path were found** | **Not adopted for WP1** (D1 stays as chosen). Query the NYS index layer for the `NYC 2021` record and read its metadata before any addendum proposes it. It could be a better surface than 2017 if it is leaf-on |
| **NYC Land Cover, Tree Canopy Change and Estimated Tree Location Data, 2021** (TNC, built by the University of Vermont Spatial Analysis Lab) | 6-inch land cover (8 classes), canopy change 2017–2021, and estimated tree points and crown polygons | DOI 10.5281/zenodo.14053441, published 16 Dec 2024. Land cover accuracy reported as 95.52% overall and 99.06% for tree canopy (1,999 points). EPSG:2263. Files: `landcover_nyc_2021_6in.tif` 1.7 GB, `treecanopychange_nyc_2017_2021_6in.tif` 1.2 GB, `Trees_Centroids_Crown_Objects_2021.gdb.zip` 2.0 GB. Only trees with crowns above about 2.44 m are captured, and under overlapping crowns only the top trees. The authors say it is "not intended to be a robust census of trees" | **Licence CC BY-NC-SA 4.0 (non-commercial, share-alike).** Fine for the research pilot, but check before any commercial use. Use in WP1 as a **report-only canopy cross-check** (protocol data check 5). Use in WP3 as an independent canopy-change reference |
| **Growing Greener: The State of Tree Canopy in NYC, 2017–2021** (TNC report) | City canopy 23.40% in 2021, up from 22.20% in 2017 and 20.37% in 2010 | Zenodo 10.5281/zenodo.19656917 (as printed in the report; OpenAlex lists 19656916, so cite the report's own DOI and verify) | Context and canopy-change statistics for WP3 and the portfolio text |
| **NYC Urban Forest Plan 2026** | City plan to reach 30% canopy by 2040 | Needs about 705 acres of new canopy a year. The Comptroller's April 2026 report says the target date moved from 2030 (PlaNYC 2023) to 2040, and that recent canopy gains came mostly from existing trees maturing, not new planting. It also says new plantings below a certain height are not captured in LiDAR canopy data | Policy framing for the README and portfolio. **Caution for our claims:** newly planted trees are invisible to LiDAR canopy products, so canopy-change data cannot validate our small-tree scenarios |
| **Hyperlocal Temperature Monitoring** (NYC Parks and partners) | Hourly air temperature at about 475 locations, summers 2018 and 2019 | NYC Open Data `qdq3-9eqn`, modified 2023-04-18. Licence "not specified" in the catalogue record | The only city field data found for heat. **Air temperature, not Tmrt**, and 2018–19 does not match the LiDAR years. Use in WP4 only as a coarse plausibility check on modelled hot spots, never as validation of SOLWEIG |
| **NYC Stormwater Flood Maps** | Citywide flood layers for stated rainfall scenarios | Scenarios named in the catalogue: limited 1.77 in/hr and moderate 2.13 in/hr (current sea level), moderate 2.13 in/hr with 2050 sea-level rise, extreme 3.66 in/hr with 2080 sea-level rise. Maps show contiguous flooding of at least 0.25 acres and depths of 4 inches or more. Public feature services exist on `services2.arcgis.com` | **WP7 baseline.** A city source that tells us which rain depths to simulate. Verify layer IDs and whether the Bronx core has any flooded polygons before designing WP7 |
| **USFS Urban Tree Database** (RDS-2016-0005) | Tree growth data for 17 US cities in 13 states, including New York | Over 14,000 trees, 365 sets of allometric equations, DOI 10.2737/RDS-2016-0005 (updated 2020) | Already used for crown size (manifest section A). WP3 should check which NYC-relevant species have New York region equations rather than assuming it |
| **Canopy height maps** (Meta/WRI CHMv1 2024; CHMv2, arXiv 2603.06382, March 2026) | Global sub-10 m canopy height from satellite imagery | CHMv2 describes a meter-resolution map. CHMv1 licence on the WRI page is CC-BY-4.0 | **Not needed for Mott Haven**, where LiDAR exists. Relevant to WP9, if transfer cities lack LiDAR. Check each city's tree height error first |

### 1.2 Resolved or sharpened facts about data already planned

- **2017 LiDAR point cloud.** NOAA's data management plan says OCM retrieved **1,894 LAZ files** from the NYS GIS server, in **NAD83(2011) State Plane New York Long Island (FIPS 3104), US feet**, with **NAVD88 (Geoid12B) elevations in feet**. This answers the CRS question in T2: expect feet, convert to metres, and still confirm from each file header. The NYS source folder is named `NYC_TopoBathymetric2017`. The NYS tile index (2,500 ft tiles) is at `elevation.its.ny.gov`, and the city says raw tiles can be downloaded through `finder.nyc.gov/orthoimagery`. **Verify all three paths from the user's machine.**
- **A cheaper route may exist.** NYS serves a 1 m bare-earth "NYC_TopoBathymetric_2017_1_meter" image service (EPSG:2263, F32). It is a **DEM**, not a surface model, so it does not replace the point cloud for building and crown heights. A 2017 DSM is listed on the NYS NYC page. If the DSM image service can be queried for the small core extent, the 5 GB download question may disappear. **Verify.**
- **Capture dates.** Topographic LiDAR 3–17 May 2017, about 50% leaf-off. Bathymetric LiDAR July 2017. The NYS tile index quotes 3 May to 26 July 2017.
- **Forestry Tree Points ID is still unresolved.** The Data.gov record's own identifier is `hn5i-inap` (which our repo uses), while other catalogue entries link `k5ta-2trh` as "Forestry Tree Points". Both strings appear on Data.gov pages. The first task on a machine with access: open both and compare row counts and the `PlantingSpaceGlobalID` column. Do not guess.
- **2025 Street Tree Census is not released and is not complete.** Parks says the street census is derived from vehicle-mounted LiDAR scans processed with machine learning, and the volunteer park census entered its second year in June 2026. No release date was found. Keep it out of training and testing until it is published.
- **School locations dataset ID** (needed for D3) was not found in this pass.

### 1.3 Gaps this pass did not cover

- US **native plant** sources for WP5 (USDA PLANTS, BONAP, NatureServe, regional native plant databases, NYC native species lists). This needs its own search when WP5 starts.
- Pollution and noise layers beyond NYCCAS and the US National Transportation Noise Map (WP6).
- Wind and snow data (WP8).

## 2. Methods literature

All DOIs resolve in OpenAlex. None read in full.

### 2.1 Tree placement for heat, with a SOLWEIG-style model

- **Neural surrogate plus search.** Schrodi et al., *Climate-sensitive Urban Planning through Optimization of Tree Placements*, NeurIPS 2023, [arXiv 2310.05691](https://doi.org/10.48550/arxiv.2310.05691). A neural network replaces SOLWEIG for point-wise Tmrt (reported L1 error 1.93 K against SOLWEIG), then a search optimises tree positions. Code is at `github.com/lmb-freiburg/tree-planting`. **Use for WP4**: copy the idea (surrogate, then optimiser), keep our SOLWEIG as the reference, and report surrogate error against SOLWEIG on held-out sun positions and held-out blocks.
- **Hill climbing with SOLWEIG.** Wallenberg, Lindberg and Rayner 2022, *TreePlanter v1.0*, Geoscientific Model Development, [10.5194/gmd-15-1107-2022](https://doi.org/10.5194/gmd-15-1107-2022). This is the direct precursor. A required baseline in WP4: our optimiser should beat or match a hill climber.
- **Swin-Unet metamodel plus genetic algorithm (SU-MHGA).** A June 2026 paper hosted at `gda.bnu.edu.cn` reports a deep-learning metamodel of Tmrt coupled to a multiscale genetic algorithm and says its layouts beat a benchmark framework. **The journal and DOI were not identified**, so it is listed without a DOI. Find the published version before citing it.
- **City-wide SOLWEIG at micro-scale.** Lindberg et al. 2025, *Micro-scale, city-wide analysis of outdoor thermal comfort during heatwaves in high latitude cities*, Int. J. Biometeorology, [10.1007/s00484-025-03030-2](https://doi.org/10.1007/s00484-025-03030-2). Useful workflow reference for scaling beyond one neighbourhood.

### 2.2 Problems the literature raises for our approach

- **Trees can raise as well as lower thermal comfort.** Nevers et al. 2025, *Understanding cooling potential of urban trees in a typical North America neighborhood*, Building and Environment, [10.1016/j.buildenv.2025.113303](https://doi.org/10.1016/j.buildenv.2025.113303), and Rodriguez et al. 2025, *Local impact of trees on thermal comfort of pedestrians in streets*, Urban Climate, [10.1016/j.uclim.2025.102417](https://doi.org/10.1016/j.uclim.2025.102417). Both say trees can improve and worsen comfort depending on place and time of day. **Our shade-only score ignores longwave trapping, wind blocking and humidity.** The README must keep saying so, and WP4 should not claim net cooling from shade area alone.
- **Species and tree parameters matter.** Xiao et al. 2024, *Tree form characteristics as criteria for tree species selection*, Sustainable Cities and Society, [10.1016/j.scs.2024.105339](https://doi.org/10.1016/j.scs.2024.105339), is a humid subtropical case, so it does not transfer to New York directly. It supports the point that crown form is a design variable, not a constant. Our crown transmissivity and trunk fraction come from fixed assumptions. Schrodi et al. list transmissivity 3% and trunk height 25% of tree height as SOLWEIG settings, which differ from our opaque crowns with a clear trunk to 45% of height. **Add a sensitivity run on these two parameters in WP4.**
- **Spatial and temporal validation.** Stock 2025, [10.3389/frsen.2025.1531097](https://doi.org/10.3389/frsen.2025.1531097) (choosing blocks for spatial cross-validation); Kumar et al. 2025, [10.3390/rs17020213](https://doi.org/10.3390/rs17020213) (random cross-validation gives biased results in landslide susceptibility); Filippelli et al. 2024, [10.1016/j.srs.2024.100119](https://doi.org/10.1016/j.srs.2024.100119) (testing temporal transferability); Koldasbayeva and Zaytsev 2025, [10.1016/j.ecoinf.2025.103521](https://doi.org/10.1016/j.ecoinf.2025.103521) (unbiased cross-validation for spatio-temporal species models). These support the spatial block and temporal split already in the roadmap for WP2. The block size should be chosen from the spatial range of the residuals, not fixed at 1 km by habit.

### 2.3 Tree condition, survival and growth

- **Street tree survival from imagery.** Roman et al. 2026, *Virtually Tracking Planted Urban Tree Survival with Street-Level Imagery*, Arboriculture and Urban Forestry, [10.48044/jauf.2026.007](https://doi.org/10.48044/jauf.2026.007). Tracks 2,884 street trees. A route to real survival labels in WP2 without waiting for the new census.
- **New York young street tree mortality.** Lu et al. 2010, Cities and the Environment, [10.15365/1932-7048.1069](https://doi.org/10.15365/1932-7048.1069). The abstract reports the survival rate after two years for trees planted 1999–2003. Land use mattered. Useful as a prior for WP2.
- **Street tree growth rates in NYC.** Mailloux et al. 2024, PLoS ONE, [10.1371/journal.pone.0304447](https://doi.org/10.1371/journal.pone.0304447), on NYC street trees. The search snippet mentions the decadal census as the data source, so confirm which census years it uses. Likely reference for WP3 growth work.

### 2.4 Species selection under climate change

- Brandt et al. 2021, *Vulnerability of Street Trees in Upper Midwest Cities to Climate Change*, Frontiers in Ecology and Evolution, [10.3389/fevo.2021.721831](https://doi.org/10.3389/fevo.2021.721831). A method for scoring adaptive capacity of 178 species against projected climate and urban stressors, from inventory data. A template for the native-species suitability score in WP5. Its region is not ours.
- A 2026 Duke master's project (Wittich, hdl 10161/34486) applies a heat-tolerance method to 435 NYC street tree species under future climate. It is a student project, not peer reviewed, so use it only to find leads.
- Hirons and Martin 2025, *Future climate suitability of London's public realm trees* (Urban Plant Lab report). Grey literature. Method reference only.

### 2.5 Comparable open projects

- **VoxCity** (Fujiwara et al. 2025, Computers, Environment and Urban Systems, [10.1016/j.compenvurbsys.2025.102366](https://doi.org/10.1016/j.compenvurbsys.2025.102366)). An open framework that builds a grid-based 3D city model from open data and runs urban environment simulations. Compare its data pipeline with `interface/3d/` before building the WP8 3D planner v2, and check whether any part can be reused.
- **TreePlanter** (above) and the Freiburg `tree-planting` repository are the closest open code to our WP4.

## 3. What changes in the plan

| Where | Change |
| --- | --- |
| WP1 protocol | Fill D1–D5 with the recommended options (done in the frozen protocol). Add data check 5, the TNC 2021 crown cross-check, report-only. No outcome, rule or threshold changes |
| WP1 T2 | CRS expectation updated (US feet, NAVD88). Try the NYS DSM service before bulk download. The 5 GB stop rule stays |
| WP1 T5 | School dataset ID still has to be found |
| WP2 | Evaluate survival labels from imagery (Roman 2026) as a way to move beyond recorded condition. Choose block size from residual range |
| WP3 | Add the TNC 2021 crown polygons and Mailloux 2024 as references. 2025 census stays out of training |
| WP4 | Add TreePlanter hill-climbing as a baseline and the Schrodi surrogate design. Add a transmissivity and trunk-height sensitivity. Never claim net cooling from shade alone |
| WP5 | Needs its own native-plant data search |
| WP7 | Use the NYC Stormwater Flood Maps scenarios as the rainfall baseline |
| WP8 | Review VoxCity before building 3D planner v2 |
| Open decision for the owner | Whether to adopt the NYS "NYC 2021" LiDAR as the main surface once its acquisition date and leaf condition are known. This would need a protocol addendum before any WP1 result is computed from it |
